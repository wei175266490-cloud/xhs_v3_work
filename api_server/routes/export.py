from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException

from api_server.schemas import ExportReq, ExportResp
from services.exporter import export_note_to_fs
from storage import repo

router = APIRouter(prefix="/export", tags=["export"])


@router.post("/note", response_model=ExportResp)
def export_note(payload: ExportReq):
    client = repo.get_client(payload.client_id)
    if not client:
        raise HTTPException(status_code=404, detail="client not found")

    media_files = [Path(p) for p in payload.media_paths]
    note_dir = export_note_to_fs(
        export_root=Path(payload.export_root),
        client=client,
        note_type=payload.note_type,
        title=payload.title,
        content=payload.content,
        media_files=media_files,
        media_names_for_excel=payload.media_names_for_excel,
        group_name=payload.group_name,
    )

    return ExportResp(note_dir=str(note_dir))
