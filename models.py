"""
Database tables for Byte Bistro. These match our Deliverable 3 design:
users, categories, recipes, ingredients, recipe_ingredients, recipe_steps.

The app uses PostgreSQL when DATABASE_URL is set (for example on Render).
Without it, it uses a local SQLite file so the app can run on any computer.
"""
import os
from datetime import datetime

from sqlalchemy import (create_engine, Column, Integer, String, Text, Numeric, DateTime,
                        ForeignKey, UniqueConstraint, CheckConstraint)
from sqlalchemy.orm import declarative_base, relationship, scoped_session, sessionmaker

STATUSES = ["current", "planned", "archived"]
ROLES = ["owner", "head_chef", "staff"]


def database_url():
    url = os.environ.get("DATABASE_URL", "sqlite:///byte_bistro.db")
    # Render gives postgres:// URLs; SQLAlchemy needs the psycopg driver name
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


engine = create_engine(database_url(), pool_pre_ping=True)
db_session = scoped_session(sessionmaker(bind=engine))
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    user_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    role = Column(String(20), nullable=False, default="staff")
    created_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (CheckConstraint("role IN ('owner', 'head_chef', 'staff')", name="ck_users_role"),)

    @property
    def role_label(self):
        return self.role.replace("_", " ").title()


class Category(Base):
    __tablename__ = "categories"
    category_id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)
    recipes = relationship("Recipe", back_populates="category")


class Recipe(Base):
    __tablename__ = "recipes"
    recipe_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    category_id = Column(Integer, ForeignKey("categories.category_id"))
    status = Column(String(20), nullable=False, default="planned")
    servings = Column(Integer)
    prep_time_min = Column(Integer)
    cook_time_min = Column(Integer)
    created_by = Column(Integer, ForeignKey("users.user_id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    __table_args__ = (CheckConstraint("status IN ('current', 'planned', 'archived')", name="ck_recipes_status"),)

    category = relationship("Category", back_populates="recipes")
    author = relationship("User")
    ingredient_links = relationship("RecipeIngredient", back_populates="recipe",
                                    cascade="all, delete-orphan")
    steps = relationship("RecipeStep", back_populates="recipe", cascade="all, delete-orphan",
                         order_by="RecipeStep.step_number")

    @property
    def total_time(self):
        return (self.prep_time_min or 0) + (self.cook_time_min or 0)


class Ingredient(Base):
    __tablename__ = "ingredients"
    ingredient_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"
    recipe_id = Column(Integer, ForeignKey("recipes.recipe_id", ondelete="CASCADE"), primary_key=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.ingredient_id"), primary_key=True)
    quantity = Column(Numeric(8, 2), nullable=False)
    unit = Column(String(20), nullable=False)

    recipe = relationship("Recipe", back_populates="ingredient_links")
    ingredient = relationship("Ingredient")

    @property
    def quantity_text(self):
        q = float(self.quantity)
        return str(int(q)) if q.is_integer() else f"{q:g}"


class RecipeStep(Base):
    __tablename__ = "recipe_steps"
    step_id = Column(Integer, primary_key=True)
    recipe_id = Column(Integer, ForeignKey("recipes.recipe_id", ondelete="CASCADE"), nullable=False)
    step_number = Column(Integer, nullable=False)
    instruction = Column(Text, nullable=False)
    __table_args__ = (UniqueConstraint("recipe_id", "step_number"),)

    recipe = relationship("Recipe", back_populates="steps")


def init_db():
    """Create the six tables and load the Deliverable 3 sample data if the database is empty."""
    Base.metadata.create_all(engine)
    try:
        _load_sample_data()
    finally:
        # Close start-up connections so each web server worker opens its own
        db_session.remove()
        engine.dispose()


def _load_sample_data():
    s = db_session()
    if s.query(User).count() > 0:
        return

    users = [User(name="Maria Lopez", email="maria@bytebistro.com", role="owner"),
             User(name="Daniel Reyes", email="daniel@bytebistro.com", role="head_chef"),
             User(name="Sam Carter", email="sam@bytebistro.com", role="staff"),
             User(name="Priya Nair", email="priya@bytebistro.com", role="staff")]
    cats = {n: Category(name=n) for n in ["Appetizer", "Entree", "Dessert", "Side"]}
    ings = {n: Ingredient(name=n) for n in [
        "Butter", "Garlic", "Baguette", "Chicken Breast", "Fettuccine", "Heavy Cream",
        "Parmesan", "Dark Chocolate", "Eggs", "Sugar", "Romaine Lettuce", "Croutons"]}
    s.add_all(users + list(cats.values()) + list(ings.values()))
    s.flush()

    data = [
        ("Garlic Bread", "Toasted baguette with garlic butter", "Appetizer", "current", 6, 10, 10,
         [("Baguette", 1, "loaf"), ("Butter", 4, "tbsp"), ("Garlic", 3, "clove")],
         ["Preheat oven to 400F.", "Mix softened butter with minced garlic.",
          "Slice baguette, spread garlic butter, and bake 10 minutes."]),
        ("Chicken Alfredo", "Fettuccine in a creamy parmesan sauce with chicken", "Entree", "current", 4, 15, 25,
         [("Chicken Breast", 2, "lb"), ("Fettuccine", 1, "lb"), ("Heavy Cream", 2, "cup"),
          ("Parmesan", 1, "cup"), ("Butter", 4, "tbsp"), ("Garlic", 4, "clove")],
         ["Boil fettuccine until al dente.", "Cook chicken in a pan until done, then slice.",
          "Melt butter with garlic, add cream, and simmer.",
          "Stir in parmesan, then toss with pasta and chicken."]),
        ("Chocolate Lava Cake", "Warm chocolate cake with a molten center", "Dessert", "planned", 4, 15, 12,
         [("Dark Chocolate", 6, "oz"), ("Butter", 8, "tbsp"), ("Eggs", 4, "each"), ("Sugar", 0.5, "cup")],
         ["Melt chocolate and butter together.", "Whisk in eggs and sugar.",
          "Pour into ramekins and bake at 425F for 12 minutes."]),
        ("Caesar Salad", "Romaine, parmesan, and croutons", "Side", "archived", 4, 10, 0,
         [("Romaine Lettuce", 2, "head"), ("Parmesan", 0.5, "cup"), ("Croutons", 1, "cup")],
         ["Chop romaine and place in a bowl.", "Top with parmesan and croutons, then toss."]),
    ]
    for name, desc, cat, status, serv, prep, cook, items, steps in data:
        r = Recipe(name=name, description=desc, category=cats[cat], status=status, servings=serv,
                   prep_time_min=prep, cook_time_min=cook, created_by=users[1 if name != "Caesar Salad" else 0].user_id)
        for ing, qty, unit in items:
            r.ingredient_links.append(RecipeIngredient(ingredient=ings[ing], quantity=qty, unit=unit))
        for i, text in enumerate(steps, 1):
            r.steps.append(RecipeStep(step_number=i, instruction=text))
        s.add(r)
    s.commit()
