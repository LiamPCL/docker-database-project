# Byte Bistro Recipe Database

IS 202 Deliverable 5, Group 1

A simple web app that stores recipes, ingredients and steps in a PostgreSQL database.

## Pages
- Recipes: list of recipes with a search box
- Add Recipe: form for name, description, ingredients and steps
- Recipe: shows one saved recipe
- Edit Recipe: change a saved recipe
- Ingredients: list of ingredients with a box to add one

## Run it
```bash
docker compose up --build
```
Then open http://localhost:8000

## Docker Hub
```bash
docker pull liampcl/byte-bistro:latest
```
