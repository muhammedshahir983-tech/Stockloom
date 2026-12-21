from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)

from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import Product, Category


products_bp = Blueprint(
    "products",
    __name__,
    url_prefix="/admin/products"
)


def get_categories():
    return Category.query.order_by(Category.name.asc()).all()


def get_product_data():

    name = request.form.get("name", "").strip()
    sku = request.form.get("sku", "").strip().upper()
    description = request.form.get("description", "").strip()

    try:
        price = Decimal(request.form.get("price", ""))

        stock_qty = int(request.form.get("stock_qty", ""))

        threshold = int(
            request.form.get("low_stock_threshold", "5")
        )

        category_value = request.form.get("category_id", "").strip()

        category_id = int(category_value) if category_value else None

        if not name or not sku:
            raise ValueError("Product name and SKU are required.")

        if not price.is_finite() or price < 0:
            raise ValueError("Enter a valid non-negative price.")

        if stock_qty < 0 or threshold < 0:
            raise ValueError("Stock values cannot be negative.")

        if category_id is not None:
            if not db.session.get(Category, category_id):
                raise ValueError("Selected category does not exist.")

        return {
            "name": name,
            "sku": sku,
            "description": description or None,
            "price": price,
            "stock_qty": stock_qty,
            "low_stock_threshold": threshold,
            "category_id": category_id
        }

    except (InvalidOperation, ValueError):
        raise ValueError("Please enter valid product information.")


@products_bp.before_request
def require_admin():

    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    if current_user.role != "ADMIN":
        abort(403)


# VIEW PRODUCTS
@products_bp.route("/")
def list_products():

    products = Product.query.order_by(
        Product.created_at.desc()
    ).all()

    return render_template(
        "admin/products.html",
        products=products
    )


# ADD PRODUCT
@products_bp.route("/new", methods=["GET", "POST"])
def add_product():

    categories = get_categories()

    if request.method == "POST":

        try:
            data = get_product_data()

        except ValueError as error:
            flash(str(error), "danger")

            return render_template(
                "admin/product_form.html",
                title="Add Product",
                categories=categories
            )

        existing = Product.query.filter_by(
            sku=data["sku"]
        ).first()

        if existing:
            flash("This SKU already exists.", "danger")

            return render_template(
                "admin/product_form.html",
                title="Add Product",
                categories=categories
            )

        product = Product(**data)

        try:
            db.session.add(product)
            db.session.commit()

            flash("Product added successfully!", "success")

            return redirect(url_for("products.list_products"))

        except IntegrityError:
            db.session.rollback()

            flash("Unable to save product. Check the SKU.", "danger")

    return render_template(
        "admin/product_form.html",
        title="Add Product",
        categories=categories
    )


# EDIT PRODUCT
@products_bp.route("/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    product = db.get_or_404(Product, product_id)

    categories = get_categories()

    if request.method == "POST":

        try:
            data = get_product_data()

        except ValueError as error:
            flash(str(error), "danger")

            return render_template(
                "admin/product_form.html",
                title="Edit Product",
                product=product,
                categories=categories
            )

        existing = Product.query.filter(
            Product.sku == data["sku"],
            Product.id != product.id
        ).first()

        if existing:
            flash("Another product already uses this SKU.", "danger")

        else:

            for key, value in data.items():
                setattr(product, key, value)

            try:
                db.session.commit()

                flash("Product updated successfully!", "success")

                return redirect(url_for("products.list_products"))

            except IntegrityError:
                db.session.rollback()

                flash("Unable to update product.", "danger")

    return render_template(
        "admin/product_form.html",
        title="Edit Product",
        product=product,
        categories=categories
    )


# DEACTIVATE PRODUCT
@products_bp.route(
    "/deactivate/<int:product_id>",
    methods=["POST"]
)
def deactivate_product(product_id):

    product = db.get_or_404(Product, product_id)

    product.is_active = False

    db.session.commit()

    flash("Product deactivated successfully.", "success")

    return redirect(url_for("products.list_products"))