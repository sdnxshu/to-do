# 📝 Todo API

A production-structured REST API built with **FastAPI**, **SQLite**, and **SQLAlchemy**. Features JWT authentication, a service layer, Alembic migrations, a full test suite, and Docker support.

---

## ✨ Features

- 🔐 **JWT Authentication** — register, login, and protect routes with Bearer tokens
- ✅ **Full CRUD** — create, read, update, and delete todos
- 🏗️ **Service Layer** — business logic fully separated from HTTP routing
- 🗄️ **Alembic Migrations** — versioned, reproducible schema changes
- 🧪 **Test Suite** — integration tests (via `TestClient`) + unit tests (service layer only)
- 🐳 **Docker Ready** — single command to build and run
- 📖 **Auto Docs** — Swagger UI and ReDoc generated automatically by FastAPI

---

## 🏛️ Architecture

```
todo_api/
├── main.py                        # App entry point — mounts routers
├── app/
│   ├── database.py                # Engine, session factory, get_db dependency
│   ├── models.py                  # SQLAlchemy ORM models (UserModel, TodoModel)
│   ├── schemas.py                 # Pydantic request/response schemas
│   ├── auth.py                    # JWT helpers + get_current_user dependency
│   ├── routers/
│   │   ├── auth.py                # POST /auth/register, /login  GET /auth/me
│   │   └── todos.py               # CRUD /todos
│   └── services/
│       ├── user_service.py        # register, authenticate, get_by_*
│       └── todo_service.py        # create, get_all, get_one, update, delete
├── alembic/
│   ├── env.py                     # Alembic config — imports models for autogenerate
│   ├── script.py.mako             # Migration file template
│   └── versions/
│       └── 0001_initial_migration.py
├── tests/
│   ├── conftest.py                # Shared fixtures + register_and_login helper
│   ├── test_auth.py               # Integration tests — auth routes
│   ├── test_todos.py              # Integration tests — todo routes
│   └── services/
│       ├── test_user_service.py   # Unit tests — UserService
│       └── test_todo_service.py   # Unit tests — TodoService
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

### Layer responsibilities

| Layer | Responsibility |
|---|---|
| **Router** | Parse HTTP request, call service, map `ValueError` → `HTTPException` |
| **Service** | Business logic, DB queries, raises `ValueError` on domain errors |
| **Model** | SQLAlchemy table definitions |
| **Schema** | Pydantic validation for request bodies and response shapes |

---

## 🚀 Getting Started

### Option 1 — Docker (recommended)

```bash
git clone https://github.com/your-username/todo-api.git
cd todo-api
docker compose up --build
```

The API will be live at **http://localhost:8000**.

### Option 2 — Local

**Prerequisites:** Python 3.11+

```bash
git clone https://github.com/your-username/todo-api.git
cd todo-api

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start the server
uvicorn main:app --reload
```

---

## 📖 API Reference

Interactive docs are available at **http://localhost:8000/docs** (Swagger UI) or **/redoc** (ReDoc).

### Auth

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/auth/register` | ❌ | Create a new account |
| `POST` | `/auth/login` | ❌ | Login and receive a JWT token |
| `GET` | `/auth/me` | ✅ | Get the current user's profile |

### Todos

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/todos` | ✅ | Create a todo |
| `GET` | `/todos` | ✅ | List your todos (filter: `?completed=true/false`) |
| `GET` | `/todos/{id}` | ✅ | Get a single todo |
| `PATCH` | `/todos/{id}` | ✅ | Partially update a todo |
| `DELETE` | `/todos/{id}` | ✅ | Delete a todo |

### Example flow

```bash
# 1. Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "username": "alice", "password": "secret123"}'

# 2. Login — copy the access_token from the response
curl -X POST http://localhost:8000/auth/login \
  -F "username=alice" -F "password=secret123"

# 3. Create a todo (replace <token> with your access_token)
curl -X POST http://localhost:8000/todos \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries", "description": "Milk, eggs, bread"}'

# 4. List todos
curl http://localhost:8000/todos \
  -H "Authorization: Bearer <token>"

# 5. Mark as complete
curl -X PATCH http://localhost:8000/todos/1 \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"completed": true}'
```

---

## 🗄️ Database Migrations (Alembic)

```bash
# Apply all pending migrations
alembic upgrade head

# Roll back the last migration
alembic downgrade -1

# Auto-generate a new migration after editing a model
alembic revision --autogenerate -m "add priority column to todos"

# View migration history
alembic history --verbose
```

Migrations run automatically on startup when using Docker.

---

## 🧪 Tests

```bash
# Run the full test suite
pytest

# Run with verbose output
pytest -v

# Run only integration tests (HTTP layer)
pytest tests/test_auth.py tests/test_todos.py -v

# Run only unit tests (service layer — no HTTP)
pytest tests/services/ -v

# Run with coverage report
pip install pytest-cov
pytest --cov=app --cov-report=term-missing
```

### Test structure

| File | Type | What it tests |
|------|------|---------------|
| `tests/test_auth.py` | Integration | Register, login, `/me`, error cases |
| `tests/test_todos.py` | Integration | Full todo CRUD, filters, ownership isolation |
| `tests/services/test_user_service.py` | Unit | `UserService` methods directly against DB |
| `tests/services/test_todo_service.py` | Unit | `TodoService` methods directly against DB |

All tests use an **in-memory SQLite database** — no test data ever touches `todos.db`.

---

## ⚙️ Configuration

The app reads configuration from environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./todos.db` | SQLAlchemy database URL |
| `SECRET_KEY` | *(insecure default)* | Secret used to sign JWT tokens |

> ⚠️ Always set a strong `SECRET_KEY` in production. You can generate one with:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

To use environment variables locally, create a `.env` file and load it with a tool like [`python-dotenv`](https://pypi.org/project/python-dotenv/).

---

## 🐳 Docker

```bash
# Build and start
docker compose up --build

# Run in the background
docker compose up -d

# View logs
docker compose logs -f

# Stop
docker compose down
```

The SQLite database is persisted to a `./data/` directory on your host machine via a Docker volume, so data survives container restarts.

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| [FastAPI](https://fastapi.tiangolo.com/) | Web framework |
| [SQLAlchemy](https://www.sqlalchemy.org/) | ORM |
| [Alembic](https://alembic.sqlalchemy.org/) | Database migrations |
| [Pydantic](https://docs.pydantic.dev/) | Data validation |
| [python-jose](https://python-jose.readthedocs.io/) | JWT encoding/decoding |
| [passlib](https://passlib.readthedocs.io/) | Password hashing (bcrypt) |
| [pytest](https://pytest.org/) + [httpx](https://www.python-httpx.org/) | Testing |
| [Docker](https://www.docker.com/) | Containerisation |

---

## 📄 License

MIT