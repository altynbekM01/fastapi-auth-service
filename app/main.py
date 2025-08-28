from fastapi import FastAPI
from app.routes import auth
from app.db import init_db

app = FastAPI(title="Auth Service")

app.include_router(auth.router)

@app.on_event("startup")
async def on_startup():
    await init_db()

@app.get("/")
async def root():
    return {"status": "ok"}
