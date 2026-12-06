# Byte Bistro Recipe Database

IS 202 Deliverable 5 | Group 1: Liam Peterson, Allen Wang, Nathan Le, Qasem Alkorom

Byte Bistro is a cloud web app that lets a small restaurant store its recipes, ingredients and cooking steps in one place. The owner and head chef can add and edit recipes; staff can search and view them.

## Screens
| Screen | Use case | What it does |
|---|---|---|
| Recipes (search) | UC-03 Search Recipe | Search by recipe or ingredient, filter by category and status |
| Add / Edit Recipe form | UC-01, UC-02 | Enter recipe details, ingredients with amounts, and steps |
| Recipe card | Report | Shows one recipe's details, ingredients and steps; printable |
| Ingredients | UC-04, UC-05 | Add and edit ingredients, see how many recipes use each |
| Summary report | Report | Counts by status and category and a table of all recipes |

## Technologies
- **Python 3.12 + Flask**: web app and forms
- **SQLAlchemy**: connects the app to the database
- **PostgreSQL 15**: stores the six tables (users, categories, recipes, ingredients, recipe_ingredients, recipe_steps)
- **Bootstrap 5**: responsive layout
- **Docker**: packages the app as a container image
- **GitHub Actions**: builds the image and pushes it to Docker Hub on every push to `main`
- **Render**: runs the container image in the cloud

## Run it on your computer
```bash
docker compose up --build
```
Open http://localhost:8000. This starts the app and a PostgreSQL 15 database.

## Run the published image
```bash
docker pull DOCKERHUB_USERNAME/byte-bistro:latest
docker run -p 8000:8000 DOCKERHUB_USERNAME/byte-bistro:latest
```
Without a `DATABASE_URL`, the container uses a built-in SQLite file so it still runs for a quick test.

## Settings
| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (Render provides this) |
| `SECRET_KEY` | Any random text; used to sign the session cookie |
| `PORT` | Port to listen on (Render sets this automatically) |

## Database scripts
`sql/01_create_tables.sql` and `sql/02_insert_data.sql` contain the table definitions and sample data. The app creates the same tables and loads the same sample data automatically the first time it starts.
