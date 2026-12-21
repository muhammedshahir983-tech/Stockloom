
from app.extensions import db
from sqlalchemy.dialects.mysql import BIGINT, INTEGER


class OrderItem(db.Model):

    __tablename__ = "order_items"

    id = db.Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    order_id = db.Column(
        BIGINT(unsigned=True),
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False
    )

    product_id = db.Column(
        BIGINT(unsigned=True),
        db.ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False
    )

    product_name = db.Column(
        db.String(150),
        nullable=False
    )

    sku = db.Column(
        db.String(50),
        nullable=False
    )

    quantity = db.Column(
        INTEGER(unsigned=True),
        nullable=False
    )

    unit_price = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    line_total = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    order = db.relationship(
        "Order",
        back_populates="items"
    )

    product = db.relationship("Product")
