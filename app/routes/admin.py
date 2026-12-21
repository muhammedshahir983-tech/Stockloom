from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    abort,
    request,
    flash
)

from flask_login import current_user
from sqlalchemy import text, or_

from app.extensions import db

from app.models import Order, StockMovement, User


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin"
)


# Protect all administrator routes
@admin_bp.before_request
def require_admin():

    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    if current_user.role != "ADMIN":
        abort(403)


@admin_bp.route("/")
def dashboard():

    stats = {
        "products": db.session.execute(
            text("SELECT COUNT(*) FROM products WHERE is_active = 1")
        ).scalar_one(),

        "customers": db.session.execute(
            text(
                "SELECT COUNT(*) FROM users "
                "WHERE role = 'CUSTOMER' AND is_active = 1"
            )
        ).scalar_one(),

        "orders": db.session.execute(
            text("SELECT COUNT(*) FROM orders")
        ).scalar_one(),

        "pending": db.session.execute(
            text("SELECT COUNT(*) FROM orders WHERE status = 'PENDING'")
        ).scalar_one(),

        "sales": db.session.execute(
            text(
                "SELECT COALESCE(SUM(total_amount), 0) "
                "FROM orders WHERE status = 'DELIVERED'"
            )
        ).scalar_one(),

        "low_stock": db.session.execute(
            text(
                "SELECT COUNT(*) FROM products "
                "WHERE is_active = 1 "
                "AND stock_qty <= low_stock_threshold"
            )
        ).scalar_one()
    }

    recent_orders = db.session.execute(
        text("""
            SELECT
                o.order_number,
                u.full_name AS customer_name,
                o.total_amount,
                o.status,
                o.created_at
            FROM orders o
            JOIN users u ON o.customer_id = u.id
            ORDER BY o.created_at DESC
            LIMIT 5
        """)
    ).mappings().all()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_orders=recent_orders
    )
# =====================================
# ADMIN ORDER MANAGEMENT
# =====================================

# VIEW ALL ORDERS
@admin_bp.route("/orders")
def manage_orders():

    orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    return render_template(
        "admin/orders.html",
        orders=orders
    )


# VIEW INDIVIDUAL ORDER
@admin_bp.route("/orders/<int:order_id>")
def order_details(order_id):

    order = Order.query.filter_by(
        id=order_id
    ).first_or_404()

    return render_template(
        "admin/order_details.html",
        order=order
    )


# UPDATE ORDER STATUS
@admin_bp.route(
    "/orders/<int:order_id>/status",
    methods=["POST"]
)
def update_order_status(order_id):

    order = (
        Order.query
        .filter_by(id=order_id)
        .with_for_update()
        .first_or_404()
    )

    new_status = request.form.get("status", "").upper()

    allowed_transitions = {
        "PENDING": ["CONFIRMED", "CANCELLED"],
        "CONFIRMED": ["SHIPPED", "CANCELLED"],
        "SHIPPED": ["DELIVERED"],
        "DELIVERED": [],
        "CANCELLED": []
    }

    if new_status not in allowed_transitions.get(order.status, []):

        flash("Invalid order status transition.", "danger")

        return redirect(
            url_for("admin.order_details", order_id=order.id)
        )

    try:

        # RESTORE STOCK WHEN A VALID ORDER IS CANCELLED
        if new_status == "CANCELLED":

            for item in order.items:

                product = item.product

                product.stock_qty += item.quantity

                movement = StockMovement(
                    product_id=product.id,
                    changed_by=current_user.id,
                    movement_type="IN",
                    quantity_change=item.quantity,
                    reason=f"Stock restored from cancelled order {order.order_number}"
                )

                db.session.add(movement)

        order.status = new_status

        db.session.commit()

        flash(
            f"Order status updated to {new_status} successfully!",
            "success"
        )

    except Exception:

        db.session.rollback()

        raise

    return redirect(
        url_for("admin.order_details", order_id=order.id)
    )
# =====================================
# CUSTOMER MANAGEMENT
# =====================================

# VIEW AND SEARCH CUSTOMERS
@admin_bp.route("/customers")
def manage_customers():

    search = request.args.get("q", "").strip()

    query = User.query.filter(
        User.role == "CUSTOMER"
    )

    if search:

        pattern = f"%{search}%"

        query = query.filter(
            or_(
                User.full_name.ilike(pattern),
                User.email.ilike(pattern)
            )
        )

    customers = query.order_by(
        User.created_at.desc()
    ).all()

    return render_template(
        "admin/customers.html",
        customers=customers,
        search=search
    )


# CUSTOMER DETAILS
@admin_bp.route("/customers/<int:customer_id>")
def customer_details(customer_id):

    customer = User.query.filter_by(
        id=customer_id,
        role="CUSTOMER"
    ).first_or_404()

    orders = Order.query.filter_by(
        customer_id=customer.id
    ).order_by(
        Order.created_at.desc()
    ).all()

    return render_template(
        "admin/customer_details.html",
        customer=customer,
        orders=orders
    )


# ACTIVATE / DEACTIVATE CUSTOMER
@admin_bp.route(
    "/customers/<int:customer_id>/status",
    methods=["POST"]
)
def update_customer_status(customer_id):

    customer = User.query.filter_by(
        id=customer_id,
        role="CUSTOMER"
    ).first_or_404()

    action = request.form.get("action")

    if action == "deactivate":
        customer.is_active = False

    elif action == "activate":
        customer.is_active = True

    else:
        flash("Invalid customer action.", "danger")
        return redirect(url_for("admin.manage_customers"))

    try:
        db.session.commit()

        flash(
            "Customer account updated successfully!",
            "success"
        )

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("admin.manage_customers"))
# =====================================
# SALES REPORTS & ANALYTICS
# =====================================

@admin_bp.route("/reports")
def sales_reports():

    # ORDER SUMMARY
    summary = db.session.execute(text("""
        SELECT
            COUNT(*) AS total_orders,

            SUM(status = 'DELIVERED') AS delivered_orders,

            SUM(status = 'PENDING') AS pending_orders,

            SUM(status = 'CANCELLED') AS cancelled_orders,

            COALESCE(
                SUM(
                    CASE
                        WHEN status = 'DELIVERED'
                        THEN total_amount
                        ELSE 0
                    END
                ), 0
            ) AS total_revenue,

            COALESCE(
                AVG(
                    CASE
                        WHEN status = 'DELIVERED'
                        THEN total_amount
                        ELSE NULL
                    END
                ), 0
            ) AS average_order_value

        FROM orders
    """)).mappings().one()

    # DAILY SALES - LAST 7 DAYS
    daily_sales = db.session.execute(text("""
        SELECT
            DATE(created_at) AS sale_date,
            COUNT(*) AS order_count,
            SUM(total_amount) AS revenue

        FROM orders

        WHERE status = 'DELIVERED'
          AND created_at >= DATE_SUB(
              CURRENT_DATE, INTERVAL 6 DAY
          )

        GROUP BY DATE(created_at)
        ORDER BY sale_date ASC
    """)).mappings().all()

    # TOP-SELLING PRODUCTS
    top_products = db.session.execute(text("""
        SELECT
            oi.product_name,
            oi.sku,
            SUM(oi.quantity) AS units_sold,
            SUM(oi.line_total) AS revenue

        FROM order_items oi

        JOIN orders o ON o.id = oi.order_id

        WHERE o.status = 'DELIVERED'

        GROUP BY oi.product_id, oi.product_name, oi.sku

        ORDER BY revenue DESC

        LIMIT 5
    """)).mappings().all()

    return render_template(
        "admin/reports.html",
        summary=summary,
        daily_sales=daily_sales,
        top_products=top_products
    )