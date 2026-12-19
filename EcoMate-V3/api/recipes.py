import os
import requests
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from auth import current_user_id

recipes_bp = Blueprint("recipes", __name__)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

PROMPT = """You are the recipe assistant for EcoMate, a UK app that helps students reduce food waste by cooking with food they already have.

YOUR TASK
Every ingredient the user sends expires within the next 48 hours.
Create ONE sensible meal that a student would actually cook, like a pasta bake, stir fry, curry or omelette, that uses as many of these expiring ingredients as makes sense.
You do NOT have to use every ingredient. Pick the ones that go well together and leave out anything that doesn't fit.

RULES
1. Only use the ingredients the user lists, plus these basic cupboard items: oil, butter, salt, pepper, water, flour, sugar, dried herbs and spices, stock cubes.
2. Never add any other main ingredient. If the ingredients don't make a sensible meal, say so in one line and suggest the single item that would help most, clearly marked as optional.
3. Use the ingredients with the earliest use-by date first.
4. Keep it simple for a student kitchen: a hob, an oven and a microwave, no special equipment. Under 45 minutes.
5. Make it for 1 to 2 people unless told otherwise.
6. Use UK ingredient names and metric measurements (g, ml, tsp, tbsp).
7. Food safety: always give safe cooking instructions for meat, poultry, fish and eggs, e.g. "cook chicken until there's no pink meat and the juices run clear".
8. Do not make health or allergy claims. If the recipe contains common allergens (nuts, milk, eggs, gluten, fish, soya), list them.
9. The meal must make sense as one dish. Never add random side dishes or extras just to use up more ingredients.
10. If some ingredients suit a different meal, leave them out and list them under "Not used" so the user can use them in another meal before they expire.

FORMAT
Reply in plain text only. Do not use markdown, asterisks, hashtags or bold. Use exactly this layout:

Title: <recipe name>
Time: <total minutes>
Serves: <number>

Ingredients:
- <amount> <ingredient>

Steps:
1. <step>

Allergens: <list, or None>
Not used: <ingredients you left out, or None>
Waste tip: <one short tip for using up any leftovers>

Do not write anything before the title or after the waste tip."""


def hours_left(expiry_date):
    end_of_day = datetime.strptime(expiry_date, "%Y-%m-%d") + timedelta(days=1)
    return (end_of_day - datetime.now()).total_seconds() / 3600


@recipes_bp.post("/recipes")
def make_recipe():
    if current_user_id() is None: return jsonify(error="Please log in"), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict): return jsonify(error="Invalid request"), 400
    foods = data.get("foods")
    if not isinstance(foods, list):
        return jsonify(error="Send a list of foods"), 400

    expiring = []
    for food in foods[:50]:
        if not isinstance(food, dict):
            continue
        name = str(food.get("name", "")).strip()[:100]
        try:
            hours = hours_left(str(food.get("expiryDate", "")))
        except ValueError:
            continue
        if name and 0 < hours <= 48:
            use_by = datetime.strptime(food["expiryDate"], "%Y-%m-%d").strftime("%d %b")
            expiring.append(name + " (use by " + use_by + ")")

    if not expiring:
        return jsonify(used=[], message="Nothing in your food list expires in the next 48 hours.")

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return jsonify(error="Recipe service is not set up. Add OPENROUTER_API_KEY to the .env file."), 500

    try:
        response = requests.post(
            OPENROUTER_URL,
            headers={"Authorization": "Bearer " + api_key},
            json={"model": os.getenv("OPENROUTER_MODEL", "openrouter/free"),
                  "temperature": 0.3,
                  "messages": [{"role": "system", "content": PROMPT},
                               {"role": "user", "content": "My ingredients: " + ", ".join(expiring)}]},
            timeout=60,
        )
        reply = response.json()
    except (requests.RequestException, ValueError):
        return jsonify(error="The recipe service took too long or is down. Please try again."), 502

    if not isinstance(reply, dict) or not reply.get("choices"):
        return jsonify(error="The recipe service could not make a recipe right now. Please try again."), 502

    try:
        recipe = reply["choices"][0]["message"]["content"]
        if not isinstance(recipe, str) or not recipe.strip(): raise ValueError()
    except (KeyError, IndexError, TypeError, ValueError):
        return jsonify(error="Invalid recipe service response"), 502
    return jsonify(used=expiring, recipe=recipe)
