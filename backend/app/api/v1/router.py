"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1.datasets import router as datasets_router
from app.api.v1.forecast import router as forecast_router
from app.api.v1.health import router as health_router
from app.api.v1.history import router as history_router
from app.api.v1.optimizer import router as optimizer_router
from app.api.v1.simulations import router as simulations_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(datasets_router)
api_router.include_router(forecast_router)
api_router.include_router(simulations_router)
api_router.include_router(optimizer_router)
api_router.include_router(history_router)
