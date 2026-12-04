from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.interviews import router as interviews_router
from app.core.config import get_settings

app = FastAPI(title="AI Voice Mock Interview API", debug=False)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(health_router, prefix="/api")
app.include_router(interviews_router, prefix="/api")
