
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort
)
from flask_login import current_user
from app.extensions import db
from app.models import Product, StockMovement


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/admin/inventory"
)


@inventory_bp.before_request
def require_admin():

    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    if current_user.role != "ADMIN":
        abort(403)


@inventory_bp.route("/")
def dashboard():

    products = Product.query.filter(
        Product.is_active.is_(True)
    ).order_by(Product.name.asc()).all()

    total_products = len(products)

    low_stock_products = [
        product for product in products
        if product.stock_qty <= product.low_stock_threshold
    ]

    out_of_stock_products = [
        product for product in products
        if product.stock_qty == 0
    ]

    return render_template(
        "admin/inventory.html",
        products=products,
        total_products=total_products,
        low_stock_products=low_stock_products,
        out_of_stock_products=out_of_stock_products
    )


# STOCK ADJUSTMENT
@inventory_bp.route(
    "/adjust/<int:product_id>",
    methods=["POST"]
)
def adjust_stock(product_id):

    product = (
        Product.query
        .filter_by(id=product_id)
        .with_for_update()
        .first_or_404()
    )

    movement_type = request.form.get("movement_type", "")
    quantity_input = request.form.get("quantity", "").strip()
    reason = request.form.get("reason", "").strip()

    if movement_type not in ["IN", "OUT", "ADJUSTMENT"]:
        flash("Invalid stock movement type.", "danger")
        return redirect(url_for("inventory.dashboard"))

    try:
        quantity = int(quantity_input)
    except (ValueError, TypeError):
        flash("Enter a valid quantity.", "danger")
        return redirect(url_for("inventory.dashboard"))

    if movement_type in ["IN", "OUT"] and quantity <= 0:
        flash("Quantity must be greater than zero.", "danger")
        return redirect(url_for("inventory.dashboard"))

    if movement_type == "ADJUSTMENT" and quantity == 0:
        flash("Adjustment cannot be zero.", "danger")
        return redirect(url_for("inventory.dashboard"))

    if len(reason) > 255:
        flash("Reason is too long.", "danger")
        return redirect(url_for("inventory.dashboard"))

    if movement_type == "IN":
        quantity_change = quantity

    elif movement_type == "OUT":
        quantity_change = -quantity

    else:
        quantity_change = quantity

    new_stock = product.stock_qty + quantity_change

    if new_stock < 0:
        flash("Insufficient stock available.", "danger")
        return redirect(url_for("inventory.dashboard"))

    try:

        product.stock_qty = new_stock

        movement = StockMovement(
            product_id=product.id,
            changed_by=current_user.id,
            movement_type=movement_type,
            quantity_change=quantity_change,
            reason=reason or None
        )

        db.session.add(movement)
        db.session.commit()

        flash("Stock updated successfully!", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("inventory.dashboard"))
# STOCK MOVEMENT HISTORY
@inventory_bp.route("/history")
def stock_history():

    movements = (
        StockMovement.query
        .order_by(
            StockMovement.created_at.desc(),
            StockMovement.id.desc()
        )
        .limit(100)
        .all()
    )

    return render_template(
        "admin/stock_history.html",
        movements=movements
    )