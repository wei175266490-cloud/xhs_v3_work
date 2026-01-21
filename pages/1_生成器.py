import random
from pathlib import Path
from typing import List, Dict

import streamlit as st

from storage.repo import list_clients, add_note
from utils.config_store import get_model_config, get_export_root
from services.grouping import auto_group, insert_into_all_groups
from services.generate import generate_notes_for_items, GeneratedNote
from services.excel_export import export_notes_to_excel
from services.post_zip import export_publish_zip
from services.exporter import export_note_to_fs

UPLOAD_DIR = Path(".xhs_uploads").resolve()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

st.header("生成器")

cfg = get_model_config()

st.caption(f"当前 Provider: {cfg.get('provider')} | 模型: {cfg.get('doubao_model') if cfg.get('provider')=='doubao' else cfg.get('openai_model')}")

# ---- select client for exporting ----
clients = list_clients()
client_options = {f"{c['name']} ({c['car_model']}) #{c['id']}": c for c in clients}
client_label = st.selectbox("导出客户（可选：仅保存到客户素材库时建议选择）", ["(不选择)"] + list(client_options.keys()))
selected_client = client_options.get(client_label) if client_label != "(不选择)" else None

st.divider()

# ---- batch upload videos ----
st.subheader("1) 批量上传视频")
vfiles = st.file_uploader("选择视频文件（可多选）", type=["mp4", "mov", "m4v"], accept_multiple_files=True, key="videos")
vpaths: List[Path] = []
if vfiles:
    vdir = UPLOAD_DIR / "videos"
    vdir.mkdir(parents=True, exist_ok=True)
    for f in vfiles:
        p = vdir / f.name
        p.write_bytes(f.getbuffer())
        vpaths.append(p)
    st.success(f"已保存 {len(vpaths)} 个视频")

st.subheader("2) 批量上传图片")
ifiles = st.file_uploader("选择图片（可多选）", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key="images")
ipaths: List[Path] = []
if ifiles:
    idir = UPLOAD_DIR / "images"
    idir.mkdir(parents=True, exist_ok=True)
    for f in ifiles:
        p = idir / f.name
        p.write_bytes(f.getbuffer())
        ipaths.append(p)
    st.success(f"已保存 {len(ipaths)} 张图片")

st.divider()

# ---- bulk grouping ----
st.subheader("3) 批量分组（针对上面批量上传的图片）")

if "img_groups" not in st.session_state:
    st.session_state.img_groups = []  # list[list[str]] of file names
    st.session_state.group_size = 0

if ipaths:
    colA, colB, colC = st.columns([1, 1, 2])
    with colA:
        do_group = st.button("🔀 批量分组", use_container_width=True)
    with colB:
        group_count = st.number_input("分组数量", min_value=1, max_value=999, value=3, step=1)
    with colC:
        st.caption("规则：自动分成 N 组；每组大小=ceil(总图片/N)；若最后不够，会随机复制图片补齐。")

    if do_group:
        names = [p.name for p in ipaths]
        res = auto_group(names, int(group_count), seed=random.randint(1, 10**9))
        st.session_state.img_groups = res.groups
        st.session_state.group_size = res.group_size
        st.success(f"已分组：{len(res.groups)} 组，每组 {res.group_size} 张（不足已随机补齐）")
else:
    st.info("先在上方批量上传图片，才能分组")

# show groups
if st.session_state.img_groups:
    with st.expander("查看当前分组"):
        for i, g in enumerate(st.session_state.img_groups, start=1):
            st.write(f"第{i}组（{len(g)}张）: " + ", ".join(g))

# ---- insert into all groups ----
st.subheader("3.2) 对所有组增加图片")
insert_files = st.file_uploader("选择要插入到每个分组的图片（可多选）", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key="insert_images")
insert_paths: List[Path] = []
if insert_files:
    idir2 = UPLOAD_DIR / "insert_images"
    idir2.mkdir(parents=True, exist_ok=True)
    for f in insert_files:
        p = idir2 / f.name
        p.write_bytes(f.getbuffer())
        insert_paths.append(p)

col1, col2, col3, col4 = st.columns([1, 1, 1, 2])
with col1:
    per_group_mode = st.selectbox("每组插入数量", ["整数", "随机"], index=0)
with col2:
    per_group_int = st.number_input("整数(当选择整数时)", min_value=0, max_value=999, value=1, step=1)
with col3:
    order = st.selectbox("插入顺序", ["随机", "按序"], index=0)
with col4:
    position = st.number_input("按序位置(1=第一张)", min_value=1, max_value=999, value=1, step=1)

if st.button("➕ 执行插入到所有组", disabled=not (st.session_state.img_groups and insert_paths)):
    insert_names = [p.name for p in insert_paths]
    per_group = 'random' if per_group_mode == "随机" else int(per_group_int)
    ord2 = 'random' if order == "随机" else 'position'
    st.session_state.img_groups = insert_into_all_groups(
        st.session_state.img_groups,
        insert_names,
        per_group=per_group,
        order=ord2,
        position=int(position),
        seed=random.randint(1, 10**9),
    )
    st.success("已插入完成")

st.divider()

# ---- generation ----
st.subheader("4) 生成文案")

scene_hint = st.text_area(
    "统一补充要求/风格（可选）",
    value="口吻像理想车主的日常记录；不要营销腔；标题不超过20字优先。",
    height=80,
)

video_scene_template = st.text_area(
    "视频情景描述模板（每个视频会套用：可写‘场景’‘镜头’‘动作’‘情绪’）",
    value="这是一段理想车主的真实使用视频。请你重点写：当时的场景/氛围、我在做什么、镜头里出现了哪些关键画面、出现的转折与感受。",
    height=110,
)

img_scene_template = st.text_area(
    "图片情景描述模板",
    value="这是一张理想车主的用车/出行照片。请结合画面给出真实体验记录。",
    height=90,
)

# choose what to generate
cA, cB, cC = st.columns(3)
with cA:
    gen_video = st.checkbox("生成：视频文（每个视频1篇）", value=True)
with cB:
    gen_img = st.checkbox("生成：图文（每张图片1篇）", value=False)
with cC:
    gen_group = st.checkbox("生成：图组文（每个分组1篇）", value=True)

run = st.button("🚀 开始生成", use_container_width=True)

all_notes: List[GeneratedNote] = []

if run:
    if gen_video and vpaths:
        items = []
        for p in vpaths:
            items.append({
                "media_name": p.name,
                "scene_desc": f"视频文件：{p.name}\n{video_scene_template}",
                "media_label": p.name,
                "media_names": p.name,
                "file_paths": [p],
            })
        notes = generate_notes_for_items(cfg=cfg, items=items, note_type="视频文", global_scene_hint=scene_hint)
        all_notes.extend(notes)
        st.success(f"视频文生成完成：{len(notes)} 篇")

    if gen_img and ipaths:
        items = []
        for p in ipaths:
            items.append({
                "media_name": p.name,
                "scene_desc": f"图片文件：{p.name}\n{img_scene_template}",
                "media_label": p.name,
                "media_names": p.name,
                "file_paths": [p],
            })
        notes = generate_notes_for_items(cfg=cfg, items=items, note_type="图文", global_scene_hint=scene_hint)
        all_notes.extend(notes)
        st.success(f"图文生成完成：{len(notes)} 篇")

    if gen_group and st.session_state.img_groups:
        items = []
        for i, g in enumerate(st.session_state.img_groups, start=1):
            group_name = f"图组_{i}"
            items.append({
                "media_name": group_name,
                "scene_desc": f"图片组：{group_name}\n包含图片：{', '.join(g)}\n{img_scene_template}",
                "media_label": group_name,
                "media_names": group_name,
                "group_files": g,
            })
        notes = generate_notes_for_items(cfg=cfg, items=items, note_type="图组文", global_scene_hint=scene_hint)
        all_notes.extend(notes)
        st.success(f"图组文生成完成：{len(notes)} 篇")

    # save notes to DB
    if selected_client:
        for n in all_notes:
            add_note({
                "client_id": selected_client["id"],
                "note_type": n.note_type,
                "title": n.title,
                "content": n.content,
                "summary": n.summary,
                "media_names": n.media_names,
            })

    st.session_state.last_generated = all_notes

# ---- outputs ----
notes = st.session_state.get("last_generated", [])
if notes:
    st.subheader("5) 导出")
    out_excel = Path("./outputs/小红书笔记_导出.xlsx").resolve()
    out_zip = Path("./outputs/小红书发布文案_txt.zip").resolve()

    colx, coly, colz = st.columns([1, 1, 2])
    with colx:
        if st.button("导出 Excel", use_container_width=True):
            export_notes_to_excel(notes, out_excel)
            st.session_state._excel_path = str(out_excel)
    with coly:
        if st.button("导出发布文案zip", use_container_width=True):
            export_publish_zip(notes, out_zip)
            st.session_state._zip_path = str(out_zip)
    with colz:
        st.caption("支持按客户导出到指定目录结构：需要先在首页设置‘导出根目录’，并在本页选择导出客户。")

    if st.session_state.get("_excel_path"):
        st.download_button("下载 Excel", data=Path(st.session_state._excel_path).read_bytes(), file_name="小红书笔记_导出.xlsx")
    if st.session_state.get("_zip_path"):
        st.download_button("下载发布文案zip", data=Path(st.session_state._zip_path).read_bytes(), file_name="小红书发布文案_txt.zip")

    # Export to filesystem structure
    exp_root = get_export_root()
    st.markdown("### 5.2 按目录结构导出（本地电脑路径）")
    if not exp_root:
        st.warning("你还没有设置导出根目录：请回到首页点‘导出目录设置’")
    elif not selected_client:
        st.warning("请在本页顶部选择一个导出客户")
    else:
        if st.button("📦 导出到客户目录结构", use_container_width=True):
            root = Path(exp_root)
            # map file paths
            vmap = {p.name: p for p in (UPLOAD_DIR/"videos").glob("*")}
            imap = {p.name: p for p in (UPLOAD_DIR/"images").glob("*")}
            insmap = {p.name: p for p in (UPLOAD_DIR/"insert_images").glob("*")}
            def get_path(name: str) -> Path:
                return vmap.get(name) or imap.get(name) or insmap.get(name) or (UPLOAD_DIR / name)

            for n in notes:
                if n.note_type == "视频文":
                    media_files = [get_path(n.media_names)]
                elif n.note_type == "图文":
                    media_files = [get_path(n.media_names)]
                else:
                    # group: infer from session groups order
                    idx = int(n.media_label.split("_")[-1]) if n.media_label.startswith("图组_") else None
                    if idx and idx-1 < len(st.session_state.img_groups):
                        media_files = [get_path(x) for x in st.session_state.img_groups[idx-1]]
                    else:
                        media_files = [get_path(x) for x in imap.keys()]

                export_note_to_fs(
                    export_root=root,
                    client=selected_client,
                    note_type=n.note_type,
                    title=n.title,
                    content=n.content,
                    media_files=media_files,
                    media_names_for_excel=n.media_names,
                    group_name=n.media_label if n.note_type=="图组文" else None,
                )
            st.success("导出完成")

    st.markdown("### 生成结果预览")
    for i, n in enumerate(notes, start=1):
        with st.expander(f"{i:03d} | {n.note_type} | {n.title}"):
            st.markdown(f"**素材**：{n.media_names}")
            st.write(n.content)
            st.caption(n.summary)
