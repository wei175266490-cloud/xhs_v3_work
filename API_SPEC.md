# XHS Note Tool - API 接口文档（FastAPI）

> Base URL: `http://127.0.0.1:8000/api`

## 1. Health
- `GET /health` → `{ status: "ok" }`

## 2. 客户 Clients
### 2.1 获取客户列表
- `GET /clients?include_deleted=false`

返回：
```json
{
  "items": [
    {
      "id": 1,
      "name": "张三",
      "car_model": "理想L6",
      "phone": "138...",
      "xhs_id": "7390...",
      "xhs_name": "在吃一点点",
      "wechat": "...",
      "xianyu": "...",
      "status": "等待资格",
      "task_count": 50,
      "curr_task_count": 50,
      "task_today_count": 50,
      "created_at": "2026-01-17T...",
      "updated_at": "2026-01-17T...",
      "deleted": 0
    }
  ]
}
```

### 2.2 新建客户
- `POST /clients`

Body：
```json
{
  "name": "张三",
  "car_model": "理想L6",
  "phone": "13800000000",
  "xhs_id": "739028205",
  "xhs_name": "在吃一点点",
  "wechat": "wxid_xxx",
  "xianyu": "咸鱼名",
  "status": "等待资格",
  "task_count": 50
}
```

### 2.3 编辑客户
- `PUT /clients/{id}`（同上字段，支持部分字段更新）

### 2.4 删除客户（进回收站）
- `DELETE /clients/{id}`

### 2.5 恢复客户
- `POST /clients/{id}/restore`

## 3. 笔记 Notes
### 3.1 获取笔记列表
- `GET /notes?client_id=1`

## 4. 模型配置 Settings
### 4.1 获取模型配置
- `GET /settings/model_cfg`

### 4.2 更新模型配置
- `PUT /settings/model_cfg`

Body：
```json
{
  "cfg": {
    "provider": "doubao",
    "model": "doubao-pro-32k",
    "transcribe_model": "",
    "base_url": "https://ark.cn-beijing.volces.com/api/v3"
  }
}
```

## 5. 生成 Generate（预留）
### 5.1 批量生成笔记
- `POST /generate/notes`

Body：
```json
{
  "cfg": { "provider": "openai", "model": "gpt-4o-2024-08-06" },
  "note_type": "图组文",
  "global_scene_hint": "视频情景描述为主",
  "client_id": 1,
  "items": [
    {
      "media_name": "group_1",
      "media_label": "图组-1",
      "media_names": "a.jpg|b.jpg|c.jpg",
      "scene_desc": "...由抽帧/图片理解得到..."
    }
  ]
}
```

## 6. 导出 Export（预留）
### 6.1 导出单条笔记到你的目录结构
- `POST /export/note`

Body：
```json
{
  "export_root": "D:/全部素材",
  "client_id": 1,
  "note_type": "图组文",
  "title": "标题",
  "content": "内容...#有理想的生活 #我的智系车",
  "media_paths": ["D:/input/a.jpg", "D:/input/b.jpg"],
  "media_names_for_excel": "a.jpg|b.jpg",
  "group_name": "图组-1"
}
```

返回：
```json
{ "note_dir": "D:/全部素材/全部素材/张三_L6/张三_L6_图组文/张三_L6_图组文_1" }
```
