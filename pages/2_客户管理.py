from pathlib import Path

import streamlit as st

from storage.repo import list_clients, upsert_client, soft_delete_client, list_notes
from utils.config_store import get_export_root
from services.exporter import CAR_OPTIONS, ensure_client_dirs

st.header("客户管理")

exp_root = get_export_root()

# --- add client dialog ---
if "show_add_client" not in st.session_state:
    st.session_state.show_add_client = False

if st.button("➕ 新建客户", use_container_width=True):
    st.session_state.show_add_client = True

if st.session_state.show_add_client:
    try:
        @st.dialog("新建客户")
        def _add():
            name = st.text_input("客户名称(必须)")
            car_model = st.selectbox("车型(必选)", CAR_OPTIONS, index=1)
            phone = st.text_input("电话(必须)")
            xhs_id = st.text_input("小红书ID(必须)")
            xhs_name = st.text_input("小红书名称(必须)")
            wechat = st.text_input("微信")
            xianyu = st.text_input("咸鱼")
            status = st.selectbox("状态", ["等待资格","等待制稿","进行中","已完成"], index=0)
            task_count = st.number_input("任务数量", min_value=0, max_value=9999, value=0, step=1)

            c1, c2 = st.columns(2)
            if c1.button("创建", use_container_width=True):
                if not (name and phone and xhs_id and xhs_name):
                    st.error("请把必填项填完整")
                    return
                cid = upsert_client({
                    "name": name,
                    "car_model": car_model,
                    "phone": phone,
                    "xhs_id": xhs_id,
                    "xhs_name": xhs_name,
                    "wechat": wechat,
                    "xianyu": xianyu,
                    "status": status,
                    "task_count": int(task_count),
                })
                # auto create dirs if export root set
                if exp_root:
                    ensure_client_dirs(Path(exp_root), name, car_model)
                st.success(f"已创建客户 #{cid}")
                st.session_state.show_add_client = False
                st.rerun()
            if c2.button("取消", use_container_width=True):
                st.session_state.show_add_client = False
                st.rerun()
        _add()
    except Exception:
        st.warning("当前 Streamlit 版本不支持弹窗。请升级 streamlit>=1.31。")

# --- search & filter ---
clients = list_clients()

search = st.text_input("搜索（客户名称/小红书ID/小红书名称/电话/微信/咸鱼）")

car_filter = st.multiselect("车型筛选", CAR_OPTIONS, default=[])
status_filter = st.multiselect("状态筛选", ["等待资格","等待制稿","进行中","已完成"], default=[])

# compute material counts
notes_all = list_notes(None)
by_client = {}
for n in notes_all:
    by_client.setdefault(n.get("client_id"), []).append(n)

def count_types(cid):
    ns = by_client.get(cid, [])
    c_img = sum(1 for x in ns if x["note_type"] == "图文")
    c_group = sum(1 for x in ns if x["note_type"] == "图组文")
    c_vid = sum(1 for x in ns if x["note_type"] == "视频文")
    return c_img, c_group, c_vid

filtered = []
for c in clients:
    if search:
        hay = " ".join([str(c.get(k) or "") for k in ["name","xhs_id","xhs_name","phone","wechat","xianyu"]])
        if search not in hay:
            continue
    if car_filter and c["car_model"] not in car_filter:
        continue
    if status_filter and c["status"] not in status_filter:
        continue
    filtered.append(c)

st.subheader(f"客户列表（{len(filtered)}）")

for c in filtered:
    img_n, group_n, vid_n = count_types(c["id"])
    with st.container(border=True):
        cols = st.columns([2,2,2,2,2,2,2])
        cols[0].markdown(f"**{c['name']}**")
        cols[1].write(c["car_model"])
        cols[2].write(c["phone"])
        cols[3].write(f"{c['xhs_name']} ({c['xhs_id']})")
        cols[4].write(c.get("status"))
        cols[5].write(f"图文:{img_n} 图组:{group_n} 视频:{vid_n}")

        with cols[6]:
            if st.button("查看素材", key=f"view_{c['id']}"):
                st.session_state["view_client"] = c["id"]
            if st.button("编辑", key=f"edit_{c['id']}"):
                st.session_state["edit_client"] = c["id"]
            if st.button("删除", key=f"del_{c['id']}"):
                soft_delete_client(c["id"])
                st.success("已移入回收站")
                st.rerun()

# --- edit dialog ---
if st.session_state.get("edit_client"):
    cid = st.session_state.get("edit_client")
    c0 = next((x for x in clients if x["id"] == cid), None)
    if c0:
        try:
            @st.dialog(f"编辑客户 #{cid}")
            def _edit():
                name = st.text_input("客户名称", value=c0["name"])
                car_model = st.selectbox("车型", CAR_OPTIONS, index=CAR_OPTIONS.index(c0["car_model"]) if c0["car_model"] in CAR_OPTIONS else 0)
                phone = st.text_input("电话", value=c0["phone"])
                xhs_id = st.text_input("小红书ID", value=c0["xhs_id"])
                xhs_name = st.text_input("小红书名称", value=c0["xhs_name"])
                wechat = st.text_input("微信", value=c0.get("wechat") or "")
                xianyu = st.text_input("咸鱼", value=c0.get("xianyu") or "")
                status = st.selectbox("状态", ["等待资格","等待制稿","进行中","已完成"], index=["等待资格","等待制稿","进行中","已完成"].index(c0.get("status") or "等待资格"))
                task_count = st.number_input("任务数量", min_value=0, max_value=9999, value=int(c0.get("task_count") or 0), step=1)

                c1, c2 = st.columns(2)
                if c1.button("保存", use_container_width=True):
                    upsert_client({
                        "name": name,
                        "car_model": car_model,
                        "phone": phone,
                        "xhs_id": xhs_id,
                        "xhs_name": xhs_name,
                        "wechat": wechat,
                        "xianyu": xianyu,
                        "status": status,
                        "task_count": int(task_count),
                    }, client_id=cid)
                    if exp_root:
                        ensure_client_dirs(Path(exp_root), name, car_model)
                    st.success("已保存")
                    st.session_state["edit_client"] = None
                    st.rerun()
                if c2.button("取消", use_container_width=True):
                    st.session_state["edit_client"] = None
                    st.rerun()

            _edit()
        except Exception:
            st.warning("当前 Streamlit 版本不支持弹窗。")

# --- view materials ---
if st.session_state.get("view_client"):
    vcid = st.session_state.get("view_client")
    st.divider()
    st.subheader(f"素材预览（客户 #{vcid}）")
    ns = [n for n in notes_all if n.get("client_id") == vcid]
    if not ns:
        st.info("暂无素材。请去‘生成器’选择该客户后生成。")
    for i, n in enumerate(ns, start=1):
        with st.expander(f"{i:03d} | {n['note_type']} | {n['title']}"):
            st.markdown(f"**素材**：{n['media_names']}")
            st.write(n['content'])
            st.caption(n['summary'])

    if st.button("关闭预览"):
        st.session_state["view_client"] = None
        st.rerun()
