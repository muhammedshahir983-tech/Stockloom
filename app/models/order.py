
from app.extensions import db
from sqlalchemy.dialects.mysql import BIGINT


class Order(db.Model):

    __tablename__ = "orders"

    id = db.Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    order_number = db.Column(
        db.String(40),
        unique=True,
        nullable=False
    )

    customer_id = db.Column(
        BIGINT(unsigned=True),
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    status = db.Column(
        db.Enum(
            "PENDING",
            "CONFIRMED",
            "SHIPPED",
            "DELIVERED",
            "CANCELLED"
        ),
        nullable=False,
        default="PENDING"
    )

    total_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    currency = db.Column(
        db.CHAR(3),
        nullable=False,
        default="INR"
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    updated_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )

    customer = db.relationship("User")

    items = db.relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )
