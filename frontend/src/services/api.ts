import axios from 'axios'
import type { Client, ClientsResp, NotesResp, ModelCfgResp } from '../types/models'

export const api = axios.create({
//   baseURL: '/api',
//   timeout: 60000,
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 30000,
})


export async function createClient(payload: Omit<Client, 'id'|'created_at'|'updated_at'|'deleted'>) {
  const { data } = await api.post<Client>('/clients', payload)
  return data
}

export async function updateClient(id: number, payload: Partial<Client>) {
  const { data } = await api.put<Client>(`/clients/${id}`, payload)
  return data
}

export async function deleteClient(id: number) {
  const { data } = await api.delete(`/clients/${id}`)
  return data
}

export async function restoreClient(id: number) {
  const { data } = await api.post(`/clients/${id}/restore`)
  return data
}

export async function fetchNotes(clientId?: number): Promise<NotesResp['items']> {
  const { data } = await api.get<NotesResp>('/notes', { params: { client_id: clientId } })
  return data.items
}

export async function downloadClientsTemplate(): Promise<Blob> {
  const res = await api.get('/clients/excel/template', {
    responseType: 'blob',
  })
  return res.data
}

export async function exportSelectedClientsExcel(ids: number[]): Promise<Blob> {
  const res = await api.post('/clients/excel/export_selected', { ids }, { responseType: 'blob' })
  return res.data
}

export async function exportClientsExcel(includeDeleted = false): Promise<Blob> {
  const res = await api.get('/clients/excel/export', {
    params: { include_deleted: includeDeleted },
    responseType: 'blob',
  })
  return res.data
}

export async function importClientsExcel(
  file: File
): Promise<{ created: number; skipped: number; errors?: any[] }> {
  const fd = new FormData()
  fd.append('file', file)

  const res = await api.post('/clients/excel/import', fd, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })

  return res.data
}

export async function exportClientsExcelByIds(ids: number[]): Promise<Blob> {
  const res = await api.get('/clients/excel/export', {
    params: { ids: ids.join(',') },
    responseType: 'blob',
  })
  return res.data
}

export async function batchDeleteClients(ids: number[]): Promise<{ deleted: number }> {
  const { data } = await api.post('/clients/batch_delete', { ids })
  return data
}

// ========= 客户基础素材（basic assets） =========
export type ClientAsset = {
  id: number
  client_id: number
  asset_kind: 'image' | 'video'
  asset_scope: 'basic' | 'note'
  orig_name: string
  file_name: string
  rel_path: string
  size_bytes: number
  created_at: string
  url?: string // 后端 list 时会给
}

export async function listClientBasicAssets(clientId: number): Promise<ClientAsset[]> {
  const res = await api.get(`/clients/${clientId}/assets/basic`)
  return (res.data?.items || []) as ClientAsset[]
}

export async function uploadClientBasicAssets(
  clientId: number,
  files: File[]
): Promise<{ saved: number; asset_ids: number[] }> {
  const fd = new FormData()
  files.forEach((f) => fd.append('files', f))
  const res = await api.post(`/clients/${clientId}/assets/basic/upload`, fd, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}

export async function deleteClientBasicAsset(clientId: number, assetId: number): Promise<void> {
  await api.delete(`/clients/${clientId}/assets/basic/${assetId}`)
}

export function getAssetFileUrl(assetId: number) {
  const base = import.meta.env.VITE_API_BASE || ''
  // 如果 base 为空，走同域 /api 前缀；如果 base 有值（如 http://127.0.0.1:8000/api），就直接拼
  if (!base) return `/api/assets/file/${assetId}`
  return `${base}/assets/file/${assetId}`
}


// ✅ 硬删除（建议后端提供单独路由）
export async function hardDeleteClient(id: number) {
  return api.delete(`/clients/${id}/hard`).then(r => r.data)
}

export async function fetchDeletedClients() {
  const data = await fetchClients(true) // 先拿“包含已删除”的全量
  return (data || []).filter((c: any) =>
    Boolean(c.deleted === 1 || c.deleted === true || c.deleted_at || c.is_deleted)
  )
}

export async function fetchClients(includeDeleted = false, onlyDeleted = false): Promise<Client[]> {
  const { data } = await api.get<ClientsResp>('/clients', {
    params: {
      include_deleted: includeDeleted,
      only_deleted: onlyDeleted,
    },
  })
  return data.items
}


