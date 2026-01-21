from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------- health ----------

class HealthResp(BaseModel):
    status: str = "ok"


# ---------- clients ----------

class ClientBase(BaseModel):
    # --- 基础信息 ---
    name: str = Field(..., description="客户名称")
    phone: str = Field(..., description="电话")
    car_model: str = Field(..., description="车型（可为'自定义'）")
    car_model_custom: Optional[str] = Field(None, description="自定义车型名称")

    # 地区：可只选省
    region_province: Optional[str] = Field(None, description="省")
    region_city: Optional[str] = Field(None, description="市（可选）")

    xhs_id: str = Field(..., description="小红书ID（建议字符串存储）")
    xhs_name: str = Field(..., description="小红书昵称")
    wechat: Optional[str] = Field(None, description="微信")
    xianyu: Optional[str] = Field(None, description="咸鱼")

    # 粉丝数量
    fans_count: int = Field(0, description="粉丝数量")

    # --- 阶段状态（你要的） ---
    stage_status: str = Field("等待资格", description="阶段状态：等待资格/等素材/等制稿/等发布/发布中/已完成")

    # --- 目标体系（可用全局） ---
    target_total: int = Field(0, description="目标笔记（总目标）")
    target_reach: int = Field(0, description="达标笔记")
    target_promote: int = Field(0, description="晋升笔记")

    use_global_target_total: bool = Field(False, description="总目标使用全局")
    use_global_target_reach: bool = Field(False, description="达标使用全局")
    use_global_target_promote: bool = Field(False, description="晋升使用全局")

    # --- 笔记状态（后续可由系统统计/手动维护）---
    submit_total: int = Field(0, description="总提交")
    submit_week: int = Field(0, description="周提交")
    submit_today: int = Field(0, description="日提交")

    # --- 续期 ---
    renew_days_left: int = Field(0, description="续期剩余天数")

    # --- 素材状态（库存） ---
    image_assets_count: int = Field(0, description="图片素材数量")
    video_assets_count: int = Field(0, description="视频素材数量")

    # 兼容你现有旧字段（保留，后续逐步废弃）
    status: str = Field("等待资格", description="旧字段：状态（建议逐步改用 stage_status）")
    task_count: int = Field(0, description="旧字段：任务目标")
    curr_task_count: int = Field(0, description="旧字段：当前完成任务")
    should_today_task_count: int = Field(0, description="旧字段：今日目标任务")
    sucess_today_task_count: int = Field(0, description="旧字段：今日完成任务")
    img_note_count: int = Field(0, description="旧字段：图文库存")
    video_note_count: int = Field(0, description="旧字段：视频库存")
    img_assets_count: int = Field(0, description="旧字段：图片素材库存")
    video_assets_count_old: int = Field(0, description="旧字段：视频素材库存（历史字段占位）")


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    # 全部 Optional，避免“只改一项也要求全字段”
    name: Optional[str] = None
    phone: Optional[str] = None
    car_model: Optional[str] = None
    car_model_custom: Optional[str] = None
    region_province: Optional[str] = None
    region_city: Optional[str] = None

    xhs_id: Optional[str] = None
    xhs_name: Optional[str] = None
    wechat: Optional[str] = None
    xianyu: Optional[str] = None

    fans_count: Optional[int] = None
    stage_status: Optional[str] = None

    target_total: Optional[int] = None
    target_reach: Optional[int] = None
    target_promote: Optional[int] = None
    use_global_target_total: Optional[bool] = None
    use_global_target_reach: Optional[bool] = None
    use_global_target_promote: Optional[bool] = None

    submit_total: Optional[int] = None
    submit_week: Optional[int] = None
    submit_today: Optional[int] = None

    renew_days_left: Optional[int] = None

    image_assets_count: Optional[int] = None
    video_assets_count: Optional[int] = None

    # 兼容旧字段
    status: Optional[str] = None
    task_count: Optional[int] = None
    curr_task_count: Optional[int] = None
    should_today_task_count: Optional[int] = None
    sucess_today_task_count: Optional[int] = None
    img_note_count: Optional[int] = None
    video_note_count: Optional[int] = None
    img_assets_count: Optional[int] = None
    video_assets_count_old: Optional[int] = None


class ClientOut(ClientBase):
    id: int
    created_at: str
    updated_at: str
    deleted: int = 0

    note_stock: Dict[str, int] = Field(
        default_factory=lambda: {"image": 0, "image_group": 0, "video": 0}
    )


class ClientsResp(BaseModel):
    items: List[ClientOut]


# ---------- notes ----------

class NoteOut(BaseModel):
    id: int
    client_id: Optional[int] = None
    note_type: str
    title: str
    content: str
    summary: str
    media_names: str
    created_at: str


class NotesResp(BaseModel):
    items: List[NoteOut]


# ---------- model cfg ----------

class ModelCfg(BaseModel):
    provider: str = Field("openai", description="模型供应商：openai/doubao/other")
    model: str = Field("gpt-4o-2024-08-06", description="文本模型")
    transcribe_model: str = Field("gpt-4o-mini-transcribe", description="语音转写模型")
    base_url: Optional[str] = Field(None, description="自定义 API Base URL")
    api_key: Optional[str] = Field(None, description="API Key（可选，建议用环境变量）")
    extra: Dict[str, Any] = Field(default_factory=dict, description="各 provider 自定义参数")


class ModelCfgResp(BaseModel):
    cfg: Dict[str, Any]


class ModelCfgUpdate(BaseModel):
    cfg: Dict[str, Any]


# ---------- generate ----------

class GenerateItem(BaseModel):
    media_name: str
    scene_desc: str = ""
    media_label: Optional[str] = None
    media_names: Optional[str] = None


class GenerateReq(BaseModel):
    cfg: Dict[str, Any]
    items: List[GenerateItem]
    note_type: str = Field(..., description="图文/视频文/图组文")
    global_scene_hint: str = ""
    client_id: Optional[int] = None


class GeneratedNoteOut(BaseModel):
    note_type: str
    title: str
    content: str
    summary: str
    media_label: str
    media_names: str


class GenerateResp(BaseModel):
    notes: List[GeneratedNoteOut]


# ---------- export ----------

class ExportReq(BaseModel):
    export_root: str
    client_id: int
    note_type: str
    title: str
    content: str
    media_paths: List[str] = Field(default_factory=list, description="素材文件绝对/相对路径")
    media_names_for_excel: str = ""
    group_name: Optional[str] = None


class ExportResp(BaseModel):
    note_dir: str
