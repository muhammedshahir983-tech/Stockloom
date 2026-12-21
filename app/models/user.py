from flask_login import UserMixin

from sqlalchemy.dialects.mysql import BIGINT

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app.extensions import db


class User(UserMixin, db.Model):

    __tablename__ = "users"

    # PRIMARY KEY
    id = db.Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    # USER INFORMATION
    full_name = db.Column(
        db.String(120),
        nullable=False
    )

    email = db.Column(
        db.String(255),
        unique=True,
        nullable=False
    )

    # PASSWORD
    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    # USER ROLE
    role = db.Column(
        db.Enum("ADMIN", "CUSTOMER"),
        nullable=False,
        default="CUSTOMER"
    )

    # ACCOUNT STATUS
    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    # TIMESTAMPS
    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    updated_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )

    # SET PASSWORD
    def set_password(self, password):

        self.password_hash = generate_password_hash(password)

    # VERIFY PASSWORD
    def check_password(self, password):

        return check_password_hash(
            self.password_hash,
            password
        )