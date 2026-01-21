from __future__ import annotations

import io
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

from storage import repo

router = APIRouter(prefix="/clients/excel", tags=["clients_excel"])


# -------------------------
# Excel 字段定义（与后端 schema 对齐）
# -------------------------
# 说明：
# - video_assets_count / image_assets_count 在模板里可留空（你说只能手动上传），但字段还是保留以支持导出/统计
# - use_global_target_* 在模板里建议填：0/1 或 TRUE/FALSE 或 是/否
COLUMNS: List[Tuple[str, str, str]] = [
    ("name", "姓名", "必填"),
    ("phone", "电话", "必填"),
    ("car_model", "车型", "必填（可填“自定义”）"),
    ("car_model_custom", "自定义车型名称", "car_model=自定义时填写"),
    ("region_province", "省", "可选"),
    ("region_city", "市", "可选"),
    ("xhs_id", "小红书ID", "必填（建议填整数，后端按字符串存）"),
    ("xhs_name", "小红书名称", "必填"),
    ("wechat", "微信", "可选"),
    ("xianyu", "咸鱼", "可选"),
    ("fans_count", "粉丝数量", "可选，默认0"),
    ("stage_status", "阶段状态", "可选，默认“等待资格/等资格”"),

    ("target_total", "目标笔记（总目标）", "可选，默认0"),
    ("target_reach", "达标笔记", "可选，默认0"),
    ("target_promote", "晋升笔记", "可选，默认0"),

    ("use_global_target_total", "总目标用全局", "可选：1/0 TRUE/FALSE 是/否"),
    ("use_global_target_reach", "达标用全局", "可选：1/0 TRUE/FALSE 是/否"),
    ("use_global_target_promote", "晋升用全局", "可选：1/0 TRUE/FALSE 是/否"),

    ("renew_days_left", "续期剩余天数", "可选，默认0"),

    ("image_assets_count", "图片素材数量", "模板建议留空（只能手动上传）"),
    ("video_assets_count", "视频素材数量", "模板建议留空（只能手动上传）"),
]


def _norm_stage(s: Optional[str]) -> str:
    """兼容：前端/用户可能填 '等资格' 或 '等待资格'"""
    if not s:
        return "等待资格"
    s = str(s).strip()
    if s == "等资格":
        return "等待资格"
    return s


def _to_int(v: Any, default: int = 0) -> int:
    if v is None:
        return default
    try:
        if isinstance(v, bool):
            return 1 if v else 0
        if isinstance(v, (int, float)):
            return int(v)
        s = str(v).strip()
        if s == "":
            return default
        # Excel里可能是 "10.0"
        return int(float(s))
    except Exception:
        return default


def _to_bool01(v: Any) -> int:
    """返回 0/1，兼容：1/0、true/false、是/否、y/n"""
    if v is None:
        return 0
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, (int, float)):
        return 1 if int(v) != 0 else 0
    s = str(v).strip().lower()
    if s in ("1", "true", "yes", "y", "是", "对", "ok"):
        return 1
    return 0


def _sheet_autofit(ws):
    for col in range(1, ws.max_column + 1):
        letter = get_column_letter(col)
        ws.column_dimensions[letter].width = 18
    ws.freeze_panes = "A2"


def _build_template_wb() -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "clients_template"

    # header row
    for i, (key, title, _) in enumerate(COLUMNS, start=1):
        c = ws.cell(row=1, column=i, value=title)
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")

    # 备注行（可选）
    for i, (_, _, note) in enumerate(COLUMNS, start=1):
        c = ws.cell(row=2, column=i, value=note)
        c.font = Font(color="666666")
        c.alignment = Alignment(wrap_text=True)

    _sheet_autofit(ws)
    return wb


def _wb_to_bytes(wb: Workbook) -> bytes:
    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio.read()


@router.get("/template")
def download_template():
    wb = _build_template_wb()
    data = _wb_to_bytes(wb)

    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''%E5%AE%A2%E6%88%B7%E5%AF%BC%E5%85%A5%E6%A8%A1%E6%9D%BF.xlsx"
        },
    )


@router.get("/export")
def export_clients(
    include_deleted: bool = Query(False, description="是否包含回收站"),
    ids: Optional[str] = Query(None, description="逗号分隔的客户ID，如 1,2,3"),
):
    if ids:
        id_list: List[int] = [int(x) for x in ids.split(",") if x.strip().isdigit()]
        items = repo.get_clients_by_ids(id_list)
    else:
        items = repo.list_clients(include_deleted=include_deleted)

    wb = Workbook()
    ws = wb.active
    ws.title = "clients"

    # header
    for i, (key, title, _) in enumerate(COLUMNS, start=1):
        c = ws.cell(row=1, column=i, value=title)
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")

    # rows
    for r_idx, it in enumerate(items, start=2):
        d = dict(it)
        d["stage_status"] = _norm_stage(d.get("stage_status") or d.get("status"))
        for c_idx, (key, _, _) in enumerate(COLUMNS, start=1):
            ws.cell(row=r_idx, column=c_idx, value=d.get(key))

    _sheet_autofit(ws)
    data = _wb_to_bytes(wb)

    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''%E5%AE%A2%E6%88%B7%E4%BF%A1%E6%81%AF%E5%AF%BC%E5%87%BA.xlsx"
        },
    )


@router.post("/import")
async def import_clients(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="only .xlsx supported")

    content = await file.read()
    wb = load_workbook(io.BytesIO(content), data_only=True)
    ws = wb.active

    # 1) 找到表头行：优先第1行；如果第1行不像表头，再尝试第2行
    def read_row_values(r: int) -> List[str]:
        vals = []
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=r, column=c).value
            vals.append(str(v).strip() if v is not None else "")
        return vals

    header_row = 1
    header_vals = read_row_values(1)

    # 你的模板表头是中文 title（如“姓名/电话/车型...”）
    # 我们用 COLUMNS 的 title 来判断这一行是不是表头
    expected_titles = [title for _, title, _ in COLUMNS]
    hit_cnt = sum(1 for t in expected_titles if t in header_vals)

    if hit_cnt < max(3, len(expected_titles) // 3):  # 命中太少，说明第1行不是表头
        header_row = 2
        header_vals = read_row_values(2)

    # 2) 建立 “中文表头title -> 列号” 映射
    title_to_col: Dict[str, int] = {}
    for idx, v in enumerate(header_vals, start=1):
        if v:
            title_to_col[v] = idx

    # 3) 用 COLUMNS 定义的 title 去取对应列
    #    这样即使 Excel 多了“位序”列 / 列顺序变化，也不会读错
    missing_titles = [title for _, title, _ in COLUMNS if title not in title_to_col]
    if missing_titles:
        # 允许用户表里缺少“素材数量”之类可选列，但“核心必填列”必须在
        required_titles = ["姓名", "电话", "车型", "小红书ID", "小红书名称"]
        miss_required = [t for t in required_titles if t not in title_to_col]
        if miss_required:
            raise HTTPException(
                status_code=400,
                detail=f"Excel表头缺少必填列：{','.join(miss_required)}。请用模板导出后填写。",
            )

    # 数据起始行：表头下一行开始；如果下一行是备注（含“必填/可选/默认”），再往下一行
    start_row = header_row + 1
    note_vals = read_row_values(start_row)
    note_text = " ".join([x for x in note_vals if x])
    if ("必填" in note_text) or ("可选" in note_text) or ("默认" in note_text):
        start_row += 1

    created = 0
    skipped = 0
    errors: List[Dict[str, Any]] = []

    for r in range(start_row, ws.max_row + 1):
        # 4) 读取一行（按表头匹配）
        raw: Dict[str, Any] = {}
        empty = True

        for key, title, _ in COLUMNS:
            col = title_to_col.get(title)
            v = ws.cell(row=r, column=col).value if col else None
            if v is not None and str(v).strip() != "":
                empty = False
            raw[key] = v

        if empty:
            continue

        try:
            # 5) 基础字段清洗
            name = str(raw.get("name") or "").strip()
            phone = str(raw.get("phone") or "").strip()
            car_model = str(raw.get("car_model") or "").strip()
            xhs_id = str(raw.get("xhs_id") or "").strip()
            xhs_name = str(raw.get("xhs_name") or "").strip()

            # Excel里手机号/ID常见 1342... -> 1342....0，做一次 .split('.')
            phone = phone.split(".")[0]
            xhs_id = xhs_id.split(".")[0]

            if not name or not phone or not car_model or not xhs_id or not xhs_name:
                skipped += 1
                errors.append({"row": r, "reason": "缺少必填字段", "data": {"name": name, "phone": phone, "car_model": car_model, "xhs_id": xhs_id, "xhs_name": xhs_name}})
                continue

            # 6) 去重（你当前用 phone 去重）
            #    注意：repo.get_client_by_phone 需要你 repo.py 里实现；没有就用 list_clients + 遍历也行
            exists = repo.get_client_by_phone(phone) if hasattr(repo, "get_client_by_phone") else None
            if exists:
                skipped += 1
                continue

            payload: Dict[str, Any] = {
                "name": name,
                "phone": phone,
                "car_model": car_model,
                "car_model_custom": (str(raw.get("car_model_custom") or "").strip() or None),
                "region_province": (str(raw.get("region_province") or "").strip() or None),
                "region_city": (str(raw.get("region_city") or "").strip() or None),
                "xhs_id": xhs_id,
                "xhs_name": xhs_name,
                "wechat": (str(raw.get("wechat") or "").strip() or None),
                "xianyu": (str(raw.get("xianyu") or "").strip() or None),

                "fans_count": _to_int(raw.get("fans_count"), 0),
                "stage_status": _norm_stage(raw.get("stage_status")),

                "target_total": _to_int(raw.get("target_total"), 0),
                "target_reach": _to_int(raw.get("target_reach"), 0),
                "target_promote": _to_int(raw.get("target_promote"), 0),

                "use_global_target_total": _to_bool01(raw.get("use_global_target_total")),
                "use_global_target_reach": _to_bool01(raw.get("use_global_target_reach")),
                "use_global_target_promote": _to_bool01(raw.get("use_global_target_promote")),

                "renew_days_left": _to_int(raw.get("renew_days_left"), 0),

                "image_assets_count": _to_int(raw.get("image_assets_count"), 0),
                "video_assets_count": _to_int(raw.get("video_assets_count"), 0),

                # 兼容旧字段（如果你的 upsert_client 仍写这些）
                "status": "等待资格",
                "task_count": 0,
            }

            # 车型=自定义时必须填 car_model_custom
            if payload["car_model"] == "自定义" and not payload.get("car_model_custom"):
                raise ValueError("车型=自定义 时，自定义车型名称不能为空")

            # 7) 写库：用你真实存在的方法 upsert_client（不要用 create_client）
            repo.upsert_client(payload)
            created += 1

        except Exception as e:
            errors.append({"row": r, "error": str(e)})

    return {"created": created, "skipped": skipped, "errors": errors}

from pydantic import BaseModel, Field

class ExportSelectedReq(BaseModel):
    ids: List[int] = Field(default_factory=list)


def _repo_get_clients_by_ids(ids: List[int]):
    """
    尝试从 repo 读取选中的客户：
    1) 如果 repo 有 get_clients_by_ids(ids) 就用它（推荐你后续实现成 SQL IN 查询）
    2) 否则降级：list_clients(include_deleted=True) 然后内存过滤
    """
    if not ids:
        return []

    # 优先走 repo 的批量查询（如果存在）
    if hasattr(repo, "get_clients_by_ids"):
        return repo.get_clients_by_ids(ids)

    # 兜底：全量取再过滤（数据量很大时不推荐，但能先跑通）
    items = repo.list_clients(include_deleted=True)
    idset = set(int(x) for x in ids)
    out = []
    for it in items:
        d = dict(it)
        if int(d.get("id") or 0) in idset:
            out.append(it)
    return out


@router.post("/export_selected")
def export_selected(req: ExportSelectedReq):
    ids = [int(x) for x in (req.ids or []) if str(x).strip() != ""]
    if not ids:
        raise HTTPException(status_code=400, detail="ids is empty")

    items = _repo_get_clients_by_ids(ids)

    wb = Workbook()
    ws = wb.active
    ws.title = "clients_selected"

    # header
    for i, (key, title, _) in enumerate(COLUMNS, start=1):
        c = ws.cell(row=1, column=i, value=title)
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")

    # rows
    for r_idx, it in enumerate(items, start=2):
        d = dict(it)
        d["stage_status"] = _norm_stage(d.get("stage_status") or d.get("status"))
        for c_idx, (key, _, _) in enumerate(COLUMNS, start=1):
            ws.cell(row=r_idx, column=c_idx, value=d.get(key))

    _sheet_autofit(ws)
    data = _wb_to_bytes(wb)

    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''%E5%AE%A2%E6%88%B7%E4%BF%A1%E6%81%AF_%E9%80%89%E4%B8%AD%E5%AF%BC%E5%87%BA.xlsx"
        },
    )

