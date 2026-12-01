from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(title="AI Voice Mock Interview API")
app.include_router(health_router, prefix="/api")
