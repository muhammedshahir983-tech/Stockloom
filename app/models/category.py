from app.extensions import db
from sqlalchemy.dialects.mysql import BIGINT


class Category(db.Model):

    __tablename__ = "categories"

    id = db.Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    description = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    products = db.relationship(
        "Product",
        back_populates="category"
    )