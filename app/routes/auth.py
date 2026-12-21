from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User
from app.forms import RegistrationForm, LoginForm


# Create Authentication Blueprint
auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/auth"
)


# CUSTOMER REGISTRATION
@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("auth.account"))

    form = RegistrationForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:
            flash("Email already registered.", "danger")
            return render_template(
                "auth/register.html",
                form=form
            )

        user = User(
            full_name=form.full_name.data.strip(),
            email=email,
            role="CUSTOMER"
        )

        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.commit()

            flash(
                "Registration successful! Please log in.",
                "success"
            )

            return redirect(url_for("auth.login"))

        except IntegrityError:
            db.session.rollback()

            flash(
                "This email is already registered.",
                "danger"
            )

    return render_template(
        "auth/register.html",
        form=form
    )


# CUSTOMER LOGIN
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("auth.account"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        user = User.query.filter_by(
            email=email
        ).first()

        if (
            user
            and user.check_password(form.password.data)
            and user.is_active
        ):

            login_user(
                user,
                remember=form.remember_me.data
            )

            flash("Login successful!", "success")

            if user.role == "ADMIN":
               return redirect(url_for("admin.dashboard"))

            return redirect(url_for("auth.account"))

        flash("Invalid email or password.", "danger")

    return render_template(
        "auth/login.html",
        form=form
    )


# CUSTOMER ACCOUNT
@auth_bp.route("/account")
@login_required
def account():

    return render_template(
        "auth/account.html",
        user=current_user
    )


# LOGOUT
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash(
        "You have logged out successfully.",
        "success"
    )

    return redirect(url_for("auth.login"))