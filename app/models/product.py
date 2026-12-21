from app.extensions import db
from sqlalchemy.dialects.mysql import BIGINT, INTEGER


class Product(db.Model):

    __tablename__ = "products"

    id = db.Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    category_id = db.Column(
        BIGINT(unsigned=True),
        db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True
    )

    sku = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    description = db.Column(db.Text)

    price = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    stock_qty = db.Column(
        INTEGER(unsigned=True),
        nullable=False,
        default=0
    )

    low_stock_threshold = db.Column(
        INTEGER(unsigned=True),
        nullable=False,
        default=5
    )

    image_key = db.Column(
        db.String(512)
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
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

    category = db.relationship(
        "Category",
        back_populates="products"
    )