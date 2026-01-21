from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from storage import repo

router = APIRouter(prefix="/clients", tags=["client_note_materials"])


class NoteMaterialCreate(BaseModel):
    note_type: str  # 图文/图组文/视频文
    title: Optional[str] = None
    content: str
    summary: Optional[str] = None
    media_refs: Optional[Dict[str, Any]] = None
    source: str = "generator"  # generator/manual


class NoteMaterialOut(BaseModel):
    id: int
    client_id: int
    note_type: str
    title: Optional[str] = None
    content: str
    summary: Optional[str] = None
    media_refs: Dict[str, Any] = {}
    source: str
    created_at: str


@router.post("/{client_id}/note_materials", response_model=NoteMaterialOut)
def create_note_material(client_id: int, payload: NoteMaterialCreate):
    c = repo.get_client(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="client not found")

    mid = repo.add_note_material(
        client_id=client_id,
        note_type=payload.note_type,
        title=payload.title,
        content=payload.content,
        summary=payload.summary,
        media_refs=payload.media_refs or {},
        source=payload.source or "generator",
    )

    # 直接从列表里取最新一条返回（简单）
    items = repo.list_note_materials(client_id)
    it = next((x for x in items if int(x["id"]) == int(mid)), None)
    if not it:
        raise HTTPException(status_code=500, detail="create failed")
    return NoteMaterialOut(**it)


@router.get("/{client_id}/note_materials", response_model=List[NoteMaterialOut])
def list_note_materials(
    client_id: int,
    note_type: Optional[str] = Query(default=None, description="图文|图组文|视频文"),
):
    c = repo.get_client(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="client not found")

    items = repo.list_note_materials(client_id, note_type=note_type)
    return [NoteMaterialOut(**it) for it in items]


@router.delete("/note_materials/{material_id}")
def delete_note_material(material_id: int):
    ok = repo.delete_note_material(material_id)
    if not ok:
        raise HTTPException(status_code=404, detail="note material not found")
    return {"ok": True}
