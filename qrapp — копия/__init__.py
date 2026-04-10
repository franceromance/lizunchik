from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from .routers import admin, user, guard  # если есть роутеры

app = FastAPI(
    title="QR Access Control",
    description="Система прохода по QR-кодам",
    version="0.1.0",
    docs_url="/docs",
)
app.mount("/static", StaticFiles(directory="qrapp/static"), name="static")


app.include_router(user.router, prefix="", tags=["user"])
app.include_router(admin.router, prefix="", tags=["admin"])
app.include_router(guard.router, prefix="", tags=["guard"])
