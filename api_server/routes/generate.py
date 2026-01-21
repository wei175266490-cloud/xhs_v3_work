from __future__ import annotations

from fastapi import APIRouter

from api_server.schemas import GenerateReq, GenerateResp, GeneratedNoteOut
from services.generate import generate_notes_for_items
from storage import repo

router = APIRouter(prefix="/generate", tags=["generate"])


@router.post("/notes", response_model=GenerateResp)
def generate_notes(payload: GenerateReq):
    notes = generate_notes_for_items(
        cfg=payload.cfg,
        items=[it.model_dump() for it in payload.items],
        note_type=payload.note_type,
        global_scene_hint=payload.global_scene_hint,
    )

    out = []
    for n in notes:
        out.append(
            GeneratedNoteOut(
                note_type=n.note_type,
                title=n.title,
                content=n.content,
                summary=n.summary,
                media_label=n.media_label,
                media_names=n.media_names,
            )
        )

        # 可选：落库
        if payload.client_id:
            repo.add_note(
                {
                    "client_id": payload.client_id,
                    "note_type": n.note_type,
                    "title": n.title,
                    "content": n.content,
                    "summary": n.summary,
                    "media_names": n.media_names,
                }
            )

    return GenerateResp(notes=out)
