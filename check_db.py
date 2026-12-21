from app import create_app
from app.extensions import db
from sqlalchemy import text

app = create_app()

print("Checking Flask database configuration...")

print("Database URL:", db.engine.url.render_as_string(
    hide_password=True
) if False else "Will check inside application context")

with app.app_context():
    try:
        print("Database URL:", db.engine.url.render_as_string(
            hide_password=True
        ))

        result = db.session.execute(
            text("SELECT DATABASE(), CURRENT_USER()")
        ).fetchone()

        print("\nSUCCESS! Database connection established.")
        print("Database:", result[0])
        print("Connected user:", result[1])

    except Exception as error:
        print("\nDATABASE CONNECTION FAILED")
        print("Error type:", type(error).__name__)
        print("Error details:", str(error))

    finally:
        db.session.remove()