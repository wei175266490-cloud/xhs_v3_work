from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from api_server.schemas import ClientCreate, ClientOut, ClientUpdate, ClientsResp
from storage import repo
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/clients", tags=["clients"])



class BatchDeleteReq(BaseModel):
    ids: List[int]

@router.post("/batch_delete")
def batch_delete_clients(req: BatchDeleteReq):
    deleted = repo.delete_clients_by_ids(req.ids)
    return {"deleted": deleted}


def _calc_note_stock(client: dict) -> dict:
    """
    计算“笔记库存”：
    - 优先从 client 自己已有字段取（兼容你现在的字段：img_note_count / video_note_count）
    - 图组文目前你没给字段，我先用 0（后续你接入 notes 表再精确统计）
    返回结构统一为：
      {"image": 10, "image_group": 8, "video": 0}
    """
    image = int(client.get("img_note_count") or 0)
    video = int(client.get("video_note_count") or 0)

    # 你目前没有图组文计数字段，先给 0
    # 后续如果你加了字段（比如 img_group_note_count），在这里接上即可：
    image_group = int(client.get("img_group_note_count") or 0)

    return {"image": image, "image_group": image_group, "video": video}


@router.get("", response_model=ClientsResp)
def list_clients():
    items = repo.list_clients()   # 不再传 include_deleted
    return ClientsResp(items=[ClientOut(**it) for it in items])


@router.get("/{client_id}", response_model=ClientOut)
def get_client(client_id: int):
    it = repo.get_client(client_id)
    if not it or int(it.get("deleted", 0)) == 1:
        raise HTTPException(status_code=404, detail="client not found")

    d = dict(it)
    d["note_stock"] = _calc_note_stock(d)
    return ClientOut(**d)


@router.post("", response_model=ClientOut)
def create_client(payload: ClientCreate):
    cid = repo.upsert_client(payload.model_dump())
    it = repo.get_client(cid)

    d = dict(it)
    d["note_stock"] = _calc_note_stock(d)
    return ClientOut(**d)


@router.put("/{client_id}", response_model=ClientOut)
def update_client(client_id: int, payload: ClientUpdate):
    """
    ✅ 修正点：
    - 更新接口只校验“创建时必填字段”是否存在（且允许你只更新部分字段）
    - 之前那段 for k: if not data.get(k): 会导致前端只改一个字段也失败
    """
    cur = repo.get_client(client_id)
    if not cur:
        raise HTTPException(status_code=404, detail="client not found")

    data = dict(cur)
    patch = payload.model_dump(exclude_unset=True)

    # 只合并 patch 中不为 None 的字段
    data.update({k: v for k, v in patch.items() if v is not None})

    # ✅ 仅校验“基础必填字段”
    must_fields = ["name", "car_model", "phone", "xhs_id", "xhs_name", "status"]
    for k in must_fields:
        if data.get(k) in [None, ""]:
            raise HTTPException(status_code=400, detail=f"missing field: {k}")

    repo.upsert_client(data, client_id=client_id)
    it = repo.get_client(client_id)

    d = dict(it)
    d["note_stock"] = _calc_note_stock(d)
    return ClientOut(**d)


# @router.delete("/{client_id}")
# def delete_client(client_id: int):
#     repo.soft_delete_client(client_id)
#     return {"ok": True}
@router.delete("/{client_id}")
def delete_client(client_id: int):
    repo.hard_delete_client(client_id)
    return {"ok": True}


# @router.post("/{client_id}/restore")
# def restore_client(client_id: int):
#     repo.restore_client(client_id)
#     return {"ok": True}
