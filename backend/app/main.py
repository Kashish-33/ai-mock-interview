from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.interviews import router as interviews_router

app = FastAPI(title="AI Voice Mock Interview API", debug=False)
app.include_router(health_router, prefix="/api")
app.include_router(interviews_router, prefix="/api")
