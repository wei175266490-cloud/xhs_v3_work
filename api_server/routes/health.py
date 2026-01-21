from fastapi import APIRouter

from api_server.schemas import HealthResp

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResp)
def health():
    return HealthResp(status="ok")
