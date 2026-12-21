from getpass import getpass

from app import create_app
from app.extensions import db
from app.models import User

app = create_app()

with app.app_context():

    print("\n========== STOCKLOOM ADMIN SETUP ==========\n")

    name = input("Administrator name: ").strip()
    email = input("Administrator email: ").strip().lower()

    if not name or not email:
        print("Name and email are required.")

    else:
        existing = User.query.filter_by(email=email).first()

        if existing:
            print("This email is already registered.")
        else:
            password = getpass("Enter administrator password: ")

            if len(password) < 12:
                print("Password must contain at least 12 characters.")

            else:
                confirm = getpass("Confirm password: ")

                if password != confirm:
                    print("Passwords do not match.")

                else:
                    admin = User(
                        full_name=name,
                        email=email,
                        role="ADMIN"
                    )

                    admin.set_password(password)

                    db.session.add(admin)
                    db.session.commit()

                    print("\nAdministrator created successfully!")
                    print("You can now access StockLoom as an admin.")