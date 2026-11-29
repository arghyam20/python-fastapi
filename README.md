# Modular FastAPI

FastAPI REST API with MySQL, SQLAlchemy, Alembic migrations, JWT authentication,
and a NestJS-inspired module/controller/service/repository structure.

## Requirements

- Python 3.10+
- MySQL with a database and credentials that allow schema migrations
- Optional: phpMyAdmin for database administration

## Installation

From the project root:

### Windows PowerShell

```powershell
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

If PowerShell blocks script execution:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### Windows Command Prompt

```bat
py -3 -m venv venv
venv\Scripts\activate.bat
python -m pip install -r requirements-dev.txt
```

### Linux or macOS

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Skip virtual environment creation if `venv` already exists. For runtime dependencies
only, use `pip install -r requirements.txt`.

Create `.env` from `.env.example` only if you do not already have one:

```bash
[ -f .env ] || cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env -ErrorAction SilentlyContinue
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

A ready-to-edit `.env` may already exist locally. Replace its placeholder or
generated `JWT_SECRET` with the new random value before starting the API.

Set the generated value as `JWT_SECRET`. Configure the following in `.env`:

| Setting | Purpose/default |
| --- | --- |
| `APP_NAME` | API title |
| `APP_PORT` | Port for `python -m app`; `1000` |
| `DB_HOST` / `DB_PORT` | MySQL host and port; `127.0.0.1:3306` |
| `DB_USER` / `DB_PASSWORD` | Your MySQL credentials |
| `DB_NAME` | Database name; `fastapi_db` |
| `JWT_SECRET` | Random secret of at least 32 characters; placeholder rejected |
| `ACCESS_TOKEN_MINUTES` | Access token lifetime; `15` |
| `REFRESH_TOKEN_DAYS` | Refresh token lifetime; `7` |
| `UPLOAD_DIR` | Public upload directory; `public/uploads` |
| `MAX_UPLOAD_BYTES` | Helper file size limit; `5242880` (5 MiB) |
| `CORS_ORIGINS` | JSON list, e.g. `["http://localhost:3000"]` |

Seed account settings are intentionally excluded from `.env.example`. The seeder
uses the default names and email addresses unless overridden by process
environment variables:

| Setting | Purpose |
| --- | --- |
| `SEED_ADMIN_NAME` / `SEED_ADMIN_EMAIL` | Optional initial administrator name and email |
| `SEED_USER_NAME` / `SEED_USER_EMAIL` | Optional initial standard-user name and email |

`.env` is excluded from Git. Keep real credentials there, not in `.env.example`.

## Database and migrations

Create the database through MySQL or the SQL tab in http://localhost/phpmyadmin/:

```sql
CREATE DATABASE IF NOT EXISTS fastapi_db
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

phpMyAdmin is a database administration interface. The API connects directly to
MySQL using the `DB_*` settings.

```bash
alembic upgrade head
alembic current
```

Schema creation is explicit; starting the application does not create tables.

| Migration | Change |
| --- | --- |
| `0001` | Initial users, categories, refresh tokens, and upload metadata |
| `0002` | Roles, reserved admin role, and user role relationship |
| `0003` | Default user role; assigns it to accounts without a role |
| `0004` | Removes upload metadata table; keeps files and category paths |
| `0005` | Renames category `image_path` to `image`; adds user `profile_image` |
| `0006` | Renames passwords, adds account/category/role status and soft-delete fields |
| `0007` | Standardizes soft-delete fields as `is_deleted` |
| `0008` | Removes the unused refresh-token `is_deleted` column |
| `0009` | Places `status`, `is_deleted`, `created_at`, and `updated_at` last in each schema |
| `0010` | Converts `users.status`, `roles.status`, and `categories.status` to `ENUM('active', 'inactive')` |
| `0011` | Adds category `parent_id` and creates the `blogs` table |
| `0012` | Enables automatic `updated_at` refreshes for every MySQL row update |
| `0013` | Adds `refresh_tokens.is_deleted` and an automatically populated `created_at` |
| `0014` | Adds database-generated `created_at` defaults to users, roles, categories, and blogs; removes it from refresh tokens |

Current tables: `users`, `roles`, `categories`, `blogs`, `refresh_tokens`, and Alembic's
`alembic_version`.

To create a migration after changing entities:

```bash
alembic revision --autogenerate -m "describe schema change"
# Review the generated migration before applying it.
alembic upgrade head
```

Downgrading `0004` recreates an empty upload metadata table; deleted rows cannot be
recovered. Downgrading `0003` preserves role assignments. Downgrading `0008`
reintroduces the unused refresh-token soft-delete column.

## Admin and User Accounts (Seeder)

### Seed Accounts

By default, the seeder creates `admin@example.com` and `user@example.com`.
The administrator uses the default password `Admin@12345678` and can override
it with `SEED_ADMIN_PASSWORD`. It securely prompts for the demo user's password
and confirmation; input is not echoed and the credential does not need to be
stored in `.env`. Passwords must be 12–128 characters. Run the seeder:

```bash
python -m app.database.seed
```

The seeder creates missing `admin` and `user` roles and one account for each.
Existing built-in roles are restored to active, non-deleted status. Passwords are
hashed with Argon2. Repeated runs preserve existing passwords and profiles. An
existing seed email with a different role or an inactive account stops the
transaction instead of changing that account.

To promote an existing active registered account explicitly:

```bash
python -m app.modules.role.promote_admin your-email@example.com
```

## Run locally

Use `python -m app` to start with `APP_PORT` from `.env` (default `1000`).
For development with reload:

```bash
uvicorn app.main:app --reload --port 1000
```

- Swagger UI: http://127.0.0.1:1000/docs
- ReDoc: http://127.0.0.1:1000/redoc
- OpenAPI: http://127.0.0.1:1000/openapi.json

## Project structure

```text
app/
  main.py                 # FastAPI app, CORS, error handlers, static files
  app_module.py           # Feature router registration
  core/                   # Configuration, security, auth dependencies, response envelope
  database/               # SQLAlchemy sessions, entities registry, seeder
  helpers/file_upload.py  # File validation and storage helper
  modules/
    auth/                 # Login, registration, token refresh, own profile
    user/                 # Admin-only user CRUD
    role/                 # Admin-only role listing
    category/             # Owner-scoped category CRUD
    blog/                 # Owner-scoped blog CRUD
migrations/               # Alembic configuration and versioned migrations
tests/                    # API and seeder tests
uploads/                  # Public files; contents excluded from Git
```

Feature files use `<feature>_module.py`, `_controller.py`, `_service.py`,
`_repository.py`, `_entity.py`, and `_dto.py` where applicable. Controllers handle
HTTP input, services apply business rules, repositories query the database, and
DTOs validate requests/responses. FastAPI dependencies supply sessions and the
current authenticated user.

## Standard API Response Format

All API endpoints return a unified response envelope with `success`, `code`, `message`, and `data`:

### Success Response

```json
{
  "success": true,
  "code": 200,
  "message": "Operation successful",
  "data": { ... }
}
```

### Error Response

```json
{
  "success": false,
  "code": 401,
  "message": "Invalid or expired credentials",
  "data": null
}
```

## Payload Content-Types & Request Payloads

All request payloads require **JSON data** (`Content-Type: application/json`) with strict schema validation (`extra="forbid"`, rejecting extra/unknown fields):

- **Login (`POST /api/auth/login`)**:
  - `email`: string (valid email format, required)
  - `password`: string (1–128 characters, required)
  - *(Note: Extra fields like `username` have been removed)*
- **Register (`POST /api/auth/register`)**:
  - `name`: string (1–100 characters, required)
  - `email`: string (valid email format, required)
  - `password`: string (8–128 characters, required)
- **Refresh & Logout (`POST /api/auth/refresh`, `POST /api/auth/logout`)**:
  - `refresh_token`: string (required)
- **Profile Update (`PATCH /api/auth/me`)**:
  - `name`: string (1–100 characters, optional)
  - `profile_image`: string | null (optional uploaded image path)
- **Create User (`POST /api/users`)**:
  - `name`: string (required), `email`: string (required), `password`: string (required)
  - `role_id`: integer (optional), `is_active`: boolean (optional, default: true), `profile_image`: string | null (optional)
- **Update User (`PATCH /api/users/{id}`)**:
  - `name`: string (optional), `email`: string (optional), `password`: string (optional)
  - `role_id`: integer (optional), `is_active`: boolean (optional), `profile_image`: string | null (optional)
- **Create Category (`POST /api/categories`)**:
  - `name`: string (1–100 characters, required)
  - `description`: string | null (optional)
  - `image`: string | null (optional uploaded image path)
  - `parent_id`: integer | null (optional; one parent level only)
- **Update Category (`PATCH /api/categories/{id}`)**:
  - `name`: string (optional), `description`: string | null (optional), `image`: string | null (optional)
  - `parent_id`: integer | null (optional)

Public static uploaded files are served directly from `/uploads/{folder}/{filename}`.

## API routes

Send `Authorization: Bearer ACCESS_TOKEN` to protected routes.

| Method | Route | Payload Type | Request Body | Access / Purpose |
| --- | --- | --- | --- | --- |
| POST | `/api/auth/register` | JSON | `{"name", "email", "password"}` | Public; creates new user account |
| POST | `/api/auth/login` | JSON | `{"email", "password"}` | Public; issues access & refresh tokens |
| POST | `/api/auth/refresh` | JSON | `{"refresh_token"}` | Public; rotates token pair |
| POST | `/api/auth/logout` | JSON | `{"refresh_token"}` | Public; revokes supplied refresh token |
| GET | `/api/auth/me` | None | None | Authenticated; retrieves current user profile |
| PATCH | `/api/auth/me` | JSON | `{"name"?, "profile_image"?}` | Authenticated; updates name or profile image |
| GET | `/api/users` | None | None | Admin; lists users (`offset`, `limit`, `role_id`) |
| POST | `/api/users` | JSON | `{"name", "email", "password", "role_id"?, "is_active"?, "profile_image"?}` | Admin; creates a user |
| GET | `/api/users/{id}` | None | None | Admin; reads specific user by ID |
| PATCH | `/api/users/{id}` | JSON | `{"name"?, "email"?, "password"?, "role_id"?, "is_active"?, "profile_image"?}` | Admin; updates user fields |
| DELETE | `/api/users/{id}` | None | None | Admin; deletes user (admins cannot be deleted) |
| GET | `/api/roles` | None | None | Admin; lists system roles (`offset`, `limit`) |
| GET | `/api/categories` | None | None | Authenticated; lists own categories (`offset`, `limit`) |
| POST | `/api/categories` | JSON | `{"name", "description"?, "image"?}` | Authenticated; creates own category |
| GET | `/api/categories/{id}` | None | None | Authenticated; reads own category by ID |
| PATCH | `/api/categories/{id}` | JSON | `{"name"?, "description"?, "image"?}` | Authenticated; updates own category |
| DELETE | `/api/categories/{id}` | None | None | Authenticated; deletes own category |
| GET | `/api/blogs` | None | Query: `offset`, `limit`, `category_id` | Public; lists active blogs |
| GET | `/api/blogs/{id}` | None | None | Public; retrieves an active blog |
| POST | `/api/blogs` | JSON | `{"title", "slug", "content", "excerpt"?, "category_id"?, "status"?, "featured_image"?, "banner_image"?, "published_at"?}` | Authenticated; creates an owned blog |
| PATCH | `/api/blogs/{id}` | JSON | Blog fields supported by the create payload | Authenticated owner; updates a blog |
| DELETE | `/api/blogs/{id}` | None | None | Authenticated owner; soft-deletes a blog |
| GET | `/uploads/{folder}/{filename}` | None | None | Public; static file retrieval |

List routes accept `offset=0&limit=20`, with a maximum limit of 100.

### Examples

#### 1. Login with JSON Payload

Use the account password entered while running the seeder.

```bash
curl -X POST http://127.0.0.1:1000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{
    "email": "admin@example.com",
    "password": "YOUR_SEED_ADMIN_PASSWORD"
  }'
```

#### 2. Get Profile

```bash
curl http://127.0.0.1:1000/api/auth/me \
  -H 'Authorization: Bearer ACCESS_TOKEN'
```

#### 3. Create Category with Image Path (JSON Payload)

```bash
curl -X POST http://127.0.0.1:1000/api/categories \
  -H 'Authorization: Bearer ACCESS_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Electronics",
    "description": "Gadgets and devices",
    "image": "/uploads/categories/d3b07384d113edec49eaa6238ad5ff00.png"
  }'
```

## Checks

```bash
pytest -q
ruff check app tests migrations
```

Tests use isolated SQLite databases and temporary upload directories. They do not
modify MySQL.

## Troubleshooting

- MySQL `Access denied`: correct `DB_USER` and `DB_PASSWORD` in `.env`.
- Unknown database: create the configured `DB_NAME` before running Alembic.
- Missing tables/default role: run `alembic upgrade head`.
- JWT configuration error: replace the example secret with a random value of at
  least 32 characters.
- Seeder email error: set valid, distinct `SEED_ADMIN_EMAIL` and
  `SEED_USER_EMAIL` process environment variables. Seed passwords are entered
  securely at the prompt and must be 12–128 characters.
