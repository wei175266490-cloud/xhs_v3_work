# 如何启动 FastAPI + React（不影响原 Streamlit）

你的 Streamlit 版本仍然可以照常启动；下面新增的是“可选”的 API + 前端。

## 1) 启动 FastAPI（后端）
在项目根目录：

```bash
cd xhs_note_tool_multimodel_v3
python -m venv .venv
# Windows
.venv\Scripts\activate
# mac/linux
source .venv/bin/activate

pip install -r requirements.txt

# 启动
uvicorn api_server.main:app --host 127.0.0.1 --port 8000 --reload
```

打开：
- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/health`

## 2) 启动 React（前端）
另开一个终端：

```bash
cd xhs_note_tool_multimodel_v3/frontend
npm i
npm run dev
```

打开：`http://127.0.0.1:5173`

> 说明：Vite 已配置代理 `/api` → `http://127.0.0.1:8000`。

## 3) 环境变量（仍然推荐）
API Key 等敏感信息 **依然建议用环境变量**：

### Windows PowerShell
```powershell
setx OPENAI_API_KEY "你的Key"
```
重新打开终端生效。

### macOS / Linux
```bash
export OPENAI_API_KEY="你的Key"
```

### 也可以用 `.env`
在项目根目录新建 `.env`：
```env
OPENAI_API_KEY=你的Key
OPENAI_MODEL=gpt-4o-2024-08-06
```

