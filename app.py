"""
Byte Bistro Recipe Database - IS 202 Group 1
A small Flask web app that stores and displays recipes using the six tables
from our Deliverable 3 database design.
"""
import os
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from sqlalchemy import or_, func

from models import (db_session, init_db, User, Category, Recipe, Ingredient,
                    RecipeIngredient, RecipeStep, STATUSES)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "byte-bistro-dev-key")

init_db()  # create tables and sample data on first start


@app.teardown_appcontext
def remove_session(exception=None):
    db_session.remove()


# ---------- signed-in user (owner and head chef can edit; staff can only view) ----------

def current_user():
    user = db_session.get(User, session.get("user_id", 1))
    return user or db_session.query(User).first()


def can_edit():
    user = current_user()
    return user is not None and user.role in ("owner", "head_chef")


def editors_only(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not can_edit():
            flash("Only the owner and head chef can make changes. Staff accounts are view only.", "warning")
            return redirect(request.referrer or url_for("recipes"))
        return view(*args, **kwargs)
    return wrapper


@app.context_processor
def globals_for_templates():
    return {"me": current_user(), "can_edit": can_edit(),
            "all_users": db_session.query(User).order_by(User.user_id).all()}


@app.post("/switch-user")
def switch_user():
    session["user_id"] = int(request.form["user_id"])
    return redirect(request.referrer or url_for("recipes"))


# ---------- Screen 1: Recipe search (UC-03) ----------

@app.get("/")
def recipes():
    q = request.args.get("q", "").strip()
    category_id = request.args.get("category", type=int)
    status = request.args.get("status", "")

    query = db_session.query(Recipe)
    if q:
        like = f"%{q}%"
        query = (query.outerjoin(Recipe.ingredient_links).outerjoin(RecipeIngredient.ingredient)
                 .filter(or_(Recipe.name.ilike(like), Ingredient.name.ilike(like))).distinct())
    if category_id:
        query = query.filter(Recipe.category_id == category_id)
    if status in STATUSES:
        query = query.filter(Recipe.status == status)

    return render_template("recipes.html", recipes=query.order_by(Recipe.name).all(),
                           categories=db_session.query(Category).order_by(Category.name).all(),
                           statuses=STATUSES, q=q, category_id=category_id, status=status)


# ---------- Screen 2: Add and edit recipe form (UC-01, UC-02) ----------

def save_recipe_from_form(recipe):
    f = request.form
    recipe.name = f["name"].strip()
    recipe.description = f.get("description", "").strip()
    recipe.category_id = int(f["category_id"]) if f.get("category_id") else None
    recipe.status = f.get("status") if f.get("status") in STATUSES else "planned"
    recipe.servings = f.get("servings", type=int)
    recipe.prep_time_min = f.get("prep_time_min", type=int)
    recipe.cook_time_min = f.get("cook_time_min", type=int)

    # ingredients: rows of name + quantity + unit (recipe_ingredients table)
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
            ingredient = Ingredient(name=name.title())
            db_session.add(ingredient)
            db_session.flush()
        try:
            quantity = float(qty)
        except ValueError:
            quantity = 1
        recipe.ingredient_links.append(RecipeIngredient(ingredient=ingredient, quantity=quantity,
                                                        unit=unit.strip() or "each"))

    # steps: one per line (recipe_steps table)
    recipe.steps.clear()
    db_session.flush()
    lines = [line.strip() for line in f.get("steps", "").splitlines() if line.strip()]
    for number, text in enumerate(lines, start=1):
        recipe.steps.append(RecipeStep(step_number=number, instruction=text))


def form_errors():
    if not request.form.get("name", "").strip():
        return "Recipe name is required."
    return None


@app.route("/recipes/new", methods=["GET", "POST"])
@editors_only
def new_recipe():
    if request.method == "POST":
        error = form_errors()
        if error:
            flash(error, "danger")
        else:
            recipe = Recipe(created_by=current_user().user_id)
            db_session.add(recipe)
            save_recipe_from_form(recipe)
            db_session.commit()
            flash(f"Recipe \"{recipe.name}\" was saved.", "success")
            return redirect(url_for("recipe_detail", recipe_id=recipe.recipe_id))
    return render_template("recipe_form.html", recipe=None, **form_choices())


@app.route("/recipes/<int:recipe_id>/edit", methods=["GET", "POST"])
@editors_only
def edit_recipe(recipe_id):
    recipe = db_session.get(Recipe, recipe_id) or abort(404)
    if request.method == "POST":
        error = form_errors()
        if error:
            flash(error, "danger")
        else:
            save_recipe_from_form(recipe)
            db_session.commit()
            flash(f"Changes to \"{recipe.name}\" were saved.", "success")
            return redirect(url_for("recipe_detail", recipe_id=recipe.recipe_id))
    return render_template("recipe_form.html", recipe=recipe, **form_choices())


@app.post("/recipes/<int:recipe_id>/delete")
@editors_only
def delete_recipe(recipe_id):
    recipe = db_session.get(Recipe, recipe_id) or abort(404)
    name = recipe.name
    db_session.delete(recipe)
    db_session.commit()
    flash(f"Recipe \"{name}\" was deleted.", "success")
    return redirect(url_for("recipes"))


def form_choices():
    return {"categories": db_session.query(Category).order_by(Category.name).all(),
            "ingredients": db_session.query(Ingredient).order_by(Ingredient.name).all(),
            "statuses": STATUSES}


# ---------- Screen 3: Recipe card report ----------

@app.get("/recipes/<int:recipe_id>")
def recipe_detail(recipe_id):
    recipe = db_session.get(Recipe, recipe_id) or abort(404)
    return render_template("recipe_detail.html", recipe=recipe)


# ---------- Screen 4: Ingredients (UC-04, UC-05) ----------

@app.route("/ingredients", methods=["GET", "POST"])
def ingredients():
    if request.method == "POST":
        if not can_edit():
            flash("Only the owner and head chef can add ingredients.", "warning")
            return redirect(url_for("ingredients"))
        name = request.form.get("name", "").strip()
        if not name:
            flash("Ingredient name is required.", "danger")
        elif db_session.query(Ingredient).filter(func.lower(Ingredient.name) == name.lower()).first():
            flash(f"\"{name}\" is already in the ingredient list.", "warning")
        else:
            db_session.add(Ingredient(name=name.title()))
            db_session.commit()
            flash(f"Ingredient \"{name.title()}\" was added.", "success")
        return redirect(url_for("ingredients"))

    rows = (db_session.query(Ingredient, func.count(RecipeIngredient.recipe_id))
            .outerjoin(RecipeIngredient).group_by(Ingredient.ingredient_id).order_by(Ingredient.name).all())
    return render_template("ingredients.html", rows=rows)


@app.route("/ingredients/<int:ingredient_id>/edit", methods=["GET", "POST"])
@editors_only
def edit_ingredient(ingredient_id):
    ingredient = db_session.get(Ingredient, ingredient_id) or abort(404)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        clash = (db_session.query(Ingredient)
                 .filter(func.lower(Ingredient.name) == name.lower(), Ingredient.ingredient_id != ingredient_id)
                 .first())
        if not name:
            flash("Ingredient name is required.", "danger")
        elif clash:
            flash(f"\"{name}\" is already in the ingredient list.", "warning")
        else:
            ingredient.name = name
            db_session.commit()
            flash("Ingredient updated.", "success")
            return redirect(url_for("ingredients"))
    return render_template("ingredient_edit.html", ingredient=ingredient)


# ---------- Screen 5: Recipe summary report ----------

@app.get("/report")
def report():
    all_recipes = db_session.query(Recipe).order_by(Recipe.status, Recipe.name).all()
    by_status = {s: sum(1 for r in all_recipes if r.status == s) for s in STATUSES}
    by_category = (db_session.query(Category.name, func.count(Recipe.recipe_id))
                   .outerjoin(Recipe).group_by(Category.category_id).order_by(Category.name).all())
    return render_template("report.html", recipes=all_recipes, by_status=by_status, by_category=by_category,
                           ingredient_count=db_session.query(Ingredient).count())


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), debug=True)
