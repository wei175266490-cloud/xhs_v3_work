from __future__ import annotations

from fastapi import APIRouter, Query
from typing import Optional
from api_server.schemas import NoteOut, NotesResp
from storage import repo
from fastapi import Query

router = APIRouter(prefix="/notes", tags=["notes"])


@router.get("", response_model=NotesResp)
def list_notes(client_id: Optional[int] = Query(None, description="按客户过滤")):
    items = repo.list_notes(client_id=client_id)
    return NotesResp(items=[NoteOut(**it) for it in items])
