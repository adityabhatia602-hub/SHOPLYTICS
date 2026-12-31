"""Central API router: every module registers its routes here."""

from fastapi import APIRouter

from app.api.endpoints import auth, dashboard

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)

# Module routers (sales, products, inventory, forecasting,
# customers, recommendations, reports) are added here as they are built.
