import streamlit as st

from storage.repo import ensure_db
from utils.config_store import get_model_config, set_model_config, get_export_root, set_export_root

ensure_db()

st.set_page_config(page_title="小红书笔记生成工具", layout="wide")

st.title("小红书笔记生成工具（多模型 + 批量分组 + 客户管理 + 导出目录）")

st.info("左侧菜单进入：生成器 / 客户管理 / 回收站。顶部按钮可配置模型与导出目录。")

# --- top action bar ---
col1, col2 = st.columns([1, 1])

with col1:
    if st.button("⚙️ 模型参数设置", use_container_width=True):
        st.session_state["_show_model_dialog"] = True

with col2:
    if st.button("📁 导出目录设置", use_container_width=True):
        st.session_state["_show_export_dialog"] = True


# --- dialogs ---
if st.session_state.get("_show_model_dialog"):
    try:
        @st.dialog("模型参数设置")
        def _model_dialog():
            cfg = get_model_config()
            provider = st.selectbox("Provider", ["doubao", "openai"], index=0 if cfg.get("provider") == "doubao" else 1)
            st.markdown("#### 豆包（Ark）")
            doubao_api_key = st.text_input("DOUBAO_API_KEY", value=cfg.get("doubao_api_key", ""), type="password")
            doubao_endpoint = st.text_input("DOUBAO_ENDPOINT", value=cfg.get("doubao_endpoint", ""))
            doubao_model = st.text_input("DOUBAO_MODEL", value=cfg.get("doubao_model", ""))

            st.markdown("#### OpenAI / 网关")
            openai_api_key = st.text_input("OPENAI_API_KEY", value=cfg.get("openai_api_key", ""), type="password")
            openai_model = st.text_input("OPENAI_MODEL", value=cfg.get("openai_model", "gpt-4o-2024-08-06"))
            base_url = st.text_input("BASE_URL（官方/兼容网关）", value=cfg.get("base_url", "https://api.openai.com/v1"))

            c1, c2 = st.columns(2)
            if c1.button("保存并应用", use_container_width=True):
                new_cfg = {
                    "provider": provider,
                    "doubao_api_key": doubao_api_key,
                    "doubao_endpoint": doubao_endpoint,
                    "doubao_model": doubao_model,
                    "openai_api_key": openai_api_key,
                    "openai_model": openai_model,
                    "base_url": base_url,
                }
                set_model_config(new_cfg)
                st.success("已保存")
                st.session_state["_show_model_dialog"] = False
                st.rerun()
            if c2.button("取消", use_container_width=True):
                st.session_state["_show_model_dialog"] = False
                st.rerun()

        _model_dialog()
    except Exception:
        st.warning("当前 Streamlit 版本不支持弹窗（st.dialog）。请升级 streamlit>=1.31，或直接在侧边栏填写环境变量。")


if st.session_state.get("_show_export_dialog"):
    try:
        @st.dialog("导出目录设置")
        def _export_dialog():
            current = get_export_root()
            path = st.text_input("导出根目录（首次需要填写，建议设置为你电脑的一个固定文件夹）", value=current)
            c1, c2 = st.columns(2)
            if c1.button("保存", use_container_width=True):
                set_export_root(path)
                st.success("已保存")
                st.session_state["_show_export_dialog"] = False
                st.rerun()
            if c2.button("取消", use_container_width=True):
                st.session_state["_show_export_dialog"] = False
                st.rerun()

        _export_dialog()
    except Exception:
        st.warning("当前 Streamlit 版本不支持弹窗（st.dialog）。请升级 streamlit>=1.31。")


st.markdown("""
### 功能概览
- 生成器：批量上传视频/图片；图片自动分组；对所有组插入图片；生成图文/视频文/图组文；导出 Excel + 发布文案 zip；按客户导出目录结构。
- 客户管理：新增/编辑/删除（进回收站）/查看素材（以小红书笔记形式预览）。
- 回收站：恢复客户。

> 说明：本工具默认让你输入“情景描述”，再由模型生成文案。后续你要接入自动抽帧/转写，我也可以继续把模块接上。
""")
