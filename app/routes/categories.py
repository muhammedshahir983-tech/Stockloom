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

from app.extensions import db
from app.models import Category


categories_bp = Blueprint(
    "categories",
    __name__,
    url_prefix="/admin/categories"
)


# ADMIN SECURITY
@categories_bp.before_request
def require_admin():

    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    if current_user.role != "ADMIN":
        abort(403)


# VIEW CATEGORIES
@categories_bp.route("/")
def list_categories():

    categories = Category.query.order_by(
        Category.name.asc()
    ).all()

    return render_template(
        "admin/categories.html",
        categories=categories
    )


# ADD CATEGORY
@categories_bp.route("/new", methods=["GET", "POST"])
def add_category():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("Category name is required.", "danger")

            return render_template(
                "admin/category_form.html",
                title="Add Category"
            )

        category = Category(
            name=name,
            description=description or None
        )

        try:
            db.session.add(category)
            db.session.commit()

            flash("Category created successfully!", "success")

            return redirect(
                url_for("categories.list_categories")
            )

        except IntegrityError:
            db.session.rollback()

            flash(
                "This category already exists.",
                "danger"
            )

    return render_template(
        "admin/category_form.html",
        title="Add Category"
    )


# EDIT CATEGORY
@categories_bp.route("/edit/<int:category_id>", methods=["GET", "POST"])
def edit_category(category_id):

    category = db.get_or_404(Category, category_id)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("Category name is required.", "danger")

        else:

            existing = Category.query.filter(
                Category.name == name,
                Category.id != category.id
            ).first()

            if existing:
                flash("This category already exists.", "danger")

            else:
                category.name = name
                category.description = description or None

                db.session.commit()

                flash("Category updated successfully!", "success")

                return redirect(
                    url_for("categories.list_categories")
                )

    return render_template(
        "admin/category_form.html",
        title="Edit Category",
        category=category
    )