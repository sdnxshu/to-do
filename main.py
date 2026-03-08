from fastapi import FastAPI
from app.routers import auth, todos

app = FastAPI(
    title="To-Do List API",
    description="CRUD API with JWT authentication — FastAPI + SQLite + Alembic",
    version="3.0.0",
)

app.include_router(auth.router)
app.include_router(todos.router)


@app.get("/", tags=["Health"])
def root():
    return {"message": "To-Do API v3. Visit /docs to get started."}