# BookNest

BookNest is a React + TypeScript catalog and FastAPI backend. Lab 6 adds SPA routing and validated
forms, Lab 7 defines the REST contract, and Lab 8 adds a normalized PostgreSQL schema, SQLAlchemy
repositories/services, and reversible Alembic migrations.

## React client

```powershell
npm install
npm run dev
```

Production build: `npm run build`. ESLint: `npm run lint`.

## Backend setup

Requirements: Python 3.11+ and Docker Compose (or an existing PostgreSQL 15+ server).

```powershell
docker compose up -d db
Copy-Item .env.example .env  # one time; replace SECRET_KEY with a unique random value
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "postgresql+psycopg://booknest:booknest@localhost:5432/booknest"
$env:SQL_ECHO = "true"  # optional SQL statement logging
alembic upgrade head
Get-Content db\seed.sql | docker compose exec -T db psql -U booknest -d booknest
uvicorn app.main:app --reload
```

Swagger UI: <http://127.0.0.1:8000/docs>, health: <http://127.0.0.1:8000/health>.
The backend reads `DATABASE_URL` from the environment. Do not commit a real password or `.env`.

## Lab 8 implementation

- `db/schema.sql`, `db/seed.sql`, `db/queries.sql` and `db/invalid_inserts.sql` implement the SQL
  part. See [db/README.md](db/README.md) for the ER diagram, table contracts, ON DELETE choices,
  twelve reports, constraint scenarios, and `EXPLAIN ANALYZE` steps.
- `app/models.py` maps authors, books, genres, the composite `book_genres` link, users, 1:1
  profiles, and loans. Inventory is stored as total/available copy counts; the Lab 7 boolean
  `available` remains in the public API representation.
- `migrations/versions/` contains two revisions. Schema changes are applied by Alembic; application
  startup never calls `Base.metadata.create_all()`.
- Requests use one `get_db` session with `expire_on_commit=False`. Routers call `services/`; services
  contain domain checks and transactions; SQL statements live in `repositories/`.
- Search, filtering, ordering and pagination run in SQL. List relationships use `selectinload`;
  `tests/test_api.py` checks that a book list uses a bounded number of SELECT statements.
- `POST /api/v1/loans` reserves a copy through a conditional inventory update and inserts the loan
  in the same transaction. A missing book/reader returns 404; a fully checked-out book returns 409.
- `tests/` uses isolated SQLite databases for API contracts and migration upgrade/downgrade checks.
  The SQL deliverables themselves target PostgreSQL.

## Checks

```powershell
ruff check app migrations tests scripts
pytest -q
python scripts/export_openapi.py
```

Use a PostgreSQL database for the Lab 8 seed and SQL reports. The small SQLite test database is only
for fast contract and migration checks; it is not a replacement for PostgreSQL acceptance checks.

## Earlier labs

- Lab 6 React branches: `lab-6a/hooks`, `lab-6b/router-forms`.
- Lab 7 in-memory API branch: `lab-7/api`.
- Lab 8 branches: `lab-8a/schema`, `lab-8b/orm`.

## Lab 9: authentication and authorization

The API adds member registration, OAuth2 password login, access/refresh JWT pairs,
`/auth/me`, role checks, private loan ownership and explicit CORS origins. Passwords use bcrypt;
the JWT payload contains only `sub`, `role`, `exp`, `iat` and `type`. `SECRET_KEY` is required from
the environment and has no application default.

```powershell
Copy-Item .env.example .env
# Replace SECRET_KEY in .env with a unique random value of at least 32 bytes.
docker compose up -d db
python -m pip install -r requirements.txt
$env:DATABASE_URL = "postgresql+psycopg://booknest:booknest@localhost:5432/booknest"
alembic upgrade head
uvicorn app.main:app --reload
npm run dev
```

Register a member at `/register`; then log in at `/login`. Every self-registration gets the
`member` role. To promote a registered account for a local librarian demonstration, run this
statement in the BookNest database:

```sql
UPDATE users SET role = 'librarian' WHERE email = 'your-email@example.test';
```

Restart the session by logging out and in again so the client loads the new server-side role.
The migration deliberately leaves pre-Lab-9 accounts inactive because they have no known
credentials; create a new account or reset its password through a trusted administrative process.
See [docs/security-review.md](docs/security-review.md) for the code-linked security review and
authorization matrix. `npm run build` builds the client; the backend contract and migration checks
are in `pytest -q`.
