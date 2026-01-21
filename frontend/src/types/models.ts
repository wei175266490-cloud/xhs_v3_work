export type Client = {
  id: number
  name: string
  car_model: string
  phone: string
  xhs_id: string
  xhs_name: string
  wechat?: string | null
  xianyu?: string | null
  status: string
  task_count: number
  created_at: string
  updated_at: string
  deleted: number
}

export type ClientsResp = { items: Client[] }

export type Note = {
  id: number
  client_id?: number | null
  note_type: string
  title: string
  content: string
  summary: string
  media_names: string
  created_at: string
}

export type NotesResp = { items: Note[] }

export type ModelCfgResp = { cfg: Record<string, any> }

export type Client = {
  id: number
  name: string
  phone: string
  car_model: string
  car_model_custom?: string | null
  region_province?: string | null
  region_city?: string | null
  xhs_id: string
  xhs_name: string
  wechat?: string | null
  xianyu?: string | null
  fans_count: number
  stage_status: string

  target_total: number
  target_reach: number
  target_promote: number
  use_global_target_total: boolean
  use_global_target_reach: boolean
  use_global_target_promote: boolean

  submit_total: number
  submit_week: number
  submit_today: number

  renew_days_left: number

  image_assets_count: number
  video_assets_count: number

  deleted: number
  created_at: string
  updated_at: string

  note_stock?: { image: number; image_group: number; video: number }
}

