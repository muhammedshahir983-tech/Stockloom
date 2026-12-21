
from pathlib import Path

from app import create_app
from app.models import Product
from app.extensions import db


BASE_DIR = Path(__file__).resolve().parents[1]

IMAGE_MAP = {
    "LAP001": "images/dell-laptop.jpg",
    "MOBILES": "images/samsung-s24.jpg"
}


app = create_app()

with app.app_context():

    updates = []

    for sku, image_key in IMAGE_MAP.items():

        image_path = BASE_DIR / "app" / "static" / image_key

        if not image_path.is_file():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        product = Product.query.filter_by(sku=sku).first()

        if product is None:
            raise ValueError(f"Product not found: {sku}")

        updates.append((product, image_key))

    for product, image_key in updates:
        product.image_key = image_key
        print(f"Image connected: {product.name}")

    db.session.commit()

    print("All product images updated successfully!")
