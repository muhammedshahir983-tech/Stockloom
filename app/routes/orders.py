from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    abort,
    current_app
)

from flask_login import current_user, login_required

from decimal import Decimal
from datetime import datetime
import secrets

from app.extensions import db

from app.models import (
    Product,
    Order,
    OrderItem,
    StockMovement
)


orders_bp = Blueprint(
    "orders",
    __name__,
    url_prefix="/shop"
)


# CUSTOMER SHOPPING PAGE
@orders_bp.route("/")
def shop():

    products = Product.query.filter(
        Product.is_active.is_(True),
        Product.stock_qty > 0
    ).order_by(Product.name.asc()).all()

    return render_template(
        "shop/products.html",
        products=products
    )


# ADD PRODUCT TO CART
@orders_bp.route(
    "/cart/add/<int:product_id>",
    methods=["POST"]
)
def add_to_cart(product_id):

    product = Product.query.filter_by(
        id=product_id,
        is_active=True
    ).first_or_404()

    try:
        quantity = int(request.form.get("quantity", "1"))
    except (ValueError, TypeError):
        flash("Please enter a valid quantity.", "danger")
        return redirect(url_for("orders.shop"))

    if quantity <= 0:
        flash("Quantity must be greater than zero.", "danger")
        return redirect(url_for("orders.shop"))

    cart = session.get("cart", {})

    if not isinstance(cart, dict):
        cart = {}

    product_key = str(product.id)
    current_quantity = int(cart.get(product_key, 0))

    if current_quantity + quantity > product.stock_qty:
        flash("Requested quantity exceeds available stock.", "danger")
        return redirect(url_for("orders.shop"))

    cart[product_key] = current_quantity + quantity
    session["cart"] = cart

    flash("Product added to cart successfully!", "success")

    return redirect(url_for("orders.view_cart"))


# VIEW SHOPPING CART
@orders_bp.route("/cart")
def view_cart():

    cart = session.get("cart", {})

    if not isinstance(cart, dict):
        cart = {}

    cart_items = []
    total = Decimal("0.00")

    for product_id, quantity in cart.items():

        try:
            product_id = int(product_id)
            quantity = int(quantity)

            if product_id <= 0 or quantity <= 0:
                continue

        except (ValueError, TypeError):
            continue

        product = Product.query.filter_by(
            id=product_id,
            is_active=True
        ).first()

        if product:

            line_total = product.price * quantity

            cart_items.append({
                "product": product,
                "quantity": quantity,
                "line_total": line_total
            })

            total += line_total

    return render_template(
        "shop/cart.html",
        cart_items=cart_items,
        total=total
    )


# REMOVE PRODUCT FROM CART
@orders_bp.route(
    "/cart/remove/<int:product_id>",
    methods=["POST"]
)
def remove_from_cart(product_id):

    cart = session.get("cart", {})

    if not isinstance(cart, dict):
        cart = {}

    cart.pop(str(product_id), None)

    session["cart"] = cart

    flash("Product removed from cart.", "success")

    return redirect(url_for("orders.view_cart"))


# CUSTOMER CHECKOUT
@orders_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():

    if current_user.role != "CUSTOMER":
        abort(403)

    cart = session.get("cart", {})

    if not isinstance(cart, dict) or not cart:
        flash("Your shopping cart is empty.", "warning")
        return redirect(url_for("orders.view_cart"))

    # Validate cart quantities
    cart_quantities = {}

    try:
        for product_id, quantity in cart.items():

            product_id = int(product_id)
            quantity = int(quantity)

            if product_id <= 0 or quantity <= 0:
                raise ValueError

            cart_quantities[product_id] = quantity

    except (ValueError, TypeError):
        flash("Your cart contains invalid items.", "danger")
        return redirect(url_for("orders.view_cart"))

    # Lock product rows during order placement
    query = Product.query.filter(
        Product.id.in_(cart_quantities.keys()),
        Product.is_active.is_(True)
    ).order_by(Product.id.asc())

    if request.method == "POST":
        query = query.with_for_update()

    products = query.all()

    if len(products) != len(cart_quantities):
        flash(
            "One or more products are no longer available.",
            "danger"
        )
        return redirect(url_for("orders.view_cart"))

    cart_items = []
    total = Decimal("0.00")

    for product in products:

        quantity = cart_quantities[product.id]

        if quantity > product.stock_qty:

            flash(
                f"Insufficient stock for {product.name}.",
                "danger"
            )

            return redirect(url_for("orders.view_cart"))

        line_total = product.price * quantity

        total += line_total

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "line_total": line_total
        })

    # DISPLAY CHECKOUT PAGE
    if request.method == "GET":

        return render_template(
            "shop/checkout.html",
            cart_items=cart_items,
            total=total
        )

    # CREATE ORDER
    try:

        order_number = (
            f"SL-{datetime.utcnow():%Y%m%d%H%M%S}-"
            f"{secrets.token_hex(3).upper()}"
        )

        order = Order(
            order_number=order_number,
            customer_id=current_user.id,
            status="PENDING",
            total_amount=total,
            currency="INR"
        )

        db.session.add(order)

        db.session.flush()

        # PROCESS EACH PRODUCT
        for product in products:

            quantity = cart_quantities[product.id]

            line_total = product.price * quantity

            # Deduct available stock
            product.stock_qty -= quantity

            # Create order item
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                sku=product.sku,
                quantity=quantity,
                unit_price=product.price,
                line_total=line_total
            )

            db.session.add(order_item)

            # Record stock movement
            movement = StockMovement(
                product_id=product.id,
                changed_by=current_user.id,
                movement_type="OUT",
                quantity_change=-quantity,
                reason=f"Customer order {order_number}"
            )

            db.session.add(movement)

        # Commit the complete transaction
        db.session.commit()

        # Clear shopping cart
        session.pop("cart", None)

        flash(
            "Your order was placed successfully!",
            "success"
        )

        return redirect(
            url_for(
                "orders.order_confirmation",
                order_id=order.id
            )
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Order creation failed"
        )

        flash(
            "Unable to place your order. Please try again.",
            "danger"
        )

        return redirect(url_for("orders.view_cart"))


# ORDER CONFIRMATION
@orders_bp.route("/orders/<int:order_id>")
@login_required
def order_confirmation(order_id):

    if current_user.role != "CUSTOMER":
        abort(403)

    order = Order.query.filter_by(
        id=order_id,
        customer_id=current_user.id
    ).first_or_404()

    return render_template(
        "shop/order_success.html",
        order=order
    )
# =====================================
# CUSTOMER ORDER HISTORY
# =====================================

@orders_bp.route("/my-orders")
@login_required
def my_orders():

    if current_user.role != "CUSTOMER":
        abort(403)

    orders = Order.query.filter_by(
        customer_id=current_user.id
    ).order_by(
        Order.created_at.desc()
    ).all()

    return render_template(
        "shop/my_orders.html",
        orders=orders
    )


# CUSTOMER ORDER DETAILS
@orders_bp.route("/my-orders/<int:order_id>")
@login_required
def customer_order_details(order_id):

    if current_user.role != "CUSTOMER":
        abort(403)

    order = Order.query.filter_by(
        id=order_id,
        customer_id=current_user.id
    ).first_or_404()

    return render_template(
        "shop/customer_order_details.html",
        order=order
    )