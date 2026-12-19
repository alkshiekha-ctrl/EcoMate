import os
import requests
from flask import Blueprint, jsonify

products_bp = Blueprint("products", __name__)

OFF_URL = ("https://world.openfoodfacts.org/api/v3/product/{barcode}?fields=product_name,brands,quantity,categories")


@products_bp.get("/products/<barcode>")
def products_by_barcode(barcode):
    #This will check and reject anything that does not look like a barcode
    if not (barcode.isascii() and barcode.isdigit() and 8 <= len(barcode) <= 14):
        return jsonify(error = "Barcode must be 8 to 14 digits"), 400

    #Database requires apps to identify themselves with a User-Agent
    user_agent = os.getenv("OFF_USER_AGENT", "EcoMate/0.1")
    try:
        response = requests.get(
            OFF_URL.format(barcode=barcode),
            headers={'User-Agent': user_agent},
            timeout=5,
        )
    except requests.RequestException:
        return jsonify(error="Could not reach the product database"), 502

    #Reads the reply and deals with not-found cases
    try:
        data = response.json()
    except ValueError:
        return jsonify(error="Unexpected reply from the product database"), 502

    #Finds the product part of the reply, returns 404 if missing
    product = data.get("product") if isinstance(data, dict) else None
    if not product:
        return jsonify(error="Product not found"), 404

    #Returns only what the app's form can use
    return jsonify(
        name = product.get("product_name", ""),
        brand = product.get("brands", ""),
        size = product.get("quantity", ""),
        category_hint = product.get("categories", ""),
    )