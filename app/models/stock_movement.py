
from app.extensions import db
from sqlalchemy.dialects.mysql import BIGINT


class StockMovement(db.Model):

    __tablename__ = "stock_movements"

    id = db.Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    product_id = db.Column(
        BIGINT(unsigned=True),
        db.ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False
    )

    changed_by = db.Column(
        BIGINT(unsigned=True),
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    movement_type = db.Column(
        db.Enum("IN", "OUT", "ADJUSTMENT"),
        nullable=False
    )

    quantity_change = db.Column(
        db.Integer,
        nullable=False
    )

    reason = db.Column(
        db.String(255)
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    product = db.relationship(
        "Product",
        backref="stock_movements"
    )

    user = db.relationship(
        "User",
        backref="stock_changes"
    )
