"""
Byte Bistro Recipe Database - IS 202 Group 1
A simple Flask web app that stores recipes in our Deliverable 3 database tables.
"""
import os

from flask import Flask, render_template, request, redirect, url_for, abort
from sqlalchemy import or_, func

from models import db_session, init_db, Recipe, Ingredient, RecipeIngredient, RecipeStep

app = Flask(__name__)
init_db()  # create tables and sample data on first start


@app.teardown_appcontext
def remove_session(exception=None):
    db_session.remove()


# Screen 1: Recipe list with search
@app.get("/")
def recipes():
    q = request.args.get("q", "").strip()
    query = db_session.query(Recipe)
    if q:
        like = f"%{q}%"
        query = (query.outerjoin(Recipe.ingredient_links).outerjoin(RecipeIngredient.ingredient)
                 .filter(or_(Recipe.name.ilike(like), Ingredient.name.ilike(like))).distinct())
    return render_template("recipes.html", recipes=query.order_by(Recipe.name).all(), q=q)


def save_recipe(recipe):
    f = request.form
    recipe.name = f["name"].strip()
    recipe.description = f.get("description", "").strip()

    # ingredients -> recipe_ingredients table
    recipe.ingredient_links.clear()
    db_session.flush()
    seen = set()
    for name, qty, unit in zip(f.getlist("ing_name"), f.getlist("ing_qty"), f.getlist("ing_unit")):
        name = name.strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        ingredient = db_session.query(Ingredient).filter(func.lower(Ingredient.name) == name.lower()).first()
        if ingredient is None:
            ingredient = Ingredient(name=name)
            db_session.add(ingredient)
            db_session.flush()
        try:
            quantity = float(qty)
        except ValueError:
            quantity = 1
        recipe.ingredient_links.append(RecipeIngredient(ingredient=ingredient, quantity=quantity, unit=unit.strip() or "each"))

    # steps -> recipe_steps table (one per line)
    recipe.steps.clear()
    db_session.flush()
    lines = [line.strip() for line in f.get("steps", "").splitlines() if line.strip()]
    for number, text in enumerate(lines, start=1):
        recipe.steps.append(RecipeStep(step_number=number, instruction=text))


# Screen 2: Add Recipe form
@app.route("/recipes/new", methods=["GET", "POST"])
def new_recipe():
    if request.method == "POST" and request.form.get("name", "").strip():
        recipe = Recipe()
        db_session.add(recipe)
        save_recipe(recipe)
        db_session.commit()
        return redirect(url_for("recipe_detail", recipe_id=recipe.recipe_id))
    return render_template("recipe_form.html", recipe=None)


# Screen 3: Recipe page (displays the saved data)
@app.get("/recipes/<int:recipe_id>")
def recipe_detail(recipe_id):
    recipe = db_session.get(Recipe, recipe_id) or abort(404)
    return render_template("recipe_detail.html", recipe=recipe)


# Screen 4: Edit Recipe form
@app.route("/recipes/<int:recipe_id>/edit", methods=["GET", "POST"])
def edit_recipe(recipe_id):
    recipe = db_session.get(Recipe, recipe_id) or abort(404)
    if request.method == "POST" and request.form.get("name", "").strip():
        save_recipe(recipe)
        db_session.commit()
        return redirect(url_for("recipe_detail", recipe_id=recipe.recipe_id))
    return render_template("recipe_form.html", recipe=recipe)


# Screen 5: Ingredients list and add form
@app.route("/ingredients", methods=["GET", "POST"])
def ingredients():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name and not db_session.query(Ingredient).filter(func.lower(Ingredient.name) == name.lower()).first():
            db_session.add(Ingredient(name=name))
            db_session.commit()
        return redirect(url_for("ingredients"))
    return render_template("ingredients.html", ingredients=db_session.query(Ingredient).order_by(Ingredient.name).all())


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), debug=True)
