from fastapi import APIRouter

from src.api.v1.organization import router as org_router

main_router = APIRouter()
main_router.include_router(org_router)