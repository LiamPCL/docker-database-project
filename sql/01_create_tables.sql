-- Byte Bistro Recipe Database: table definitions (PostgreSQL 15)
-- The web app creates these same tables automatically on first start.

CREATE TABLE users (
    user_id     SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(100) NOT NULL UNIQUE,
    role        VARCHAR(20)  NOT NULL DEFAULT 'staff'
                CHECK (role IN ('owner', 'head_chef', 'staff')),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    name        VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE recipes (
    recipe_id     SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    description   TEXT,
    category_id   INT REFERENCES categories(category_id),
    status        VARCHAR(20) NOT NULL DEFAULT 'planned'
                  CHECK (status IN ('current', 'planned', 'archived')),
    servings      INT,
    prep_time_min INT,
    cook_time_min INT,
    created_by    INT REFERENCES users(user_id),
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE ingredients (
    ingredient_id SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE recipe_ingredients (
    recipe_id     INT REFERENCES recipes(recipe_id) ON DELETE CASCADE,
    ingredient_id INT REFERENCES ingredients(ingredient_id),
    quantity      NUMERIC(8,2) NOT NULL,
    unit          VARCHAR(20)  NOT NULL,
    PRIMARY KEY (recipe_id, ingredient_id)
);

CREATE TABLE recipe_steps (
    step_id     SERIAL PRIMARY KEY,
    recipe_id   INT NOT NULL REFERENCES recipes(recipe_id) ON DELETE CASCADE,
    step_number INT NOT NULL,
    instruction TEXT NOT NULL,
    UNIQUE (recipe_id, step_number)
);
