from __future__ import annotations

from fastapi import APIRouter

from api_server.schemas import ModelCfgResp, ModelCfgUpdate
from storage import repo

router = APIRouter(prefix="/settings", tags=["settings"])

KEY = "model_cfg"


@router.get("/model_cfg", response_model=ModelCfgResp)
def get_model_cfg():
    cfg = repo.get_json_setting(KEY, default={})
    return ModelCfgResp(cfg=cfg)


@router.put("/model_cfg", response_model=ModelCfgResp)
def update_model_cfg(payload: ModelCfgUpdate):
    repo.set_json_setting(KEY, payload.cfg)
    return ModelCfgResp(cfg=payload.cfg)
