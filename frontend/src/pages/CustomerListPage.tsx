import React, { useEffect, useMemo, useState,useRef } from 'react'
import {
  Button,
  Card,
  Col,
  Drawer,
  Form,
  Input,
  Modal,
  Row,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
  Badge,
  Tooltip,
  InputNumber,
  Checkbox,
  Tabs,
  Image,
  Divider,
  Spin,
  Upload,
  List,
  Popconfirm,

} from 'antd'

import type { ColumnsType } from 'antd/es/table'
import {
  PlusOutlined,
  ReloadOutlined,
  DeleteOutlined,
  EditOutlined,
  EyeOutlined,
  RollbackOutlined,
  UploadOutlined,
  DownloadOutlined,
  InboxOutlined,

} from '@ant-design/icons'
import dayjs from 'dayjs'

import type { Client, Note } from '../types/models'

import { fetchDeletedClients, hardDeleteClient } from '../services/api'
import {
    createClient,
    deleteClient,
    fetchClients,
    fetchNotes,
    restoreClient,
    updateClient,
    // ✅ Excel 相关（关键）
    downloadClientsTemplate,
    exportClientsExcel,
    importClientsExcel,
    exportSelectedClientsExcel,
    exportClientsExcelByIds,
    batchDeleteClients,

    listClientBasicAssets,
    uploadClientBasicAssets,
    deleteClientBasicAsset,
    type ClientAsset,

    } from '../services/api'

//import { exportClientsExcelByIds,batchDeleteClients, } from '../services/api'
import type { UploadFile } from 'antd/es/upload/interface'

const { Title, Text } = Typography

const CAR_OPTIONS = ['理想one', '理想L6', '理想L7', '理想L8', '理想L9', '理想i6', '理想i8', '理想MEGA', '自定义']
//
// 列表筛选用：旧 status（兼容）
const STATUS_OPTIONS = ['等资格', '等制稿', '等发布', '发布中..', '达成目标']
// 创建/编辑用：新 stage_status
const STAGE_STATUS_OPTIONS = ['等资格', '等素材', '等制稿', '等发布', '发布中', '已完成']

// // 笔记库存筛选
// const [noteStockFilter, setNoteStockFilter] = useState<NumFilter>({})
// // 素材库存筛选
// const [assetFilter, setAssetFilter] = useState<NumFilter

type NoteStock = { image?: number; image_group?: number; video?: number }
type ChinaPCA = Record<string, string[]>



type NumOp = 'gt' | 'lt' | 'eq'
type NumFilter = {
  field?: string
  op?: NumOp
  value?: number
}

function confirmDuplicate(filename: string): Promise<'rename' | 'skip'> {
  return new Promise((resolve) => {
    Modal.confirm({
      title: '发现重复文件',
      content: `「${filename}」已存在，是否继续上传？继续将自动重命名保留两份。`,
      okText: '继续上传（自动重命名）',
      cancelText: '跳过该文件',
      onOk: () => resolve('rename'),
      onCancel: () => resolve('skip'),
    })
  })
}

function splitNameExt(filename: string) {
  const idx = filename.lastIndexOf('.')
  if (idx <= 0) return { base: filename, ext: '' }
  return { base: filename.slice(0, idx), ext: filename.slice(idx) } // ext includes "."
}

function makeNextName(original: string, exists: Set<string>) {
  const { base, ext } = splitNameExt(original)

  // 如果 original 本身不重复就直接用
  if (!exists.has(original)) return original

  // 否则从 (2) 开始递增
  let i = 2
  while (true) {
    const name = `${base}(${i})${ext}`
    if (!exists.has(name)) return name
    i++
  }
}

function renameFile(file: File, newName: string) {
  return new File([file], newName, { type: file.type, lastModified: file.lastModified })
}


function matchNum(op?: NumOp, left?: number, right?: number) {
  if (op === 'gt') return (left ?? 0) > (right ?? 0)
  if (op === 'lt') return (left ?? 0) < (right ?? 0)
  if (op === 'eq') return (left ?? 0) === (right ?? 0)
  return true
}

function getStageStatus(c: any): string {
  // 统一用 stage_status，兼容旧 status
  const s = String(c?.stage_status ?? c?.status ?? '').trim()

  // 可选：兼容你历史数据里“发布中..”
  if (s === '发布中..') return '发布中'
  return s
}

function statusColor(status: string) {
  if (status.includes('达成') || status.includes('完成') || status.includes('已完成')) return 'success'
  if (status.includes('发布中') || status.includes('进行')) return 'processing'
  if (status.includes('异常') || status.includes('暂停')) return 'warning'
  return 'default'
}



export default function CustomerListPage() {
  const [loading, setLoading] = useState(false)
  const [clients, setClients] = useState<Client[]>([])
  const [includeDeleted, setIncludeDeleted] = useState(false)


  // ✅ 回收站弹窗
  const [recycleOpen, setRecycleOpen] = useState(false)
  const [recycleLoading, setRecycleLoading] = useState(false)
  const [deletedClients, setDeletedClients] = useState<Client[]>([])

  const uploadingLockRef = useRef(false)

  // ✅ 创建后自动打开素材Tab + 弹出上传弹窗
  const [activeDetailTab, setActiveDetailTab] = useState<'assets' | 'notes'>('assets')
  const [uploadModalOpen, setUploadModalOpen] = useState(false)

  // ✅ 上传弹窗里的受控 fileList
  const [uploadModalFileList, setUploadModalFileList] = useState<UploadFile[]>([])

  const importInputRef = useRef<HTMLInputElement | null>(null)
  // filters
  const [q, setQ] = useState('')
  const [carModel, setCarModel] = useState<string>('__ALL__')
  const [status, setStatus] = useState<string>('__ALL__')

  // 数值筛选：笔记库存 & 素材库存
  const [noteStockFilter, setNoteStockFilter] = useState<NumFilter>({})
  const [assetFilter, setAssetFilter] = useState<NumFilter>({})

  // ✅ 批量选择：图片 / 视频
  const [selectedImageIds, setSelectedImageIds] = useState<number[]>([])
  const [selectedVideoIds, setSelectedVideoIds] = useState<number[]>([])

  // selection
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([])

  // create/edit modal
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<Client | null>(null)
  const [form] = Form.useForm()

  // detail drawer
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [detailClient, setDetailClient] = useState<Client | null>(null)
  const [notes, setNotes] = useState<Note[]>([])
  const [notesLoading, setNotesLoading] = useState(false)

  // excel modal（占位）
  const [excelOpen, setExcelOpen] = useState(false)
  const [excelBusy, setExcelBusy] = useState(false)

  //页码
  const [pageSize, setPageSize] = useState<number>(12)
  const [currentPage, setCurrentPage] = useState<number>(1)

  // ✅ 车型自定义显示控制
  const [carModelVal, setCarModelVal] = useState<string>('理想L6')

  // ✅ 地区数据
  const [pca, setPca] = useState<ChinaPCA>({})
  const [province, setProvince] = useState<string | undefined>(undefined)
  const [city, setCity] = useState<string | undefined>(undefined)

  // 基础素材
  const [assets, setAssets] = useState<ClientAsset[]>([])
  const [assetsLoading, setAssetsLoading] = useState(false)
  const [assetsUploading, setAssetsUploading] = useState(false)

  const imageAssets = useMemo(() => assets.filter((a) => a.asset_kind === 'image'), [assets])
  const videoAssets = useMemo(() => assets.filter((a) => a.asset_kind === 'video'), [assets])

  // 省/市下拉 options（避免每次 render 重算）
  const provinceOptions = useMemo(() => {
    return Object.keys(pca).map((k) => ({ value: k, label: k }))
  }, [pca])

  const cityOptions = useMemo(() => {
    if (!province) return []
    const arr = pca[province] || []
    return arr.map((x) => ({ value: x, label: x }))
}, [pca, province])

  // ✅ 素材上传计数（仅前端计数展示）
  const [videoFiles, setVideoFiles] = useState<File[]>([])
  const [imageFiles, setImageFiles] = useState<File[]>([])

  // ✅ 目标“用全局”勾选：用来控制输入禁用（表单里也会存字段）
  const useGlobalTotal = Form.useWatch('use_global_target_total', form)
  const useGlobalReach = Form.useWatch('use_global_target_reach', form)
  const useGlobalPromote = Form.useWatch('use_global_target_promote', form)

//   const inputRef = useRef<HTMLInputElement | null>(null)
//   const [selectedFiles, setSelectedFiles] = useState<File[]>([])
//   const [basicAssets, setBasicAssets] = useState<ClientAsset[]>([])

  const [draggerList, setDraggerList] = useState<UploadFile[]>([])

//   const refreshBasicAssets = async () => {
//   if (!detailClient) return
//   const items = await listClientBasicAssets(!detailClient.id)
//   setBasicAssets(items)
// }
//
// const onPickFiles = (e: React.ChangeEvent<HTMLInputElement>) => {
//   const files = Array.from(e.target.files || [])
//   setSelectedFiles(files) // ✅不要 append，直接覆盖
// }
//
// const onUpload = async () => {
//   if (!!detailClient) return
//   if (selectedFiles.length === 0) return
//
//   await uploadClientBasicAssets(!detailClient.id, selectedFiles)
//
//   // ✅关键：避免下次重复上传
//   setSelectedFiles([])
//   if (inputRef.current) inputRef.current.value = ''
//
//   // ✅刷新列表
//   await refreshBasicAssets()
// }

function openRecycleBin() {
  setRecycleOpen(true)
  loadRecycleBin()
}




async function loadRecycleBin() {
  setRecycleLoading(true)
  try {
    const items = await fetchDeletedClients()
    setDeletedClients(items)
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '加载回收站失败')
  } finally {
    setRecycleLoading(false)
  }
}

async function onRestoreFromRecycle(c: Client) {
  try {
    await restoreClient((c as any).id)
    message.success('已恢复到客户列表')
    await loadRecycleBin()   // 回收站刷新
    await reload()           // 客户列表刷新（恢复后立刻出现）
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '恢复失败')
  }
}

async function onHardDeleteFromRecycle(c: Client) {
  try {
    await hardDeleteClient((c as any).id)
    message.success('已彻底删除（包含素材）')
    await loadRecycleBin()   // 回收站刷新
    // 不需要 reload()，因为客户列表本来就不展示删除客户
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '彻底删除失败')
  }
}


async function handleBatchDeleteAssets(clientId: number, assetIds: number[]) {
  const ids = Array.from(new Set(assetIds)).filter(Boolean)
  if (ids.length === 0) return

  Modal.confirm({
    title: `确认批量删除 ${ids.length} 个素材？`,
    content: '删除后不可恢复。',
    okText: '删除',
    cancelText: '取消',
    okButtonProps: { danger: true },
    async onOk() {
      setAssetsLoading(true)
      try {
        // 控制并发，避免压垮后端
        const concurrency = 5
        let ok = 0
        let fail = 0

        for (let i = 0; i < ids.length; i += concurrency) {
          const chunk = ids.slice(i, i + concurrency)
          const results = await Promise.allSettled(chunk.map((id) => deleteClientBasicAsset(clientId, id)))
          results.forEach((r) => (r.status === 'fulfilled' ? ok++ : fail++))
        }

        message.success(`批量删除完成：成功 ${ok}，失败 ${fail}`)
        setSelectedImageIds([])
        setSelectedVideoIds([])
        await reloadAssets(clientId)
      } catch (e: any) {
        message.error(e?.response?.data?.detail || e?.message || '批量删除失败')
      } finally {
        setAssetsLoading(false)
      }
    },
  })
}


  async function reload() {
    setLoading(true)
    try {
      const items = await fetchClients(includeDeleted)
      setClients(items)
    } catch (e: any) {
      message.error(e?.message || '加载失败')
    } finally {
      setLoading(false)
    }
  }

  async function reloadAssets(clientId: number) {
  setAssetsLoading(true)
  try {
    const items = await listClientBasicAssets(clientId)
    setAssets(items)
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '加载素材失败')
  } finally {
    setAssetsLoading(false)
  }
}

async function handleUploadAssets(clientId: number, files: File[]) {
  if (!files.length) return
  setAssetsUploading(true)
  try {
    const res = await uploadClientBasicAssets(clientId, files)
    message.success(`上传完成：${res.saved} 个`)
    await reloadAssets(clientId)
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '上传失败')
  } finally {
    setAssetsUploading(false)
  }
}

async function handleDeleteAsset(clientId: number, assetId: number) {
  try {
    await deleteClientBasicAsset(clientId, assetId)
    message.success('已删除')
    await reloadAssets(clientId)
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '删除失败')
  }
}

  useEffect(() => {
    reload()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [includeDeleted])

  useEffect(() => {
    setCurrentPage(1)
  }, [q, carModel, status, noteStockFilter, assetFilter])

  // 省市数据：public/china_pca.json（可选）
  // 省市数据：public/china_pca.json（可选）
  // 结构示例：{ "广东省": ["深圳市","广州市"], "北京市": ["北京市"] }
  useEffect(() => {
      let cancelled = false
      ;(async () => {
        try {
          const res = await fetch('/china_pca.json', { cache: 'no-store' })
          if (!res.ok) {
            // 文件不存在也没关系：不影响页面其它功能
            if (!cancelled) setPca({})
            return
          }
          const data = (await res.json()) as ChinaPCA
          if (!cancelled) setPca(data || {})
        } catch {
          if (!cancelled) setPca({})
        }
      })()

      return () => {
        cancelled = true
      }
    }, [])

  const filtered = useMemo(() => {
      const kw = q.trim()

      return clients.filter((c: any) => {
        // 车型筛选
        if (carModel !== '__ALL__' && (c.car_model ?? '') !== carModel) return false

        // ✅ 阶段状态筛选（修复点：用 stage_status，而不是 status）
        if (status !== '__ALL__') {
          const s = getStageStatus(c)
          if (s !== status) return false
        }

        // 关键词筛选
        if (kw) {
          const hay = `${c.name ?? ''} ${c.xhs_id ?? ''} ${c.xhs_name ?? ''} ${c.phone ?? ''} ${c.wechat ?? ''} ${c.xianyu ?? ''}`
          if (!hay.includes(kw)) return false
        }

        // ✅ 笔记库存筛选（图组文/视频文 + > < =）
        if (noteStockFilter.field && noteStockFilter.op && noteStockFilter.value !== undefined) {
          const stock: NoteStock = (c as any).note_stock || {}
          const left =
            noteStockFilter.field === 'note_image_group'
              ? Number(stock.image_group ?? 0)
              : Number(stock.video ?? 0)

          if (!matchNum(noteStockFilter.op, left, noteStockFilter.value)) return false
        }

        // ✅ 素材库存筛选（图片素材/视频素材 + > < =）
        if (assetFilter.field && assetFilter.op && assetFilter.value !== undefined) {
          const left =
            assetFilter.field === 'image_assets_count'
              ? Number((c as any).image_assets_count ?? 0)
              : Number((c as any).video_assets_count ?? 0)

          if (!matchNum(assetFilter.op, left, assetFilter.value)) return false
        }

        return true
      })
  }, [clients, q, carModel, status, noteStockFilter, assetFilter])


  const carSelectOptions = useMemo(() => {
    return [{ value: '__ALL__', label: '全部' }, ...CAR_OPTIONS.map((x) => ({ value: x, label: x }))]
  }, [])

  const statusSelectOptions = useMemo(() => {
    return [{ value: '__ALL__', label: '全部' }, ...STAGE_STATUS_OPTIONS.map((x) => ({ value: x, label: x }))]
  }, [])



  const columns: ColumnsType<Client> = [
    {
      title: '客户信息',
      key: 'info',
      width: 520,
      ellipsis: true,
      render: (_: any, r: any) => (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <strong>{r.name}</strong>
            <span
              style={{
                fontSize: 12,
                padding: '0 6px',
                border: '1px solid #e5e7eb',
                borderRadius: 999,
              }}
            >
              {r.car_model ?? '-'}
              {r.car_model === '自定义' && (r as any).car_model_custom ? `·${(r as any).car_model_custom}` : ''}
            </span>
            {(r as any).region_province ? (
              <span style={{ fontSize: 12, color: '#6b7280' }}>
                {(r as any).region_province}
                {(r as any).region_city ? `-${(r as any).region_city}` : ''}
              </span>
            ) : null}
          </div>

          <div style={{ fontSize: 12, color: '#6b7280', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            <span>📞 {r.phone ?? '-'}</span>
            <span style={{ marginLeft: 10 }}>🍠 {r.xhs_name ?? '-'}</span>
            <span style={{ marginLeft: 10 }}>ID {r.xhs_id ?? '-'}</span>
            {(r as any).wechat ? <span style={{ marginLeft: 10 }}>微信 {(r as any).wechat}</span> : null}
            {(r as any).xianyu ? <span style={{ marginLeft: 10 }}>咸鱼 {(r as any).xianyu}</span> : null}
          </div>
        </div>
      ),
    },

    // ✅ 1. 笔记库存：只显示 图组文 + 视频文
    {
      title: '笔记库存',
      dataIndex: 'note_stock' as any,
      key: 'note_stock',
      width: 150,
      render: (_: any, r: any) => {
        const stock: NoteStock = (r as any).note_stock || {}
        return (
          <div style={{ fontSize: 12, lineHeight: '18px' }}>
            <div>图组文:{stock.image_group ?? 0}</div>
            <div>视频文:{stock.video ?? 0}</div>
          </div>
        )
      },
    },

    {
      title: '阶段状态',
      dataIndex: 'stage_status' as any,
      key: 'stage_status',
      width: 120,
      render: (v: any, r: any) => {
        const s = String(v ?? (r as any).status ?? '')
        return <Badge status={statusColor(s) as any} text={<span style={{ fontWeight: 500 }}>{s || '-'}</span>} />
      },
    },

    // ✅ 2. 目标展示：总目标=发布数/目标数；达标=当前达标/需达标；晋升=当前晋升/需晋升
    {
      title: '目标',
      key: 'targets',
      width: 220,
      render: (_: any, r: any) => {
        const submitTotal = Number((r as any).submit_total ?? 0)
        const targetTotal = Number((r as any).target_total ?? 0)

        // 这两个 done 字段如果后端暂时没提供，就默认 0，不会报错
        const reachDone = Number((r as any).target_reach_done ?? 0)
        const reachNeed = Number((r as any).target_reach ?? 0)

        const promoteDone = Number((r as any).target_promote_done ?? 0)
        const promoteNeed = Number((r as any).target_promote ?? 0)

        return (
          <div style={{ fontSize: 12, lineHeight: '18px' }}>
            <div>目标：{submitTotal}/{targetTotal}</div>
            <div>达标：{reachDone}/{reachNeed}</div>
            <div>晋升：{promoteDone}/{promoteNeed}</div>
          </div>
        )
      },
    },

    // ✅ 3. 素材库存：图片素材/视频素材
    {
      title: '素材库存',
      key: 'assets',
      width: 170,
      render: (_: any, r: any) => (
        <div style={{ fontSize: 12, lineHeight: '18px' }}>
          <div>图片素材：{Number((r as any).image_assets_count ?? 0)}</div>
          <div>视频素材：{Number((r as any).video_assets_count ?? 0)}</div>
        </div>
      ),
    },

    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (v: any) => <Text type="secondary">{v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '-'}</Text>,
    },

    {
      title: '操作',
      key: 'action',
      width: 220,
      fixed: 'right',
      render: (_: any, r: any) => (
        <Space size={8}>
          <Button size="small" icon={<EyeOutlined />} onClick={() => openDetail(r)}>
            查看
          </Button>
          <Button size="small" icon={<EditOutlined />} onClick={() => openEdit(r)}>
            编辑
          </Button>
          <Button size="small" danger icon={<DeleteOutlined />} onClick={() => onDelete(r)}>
            删除
           </Button>
        </Space>
      ),
    },
  ]

  function openCreate() {
    setEditing(null)
    form.resetFields()
    form.setFieldsValue({
      name: '',
      phone: '',
      car_model: '理想L6',
      car_model_custom: '',
      region_province: undefined,
      region_city: undefined,
      xhs_id: '',
      xhs_name: '',
      wechat: '',
      xianyu: '',
      stage_status: '等资格',

      // ✅ 4. 三个目标：数字 + 勾选用全局
      target_total: 0,
      target_reach: 0,
      target_promote: 0,
      use_global_target_total: false,
      use_global_target_reach: false,
      use_global_target_promote: false,

      image_assets_count: 0,
      video_assets_count: 0,
    })
    setCarModelVal('理想L6')
    setProvince(undefined)
    setCity(undefined)
    setVideoFiles([])
    setImageFiles([])
    setModalOpen(true)
  }

  function openEdit(c: Client) {
    setEditing(c)
    form.setFieldsValue({
      name: (c as any).name,
      phone: (c as any).phone,
      car_model: (c as any).car_model,
      car_model_custom: (c as any).car_model_custom,
      region_province: (c as any).region_province,
      region_city: (c as any).region_city,
      xhs_id: (c as any).xhs_id,
      xhs_name: (c as any).xhs_name,
      wechat: (c as any).wechat,
      xianyu: (c as any).xianyu,

      stage_status: (c as any).stage_status ?? '等资格',

      target_total: (c as any).target_total ?? 0,
      target_reach: (c as any).target_reach ?? 0,
      target_promote: (c as any).target_promote ?? 0,

      use_global_target_total: Boolean((c as any).use_global_target_total),
      use_global_target_reach: Boolean((c as any).use_global_target_reach),
      use_global_target_promote: Boolean((c as any).use_global_target_promote),

      image_assets_count: (c as any).image_assets_count ?? 0,
      video_assets_count: (c as any).video_assets_count ?? 0,

    })
    const prov = (c as any).region_province || undefined
    const cit = (c as any).region_city || undefined
    setCarModelVal((c as any).car_model ?? '理想L6')

    setProvince(prov)
    setCity(cit)
    setVideoFiles([])
    setImageFiles([])
    setModalOpen(true)
  }

  async function onSubmit() {
    const values = await form.validateFields()

    if (values.car_model === '自定义' && !values.car_model_custom) {
      message.error('选择自定义车型后必须填写自定义名称')
      return
    }

    // ✅ 4. 勾选“用全局”时：输入框禁用，提交时把值置 0（后端用全局覆盖）
    const payload = {
      ...values,
      target_total: values.use_global_target_total ? 0 : Number(values.target_total ?? 0),
      target_reach: values.use_global_target_reach ? 0 : Number(values.target_reach ?? 0),
      target_promote: values.use_global_target_promote ? 0 : Number(values.target_promote ?? 0),
      image_assets_count: Number(values.image_assets_count ?? 0),
      video_assets_count: Number(values.video_assets_count ?? 0),
    }

    try {
      if (editing) {
        await updateClient((editing as any).id, payload)
        message.success('已更新')
      } else {
          const created = await createClient(payload)     // ⚠️ 关键：要能拿到 id
          message.success('已创建')

          setModalOpen(false)

          // 1) 刷新列表
          await reload()

          // 2) 自动打开详情 Drawer（建议用 created.id；如果没有就从列表里找）
          const newId = (created as any)?.id
          if (newId) {
            // 找到刚创建的客户对象（用最新 clients 列表可能会有时序问题，所以最好 reload 后再 fetch 一次或从返回值构造）
            const c = { ...(created as any), id: newId } as any
            await openDetail(c)
          } else {
            // 如果 createClient 没返回 id：退而求其次，reload 后从 clients 里用唯一字段找（比如 xhs_id）
            // 这里不展开了，最好让后端返回 id
          }

          // 3) 切到素材Tab 并弹出上传弹窗
          setActiveDetailTab('assets')
          setUploadModalOpen(true)
        }
      setModalOpen(false)
      await reload()
    } catch (e: any) {
      message.error(e?.response?.data?.detail || e?.message || '操作失败')
    }
  }

  async function onDelete(c: Client) {
    Modal.confirm({
      title: `删除客户：${(c as any).name}？`,
      content: '删除后删除后将不可恢复。',
      okText: '删除',
      okButtonProps: { danger: true },
      cancelText: '取消',
      async onOk() {
        await deleteClient((c as any).id)
        message.success('已删除')
        await reload()
      },
    })
  }

  async function onBatchDelete() {
      const ids = selectedRowKeys.map((x) => Number(x)).filter((x) => !Number.isNaN(x))

      if (ids.length === 0) return

      Modal.confirm({
        title: `确定删除选中的 ${ids.length} 个客户？`,
        content: '删除后不可恢复。',
        okText: '删除',
        okButtonProps: { danger: true },
        cancelText: '取消',
        async onOk() {
          setLoading(true)
          try {
            // 并发删除（限制并发避免压垮后端）
            const concurrency = 5
            let ok = 0
            let fail = 0

            for (let i = 0; i < ids.length; i += concurrency) {
              const chunk = ids.slice(i, i + concurrency)
              const results = await Promise.allSettled(chunk.map((id) => deleteClient(id)))
              results.forEach((r) => {
                if (r.status === 'fulfilled') ok += 1
                else fail += 1
              })
            }

            message.success(`删除完成：成功 ${ok}，失败 ${fail}`)
            setSelectedRowKeys([])
            await reload()
          } catch (e: any) {
            message.error(e?.message || '批量删除失败')
          } finally {
            setLoading(false)
          }
        },
      })
    }




async function onBatchExport() {
  const ids = selectedRowKeys.map((x) => Number(x)).filter((x) => Number.isFinite(x))
  if (ids.length === 0) return

  setExcelBusy(true)
  try {
    const blob = await exportClientsExcelByIds(ids)
    saveBlob(blob, `客户信息_选中${ids.length}条.xlsx`)
    message.success('已导出选中客户')
  } catch (e: any) {
    message.error(e?.message || '导出失败')
  } finally {
    setExcelBusy(false)
  }
}


async function onBatchExportSelected() {
  const ids = selectedRowKeys.map((x) => Number(x)).filter((x) => !Number.isNaN(x))
  if (ids.length === 0) return

  setExcelBusy(true)
  try {
    const blob = await exportSelectedClientsExcel(ids)
    saveBlob(blob, `客户信息_选中${ids.length}条_${dayjs().format('YYYYMMDD_HHmm')}.xlsx`)
    message.success(`已导出选中客户：${ids.length} 条`)
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '导出失败')
  } finally {
    setExcelBusy(false)
  }
}



  async function onRestore(c: Client) {
    await restoreClient((c as any).id)
    message.success('已恢复')
    await reload()
  }

  async function openDetail(c: Client) {
  setDetailClient(c)
  setDrawerOpen(true)

  // notes
  setNotesLoading(true)
  try {
    const items = await fetchNotes((c as any).id)
    setNotes(items)
  } catch (e: any) {
    message.error(e?.message || '加载笔记失败')
  } finally {
    setNotesLoading(false)
  }

  // assets
  await reloadAssets((c as any).id)
}

  // Excel（占位）
function saveBlob(blob: Blob, filename: string) {
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  window.URL.revokeObjectURL(url)
}

async function onExcelTemplate() {
  setExcelBusy(true)
  try {
    const blob = await downloadClientsTemplate()
    saveBlob(blob, '客户导入模板.xlsx')
    message.success('已导出模板')
  } catch (e: any) {
    message.error(e?.message || '导出模板失败')
  } finally {
    setExcelBusy(false)
  }
}

async function onExcelExport() {
  setExcelBusy(true)
  try {
    const blob = await exportClientsExcel(includeDeleted)
    saveBlob(blob, '客户信息导出.xlsx')
    message.success('已导出')
  } catch (e: any) {
    message.error(e?.message || '导出失败')
  } finally {
    setExcelBusy(false)
  }
}

async function onExcelImport(file: File) {
  setExcelBusy(true)
  try {
    const res = await importClientsExcel(file)
    const errCount = res.errors?.length || 0
    message.success(`导入完成：新增 ${res.created}，跳过重复 ${res.skipped}，错误 ${errCount}`)
    if (errCount > 0) {
      Modal.info({
        title: '导入错误明细（部分行未导入）',
        width: 720,
        content: (
          <div style={{ maxHeight: 360, overflow: 'auto' }}>
            {res.errors.map((x: any, idx: number) => (
              <div key={idx} style={{ marginBottom: 8 }}>
                <b>第 {x.row} 行：</b>{x.reason}
              </div>
            ))}
          </div>
        ),
      })
    }
    await reload()
  } catch (e: any) {
    message.error(e?.response?.data?.detail || e?.message || '导入失败')
  } finally {
    setExcelBusy(false)
  }
}



  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={24}>
          <Card style={{ borderRadius: 14 }}>
            <Row gutter={[12, 12]} align="middle">
              <Col flex="auto">
                <Title level={4} style={{ margin: 0 }}>
                  客户管理-总数:
                  <Text type="secondary" style={{fontSize:20,color:'green'}}>
                     <b>{clients.length}</b>
                  </Text>
                </Title>
                <Text type="secondary">统一维护客户信息、状态与素材/笔记关联</Text>
              </Col>
              <Col>
                <Space wrap>
                  <Button icon={<ReloadOutlined />} onClick={reload} loading={loading}>
                    刷新
                  </Button>
                  <Button icon={<DownloadOutlined />} onClick={() => setExcelOpen(true)}>
                    EXCEL
                  </Button>

                  <Button
                      icon={<DeleteOutlined />}
                      onClick={openRecycleBin}
                    >
                      回收站
                  </Button>
                  <Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>
                    添加客户
                  </Button>
                </Space>
              </Col>
            </Row>

            <Row gutter={12} style={{ marginTop: 16 }}>
              <Col xs={24} md={8}>
                <Input
                  allowClear
                  placeholder="搜索：客户名称 / 小红书ID / 小红书名称 / 电话 / 微信 / 咸鱼"
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                />
              </Col>

              <Col xs={12} md={4}>
                <Select value={carModel} style={{ width: '100%' }} onChange={(v) => setCarModel(v)} options={carSelectOptions} />
              </Col>

              <Col xs={12} md={4}>
                <Select value={status} style={{ width: '100%' }} onChange={(v) => setStatus(v)} options={statusSelectOptions} />
              </Col>

              <Col xs={12} md={5}>
                <Tooltip title="一键清空筛选（回到全部）">
                  <Button
                    block
                    onClick={() => {
                      setCarModel('__ALL__')
                      setStatus('__ALL__')
                      setNoteStockFilter({})
                      setAssetFilter({})
                      setQ('')
                    }}
                  >
                    清空筛选
                  </Button>
                </Tooltip>
              </Col>
              <Row gutter={12} style={{ marginTop: 12 }}>
                  <Col xs={24} md={12}>
                    <Card size="small" style={{ borderRadius: 12 }}>
                      <Space wrap>
                        <Text strong>笔记库存</Text>

                        <Select
                          placeholder="类型"
                          style={{ width: 120 }}
                          value={noteStockFilter.field}
                          onChange={(v) => setNoteStockFilter((s) => ({ ...s, field: v }))}
                          options={[
                            { label: '图组文', value: 'note_image_group' },
                            { label: '视频文', value: 'note_video' },
                          ]}
                        />

                        <Select
                          placeholder="条件"
                          style={{ width: 90 }}
                          value={noteStockFilter.op}
                          onChange={(v) => setNoteStockFilter((s) => ({ ...s, op: v as any }))}
                          options={[
                            { label: '>', value: 'gt' },
                            { label: '<', value: 'lt' },
                            { label: '=', value: 'eq' },
                          ]}
                        />

                        <InputNumber
                          placeholder="数量"
                          min={0}
                          value={noteStockFilter.value}
                          onChange={(v) => setNoteStockFilter((s) => ({ ...s, value: v ?? undefined }))}
                        />

                        <Button
                          size="small"
                          onClick={() => setNoteStockFilter({})}
                          disabled={!noteStockFilter.field && !noteStockFilter.op && noteStockFilter.value === undefined}
                        >
                          清空
                        </Button>
                      </Space>
                    </Card>
                  </Col>

                  <Col xs={24} md={12}>
                    <Card size="small" style={{ borderRadius: 12 }}>
                      <Space wrap>
                        <Text strong>素材库存</Text>

                        <Select
                          placeholder="类型"
                          style={{ width: 120 }}
                          value={assetFilter.field}
                          onChange={(v) => setAssetFilter((s) => ({ ...s, field: v }))}
                          options={[
                            { label: '图片素材', value: 'image_assets_count' },
                            { label: '视频素材', value: 'video_assets_count' },
                          ]}
                        />

                        <Select
                          placeholder="条件"
                          style={{ width: 90 }}
                          value={assetFilter.op}
                          onChange={(v) => setAssetFilter((s) => ({ ...s, op: v as any }))}
                          options={[
                            { label: '>', value: 'gt' },
                            { label: '<', value: 'lt' },
                            { label: '=', value: 'eq' },
                          ]}
                        />

                        <InputNumber
                          placeholder="数量"
                          min={0}
                          value={assetFilter.value}
                          onChange={(v) => setAssetFilter((s) => ({ ...s, value: v ?? undefined }))}
                        />

                        <Button
                          size="small"
                          onClick={() => setAssetFilter({})}
                          disabled={!assetFilter.field && !assetFilter.op && assetFilter.value === undefined}
                        >
                          清空
                        </Button>
                      </Space>
                    </Card>
                  </Col>
                </Row>
            </Row>

          </Card>
        </Col>

        <Col span={24}>
          <Card style={{ borderRadius: 14 }}>
            <Table
              rowKey="id"
              loading={loading}
              columns={columns}
              dataSource={filtered}
              tableLayout="fixed"
              scroll={{ x: 1280 }}
              rowSelection={{
                selectedRowKeys,
                onChange: (keys) => setSelectedRowKeys(keys),
              }}
                pagination={{
                current: currentPage,
                pageSize,
                showSizeChanger: true,
                pageSizeOptions: [10, 12, 20, 50, 100],
                onChange: (page, size) => {
                setCurrentPage(page)
                setPageSize(size)
              },
            }}
            />
            <div style={{ marginTop: 8, display: 'flex', justifyContent: 'space-between' }}>
              <Text type="secondary">已选择 {selectedRowKeys.length} 条（批量操作预留）</Text>
              <Space>
                <Button onClick={onBatchExport} disabled={selectedRowKeys.length === 0} loading={excelBusy}>
                  批量导出（{selectedRowKeys.length}）
                </Button>

                <Button onClick={onBatchDelete} disabled={selectedRowKeys.length === 0} danger loading={loading}>
                  批量删除（{selectedRowKeys.length}）
                </Button>

              </Space>
            </div>
          </Card>
        </Col>
      </Row>

      {/* Create/Edit Modal */}
      <Modal
        open={modalOpen}
        title={editing ? '编辑客户' : '创建客户'}
        onCancel={() => setModalOpen(false)}
        onOk={onSubmit}
        okText="保存"
        cancelText="取消"
        width={900}
      >
        <Form layout="vertical" form={form}>
          <Row gutter={12}>
            <Col span={8}>
              <Form.Item name="name" label="姓名" rules={[{ required: true, message: '必填' }]}>
                <Input placeholder="如：张三" />
              </Form.Item>
            </Col>

            <Col span={8}>
              <Form.Item name="phone" label="电话" rules={[{ required: true, message: '必填' }]}>
                <Input placeholder="手机号" />
              </Form.Item>
            </Col>

            <Col span={8}>
              <Form.Item name="stage_status" label="阶段状态" rules={[{ required: true, message: '必选' }]}>
                <Select options={STAGE_STATUS_OPTIONS.map((x) => ({ value: x, label: x }))} />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={12}>
            <Col span={8}>
              <Form.Item name="car_model" label="车型" rules={[{ required: true, message: '必选' }]}>
                <Select options={CAR_OPTIONS.map((x) => ({ value: x, label: x }))} onChange={(v) => setCarModelVal(v)} />
              </Form.Item>
            </Col>

            <Col span={8}>
              <Form.Item
                name="car_model_custom"
                label="自定义车型名称"
                rules={carModelVal === '自定义' ? [{ required: true, message: '选择自定义后必须填写' }] : []}
              >
                <Input disabled={carModelVal !== '自定义'} placeholder="如：理想L6 Pro（自定义）" />
              </Form.Item>
            </Col>

            <Col span={8}>
              <Form.Item name="xhs_id" label="小红书ID" rules={[{ required: true, message: '必填' }]}>
                <Input inputMode="numeric" placeholder="整数ID" />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={12}>
            <Col span={8}>
              <Form.Item name="xhs_name" label="小红书名称" rules={[{ required: true, message: '必填' }]}>
                <Input placeholder="支持小红书昵称字符" />
              </Form.Item>
            </Col>

            <Col span={8}>
              <Form.Item name="wechat" label="微信">
                <Input placeholder="可选" />
              </Form.Item>
            </Col>

            <Col span={8}>
              <Form.Item name="xianyu" label="咸鱼">
                <Input placeholder="可选" />
              </Form.Item>
            </Col>
          </Row>

    {/* 地区：省/市（联动） */}
<Row gutter={12}>
  <Col span={12}>
    <Form.Item name="region_province" label="地区-省">
      <Select
        allowClear
        showSearch
        placeholder={Object.keys(pca).length ? '选择省（可只选省）' : '未加载地区数据（可先跳过）'}
        value={province}
        options={provinceOptions}
        filterOption={(input, option) => (option?.label as string)?.includes(input)}
        onChange={(v) => {
          if (!v) {
            setProvince(undefined)
            setCity(undefined)
            form.setFieldsValue({ region_province: undefined, region_city: undefined })
            return
          }

          setProvince(v)
          setCity(undefined)
          form.setFieldsValue({ region_province: v, region_city: undefined })

          const cities = pca[v] || []
          if (cities.length === 1) {
            setCity(cities[0])
            form.setFieldsValue({ region_city: cities[0] })
          }
        }}
      />
    </Form.Item>
  </Col>

  <Col span={12}>
    <Form.Item name="region_city" label="地区-市（可选）">
      <Select
        allowClear
        showSearch
        placeholder={!province ? '请先选择省' : '选择市（可不选）'}
        value={city}
        disabled={!province}
        options={cityOptions}
        filterOption={(input, option) => (option?.label as string)?.includes(input)}
        onChange={(v) => {
          if (!v) {
            setCity(undefined)
            form.setFieldsValue({ region_city: undefined })
            return
          }
          setCity(v)
          form.setFieldsValue({ region_city: v })
        }}
      />
    </Form.Item>
  </Col>
</Row>







          {/* ✅ 4. 目标：数字 + 勾选用全局（勾选后输入禁用） */}
          <Card size="small" style={{ borderRadius: 12, background: '#fafafa' }}>
            <Row gutter={12}>
              <Col span={8}>
                <Form.Item label="目标笔记（总目标）" style={{ marginBottom: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Form.Item name="target_total" noStyle>
                      <InputNumber
                        min={0}
                        style={{ width: 140 }}
                        disabled={Boolean(useGlobalTotal)}
                        placeholder="数字"
                      />
                    </Form.Item>
                    <Form.Item name="use_global_target_total" valuePropName="checked" noStyle>
                      <Checkbox>用全局</Checkbox>
                    </Form.Item>
                  </div>
                </Form.Item>
              </Col>

              <Col span={8}>
                <Form.Item label="达标笔记" style={{ marginBottom: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Form.Item name="target_reach" noStyle>
                      <InputNumber
                        min={0}
                        style={{ width: 140 }}
                        disabled={Boolean(useGlobalReach)}
                        placeholder="数字"
                      />
                    </Form.Item>
                    <Form.Item name="use_global_target_reach" valuePropName="checked" noStyle>
                      <Checkbox>用全局</Checkbox>
                    </Form.Item>
                  </div>
                </Form.Item>
              </Col>

              <Col span={8}>
                <Form.Item label="晋升笔记" style={{ marginBottom: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Form.Item name="target_promote" noStyle>
                      <InputNumber
                        min={0}
                        style={{ width: 140 }}
                        disabled={Boolean(useGlobalPromote)}
                        placeholder="数字"
                      />
                    </Form.Item>
                    <Form.Item name="use_global_target_promote" valuePropName="checked" noStyle>
                      <Checkbox>用全局</Checkbox>
                    </Form.Item>
                  </div>
                </Form.Item>
              </Col>
            </Row>

            <Text type="secondary">勾选“用全局”后输入禁用，保存时后端按全局设置覆盖。</Text>
          </Card>

          {/* 隐藏字段：素材数量提交给后端 */}
          <Form.Item name="video_assets_count" hidden>
            <Input />
          </Form.Item>
          <Form.Item name="image_assets_count" hidden>
            <Input />
          </Form.Item>
        </Form>
      </Modal>

      {/* Detail Drawer */}
      <Drawer
        open={drawerOpen}
        title={detailClient ? `${(detailClient as any).name}（${(detailClient as any).car_model}）` : '客户详情'}
        onClose={() => setDrawerOpen(false)}
        width={780}
      >
       {detailClient ? (
          <div>
            <Card size="small" style={{ borderRadius: 12 }}>
              <Row gutter={12}>
                <Col span={12}>
                  <Text type="secondary">电话：</Text>
                  <Text strong>{(detailClient as any).phone}</Text>
                </Col>
                <Col span={12}>
                  <Text type="secondary">状态：</Text>
                  <Tag color={statusColor(String((detailClient as any).stage_status || (detailClient as any).status || '')) as any}>
                    {(detailClient as any).stage_status || (detailClient as any).status || '-'}
                  </Tag>
                </Col>
              </Row>

              <Row gutter={12} style={{ marginTop: 8 }}>
                <Col span={12}>
                  <Text type="secondary">小红书：</Text>
                  <Text>
                    {(detailClient as any).xhs_id} / {(detailClient as any).xhs_name}
                  </Text>
                </Col>
                <Col span={12}>
                  <Text type="secondary">微信/咸鱼：</Text>
                  <Text>
                    {(detailClient as any).wechat || '-'} / {(detailClient as any).xianyu || '-'}
                  </Text>
                </Col>
              </Row>

              <Row gutter={12} style={{ marginTop: 8 }}>
                <Col span={12}>
                  <Text type="secondary">地区：</Text>
                  <Text>
                    {(detailClient as any).region_province || '-'}
                    {(detailClient as any).region_city ? ` / ${(detailClient as any).region_city}` : ''}
                  </Text>
                </Col>
                <Col span={12}>
                  <Text type="secondary">素材统计：</Text>
                  <Text>
                    图片 {(detailClient as any).image_assets_count ?? 0} / 视频 {(detailClient as any).video_assets_count ?? 0}
                  </Text>
                </Col>
              </Row>
            </Card>

            <Divider style={{ margin: '12px 0' }} />

            <Tabs
              activeKey={activeDetailTab}
              onChange={(k) => setActiveDetailTab(k as any)}
              items={[
                {
                  key: 'assets',
                  label: `基础素材（${assets.length}）`,
                  children: (
                    <div>
                      <Row gutter={[12, 12]} align="middle" style={{ marginBottom: 12 }}>
                        <Col flex="auto">
                          <Text type="secondary">
                            图片 {imageAssets.length} / 视频 {videoAssets.length}
                          </Text>
                        </Col>
                        <Col>
                          <Space>
                            <Button
                              icon={<ReloadOutlined />}
                              onClick={() => reloadAssets((detailClient as any).id)}
                              loading={assetsLoading}
                            >
                              刷新
                            </Button>
                          </Space>
                        </Col>
                      </Row>

                      {/* 上传区：支持拖拽/多选 */}
                        <Upload.Dragger
                          multiple
                          showUploadList={false}
                          accept="image/*,video/*"
                          disabled={assetsUploading}
                          beforeUpload={() => false}
                          fileList={draggerList}
                          onChange={async (info) => {
                            // 受控：同步 antd 内部 fileList
                            setDraggerList(info.fileList)

                            const rawFiles = (info.fileList || [])
                              .map((x) => x.originFileObj)
                              .filter(Boolean) as File[]
                            if (!rawFiles.length) return

                            // ✅ 同步门禁：避免 onChange 多次触发重复上传
                            if (uploadingLockRef.current) return
                            uploadingLockRef.current = true

                            try {
                              // 已有文件名（服务器端现有素材）
                              const exists = new Set((assets || []).map((a) => a.orig_name).filter(Boolean) as string[])
                              // 本次选择内部也要防同名
                              const selectedNameSeen = new Set<string>()

                              const finalFiles: File[] = []

                              for (const f of rawFiles) {
                                const alreadyInThisBatch = selectedNameSeen.has(f.name)
                                const alreadyOnServer = exists.has(f.name)

                                if (!alreadyInThisBatch && !alreadyOnServer) {
                                  finalFiles.push(f)
                                  selectedNameSeen.add(f.name)
                                  exists.add(f.name)
                                  continue
                                }

                                // 重复 → 询问
                                const action = await confirmDuplicate(f.name)
                                if (action === 'skip') continue

                                const newName = makeNextName(f.name, exists)
                                const nf = renameFile(f, newName)
                                finalFiles.push(nf)
                                selectedNameSeen.add(newName)
                                exists.add(newName)
                              }

                              if (!finalFiles.length) {
                                message.info('没有需要上传的文件（重复文件已跳过）')
                                setDraggerList([])
                                return
                              }

                              await handleUploadAssets((detailClient as any).id, finalFiles)
                              // 上传完清空，下一次不会带历史
                              setDraggerList([])
                            } finally {
                              uploadingLockRef.current = false
                            }
                          }}
                        >
                          <p className="ant-upload-drag-icon">
                            <InboxOutlined />
                          </p>
                          <p className="ant-upload-text">拖拽图片/视频到这里，或点击选择文件</p>
                          <p className="ant-upload-hint">支持多文件上传；如遇同名将提示处理</p>
                        </Upload.Dragger>


                      <Divider />

                      {assetsLoading ? (
                        <div style={{ padding: 16, textAlign: 'center' }}>
                          <Spin />
                        </div>
                      ) : assets.length === 0 ? (
                        <Text type="secondary">暂无基础素材。你可以在这里上传客户的图片/视频。</Text>
                      ) : (
                        <div style={{ display: 'grid', gap: 14 }}>
                          {/* 图片区 */}
                          <Card
                              size="small"
                              title={
                                <Space>
                                  图片（{imageAssets.length}）
                                  <Text type="secondary">已选 {selectedImageIds.length}</Text>
                                </Space>
                              }
                              extra={
                                <Space>
                                  <Button
                                    size="small"
                                    onClick={() => {
                                      const allIds = imageAssets.map((a) => a.id)
                                      const allSelected = selectedImageIds.length === allIds.length && allIds.length > 0
                                      setSelectedImageIds(allSelected ? [] : allIds)
                                    }}
                                    disabled={imageAssets.length === 0}
                                  >
                                    {selectedImageIds.length === imageAssets.length && imageAssets.length > 0 ? '取消全选' : '全选'}
                                  </Button>

                                  <Button
                                    size="small"
                                    danger
                                    disabled={selectedImageIds.length === 0}
                                    onClick={() => handleBatchDeleteAssets((detailClient as any).id, selectedImageIds)}
                                  >
                                    批量删除
                                  </Button>
                                </Space>
                              }
                              style={{ borderRadius: 12 }}
                            >
                            {imageAssets.length === 0 ? (
                              <Text type="secondary">暂无图片</Text>
                            ) : (
                              <Image.PreviewGroup>
                                <div
                                  style={{
                                    display: 'grid',
                                    gridTemplateColumns: 'repeat(4, minmax(0, 1fr))',
                                    gap: 10,
                                  }}
                                >




                                {imageAssets.map((a) => {
                                          const checked = selectedImageIds.includes(a.id)
                                          return (
                                            <div key={a.id} style={{ position: 'relative' }}>
                                              {/* ✅ 勾选 */}
                                              <Checkbox
                                                checked={checked}
                                                onChange={(e) => {
                                                  const on = e.target.checked
                                                  setSelectedImageIds((prev) => (on ? Array.from(new Set([...prev, a.id])) : prev.filter((x) => x !== a.id)))
                                                }}
                                                style={{ position: 'absolute', top: 8, left: 8, zIndex: 2, background: 'rgba(255,255,255,0.9)', padding: '2px 6px', borderRadius: 8 }}
                                              />

                                              <Image
                                                src={a.url || `/api/assets/file/${a.id}`}
                                                style={{ width: '100%', height: 110, objectFit: 'cover', borderRadius: 10 }}
                                              />

                                              <div style={{ marginTop: 6, fontSize: 12, color: '#6b7280' }} title={a.orig_name}>
                                                {a.orig_name}
                                              </div>

                                              {/* 单个删除保留（可选） */}
                                              <div style={{ marginTop: 6 }}>
                                                <Popconfirm
                                                  title="确认删除这个素材？"
                                                  okText="删除"
                                                  cancelText="取消"
                                                  okButtonProps={{ danger: true }}
                                                  onConfirm={() => handleDeleteAsset((detailClient as any).id, a.id)}
                                                >
                                                  <Button size="small" danger icon={<DeleteOutlined />}>
                                                    删除
                                                  </Button>
                                                </Popconfirm>
                                              </div>
                                            </div>
                                          )
                                        })}
                                </div>
                              </Image.PreviewGroup>
                            )}
                          </Card>

                          {/* 视频区 */}
                            <Card
                              size="small"
                              title={
                                <Space>
                                  视频（{videoAssets.length}）
                                  <Text type="secondary">已选 {selectedVideoIds.length}</Text>
                                </Space>
                              }
                              extra={
                                <Space>
                                  <Button
                                    size="small"
                                    onClick={() => {
                                      const allIds = videoAssets.map((a) => a.id)
                                      const allSelected = selectedVideoIds.length === allIds.length && allIds.length > 0
                                      setSelectedVideoIds(allSelected ? [] : allIds)
                                    }}
                                    disabled={videoAssets.length === 0}
                                  >
                                    {selectedVideoIds.length === videoAssets.length && videoAssets.length > 0 ? '取消全选' : '全选'}
                                  </Button>

                                  <Button
                                    size="small"
                                    danger
                                    disabled={selectedVideoIds.length === 0}
                                    onClick={() => handleBatchDeleteAssets((detailClient as any).id, selectedVideoIds)}
                                  >
                                    批量删除
                                  </Button>
                                </Space>
                              }
                              style={{ borderRadius: 12 }}
                            >

                            {videoAssets.length === 0 ? (
                              <Text type="secondary">暂无视频</Text>
                            ) : (
                              <List
                          dataSource={videoAssets}
                          renderItem={(a) => {
                            const checked = selectedVideoIds.includes(a.id)
                            return (
                              <List.Item
                                        actions={[
                                          <Popconfirm
                                            key="del"
                                            title="确认删除这个视频素材？"
                                            okText="删除"
                                            cancelText="取消"
                                            okButtonProps={{ danger: true }}
                                            onConfirm={() => handleDeleteAsset((detailClient as any).id, a.id)}
                                          >
                                            <Button size="small" danger icon={<DeleteOutlined />}>
                                              删除
                                            </Button>
                                          </Popconfirm>,
                                        ]}
                                      >
                                        <div style={{ display: 'flex', gap: 10, width: '100%' }}>
                                          <Checkbox
                                            checked={checked}
                                            onChange={(e) => {
                                              const on = e.target.checked
                                              setSelectedVideoIds((prev) => (on ? Array.from(new Set([...prev, a.id])) : prev.filter((x) => x !== a.id)))
                                            }}
                                            style={{ marginTop: 6 }}
                                          />

                                          <div style={{ flex: 1 }}>
                                            <div style={{ fontWeight: 600 }}>{a.orig_name}</div>
                                            <div style={{ marginTop: 8 }}>
                                              <video
                                                controls
                                                src={a.url || `/api/assets/file/${a.id}`}
                                                style={{ width: '100%', maxHeight: 260, borderRadius: 12 }}
                                              />
                                            </div>
                                          </div>
                                        </div>
                                      </List.Item>
                                    )
                                  }}
                                />
                            )}
                          </Card>
                        </div>
                      )}
                    </div>
                  ),
                },
                {
                  key: 'notes',
                  label: `笔记预览（${notes.length}）`,
                  children: (
                    <Card
                      size="small"
                      title="笔记预览（数据库 notes 表）"
                      style={{ borderRadius: 12 }}
                      extra={<Text type="secondary">共 {notes.length} 条</Text>}
                      loading={notesLoading}
                    >
                      {notes.length === 0 ? (
                        <Text type="secondary">暂无笔记。后续生成器对接后会自动入库。</Text>
                      ) : (
                        <div style={{ display: 'grid', gap: 10 }}>
                          {notes.map((n: any) => (
                            <Card key={n.id} size="small" style={{ borderRadius: 12 }}>
                              <Space direction="vertical" style={{ width: '100%' }} size={4}>
                                <Space wrap>
                                  <Tag>{n.note_type}</Tag>
                                  <Text strong>{n.title}</Text>
                                </Space>
                                <Text type="secondary">素材：{n.media_names}</Text>
                                <div style={{ whiteSpace: 'pre-wrap', background: '#f8fafc', padding: 10, borderRadius: 10, fontSize: 13 }}>
                                  {n.content}
                                </div>
                              </Space>
                            </Card>
                          ))}
                        </div>
                      )}
                    </Card>
                  ),
                },
              ]}
            />
          </div>
        ) : null}
      </Drawer>


      <Modal
          open={uploadModalOpen}
          title={detailClient ? `上传基础素材：${(detailClient as any).name}` : '上传基础素材'}
          onCancel={() => {
            setUploadModalOpen(false)
            setUploadModalFileList([])
          }}
          footer={null}
          width={720}
          destroyOnClose
        >
          {!detailClient ? (
            <Text type="secondary">未选中客户</Text>
          ) : (
            <Upload.Dragger
              multiple
              showUploadList={false}
              accept="image/*,video/*"
              beforeUpload={() => false}
              fileList={uploadModalFileList}
              onChange={async (info) => {
                setUploadModalFileList(info.fileList)

                const rawFiles = (info.fileList || [])
                  .map((x) => x.originFileObj)
                  .filter(Boolean) as File[]
                if (!rawFiles.length) return

                // ✅ 门禁（你已有 uploadingLockRef 的正确写法：放组件内）
                if (uploadingLockRef.current) return
                uploadingLockRef.current = true

                try {
                  // 服务器已存在素材名（用当前 assets）
                  const exists = new Set((assets || []).map((a) => a.orig_name).filter(Boolean) as string[])

                  // 复用你之前的去重询问+自动改名逻辑（如果你还没抽函数，就直接复制同一段）
                  const selectedNameSeen = new Set<string>()
                  const finalFiles: File[] = []

                  for (const f of rawFiles) {
                    const alreadyInThisBatch = selectedNameSeen.has(f.name)
                    const alreadyOnServer = exists.has(f.name)

                    if (!alreadyInThisBatch && !alreadyOnServer) {
                      finalFiles.push(f)
                      selectedNameSeen.add(f.name)
                      exists.add(f.name)
                      continue
                    }

                    const action = await confirmDuplicate(f.name)
                    if (action === 'skip') continue

                    const newName = makeNextName(f.name, exists)
                    const nf = renameFile(f, newName)
                    finalFiles.push(nf)
                    selectedNameSeen.add(newName)
                    exists.add(newName)
                  }

                  if (!finalFiles.length) {
                    message.info('没有需要上传的文件（重复文件已跳过）')
                    setUploadModalFileList([])
                    return
                  }

                  await handleUploadAssets((detailClient as any).id, finalFiles)

                  // 上传完清空 fileList，避免历史夹带
                  setUploadModalFileList([])

                  // 你想的话：上传成功后自动关闭弹窗
                  // setUploadModalOpen(false)
                } finally {
                  uploadingLockRef.current = false
                }
              }}
            >
              <p className="ant-upload-drag-icon"><InboxOutlined /></p>
              <p className="ant-upload-text">拖拽图片/视频到这里，或点击选择文件</p>
              <p className="ant-upload-hint">支持多文件上传；同名会提示处理</p>
            </Upload.Dragger>
          )}
        </Modal>
       <Modal
          open={recycleOpen}
          title="回收站（已删除客户）"
          onCancel={() => setRecycleOpen(false)}
          footer={null}
          width={980}
          destroyOnClose
        >
          <Space style={{ marginBottom: 12 }}>
            <Button icon={<ReloadOutlined />} loading={recycleLoading} onClick={loadRecycleBin}>
              刷新
            </Button>
            <Typography.Text type="secondary">恢复会回到客户列表；删除为永久删除并清理素材</Typography.Text>
          </Space>

          <Table
            rowKey="id"
            loading={recycleLoading}
            dataSource={deletedClients}
            pagination={{ pageSize: 10 }}
            columns={[
              { title: '姓名', dataIndex: 'name', key: 'name', width: 140 },
              { title: '小红书', key: 'xhs', render: (_: any, r: any) => `${r.xhs_id || '-'} / ${r.xhs_name || '-'}` },
              { title: '车型', dataIndex: 'car_model', key: 'car_model', width: 140 },
              {
                title: '素材',
                key: 'assets',
                width: 160,
                render: (_: any, r: any) => (
                  <span>图 {Number(r.image_assets_count ?? 0)} / 视 {Number(r.video_assets_count ?? 0)}</span>
                ),
              },
              {
                title: '删除时间',
                key: 'deleted_at',
                width: 180,
                render: (_: any, r: any) => r.deleted_at ? dayjs(r.deleted_at).format('YYYY-MM-DD HH:mm') : '-',
              },
              {
                title: '操作',
                key: 'action',
                width: 240,
                fixed: 'right',
                render: (_: any, r: any) => (
                  <Space>
                    <Button icon={<RollbackOutlined />} onClick={() => onRestoreFromRecycle(r)}>
                      恢复
                    </Button>

                    <Popconfirm
                      title="彻底删除该客户？"
                      description="将永久删除客户以及该客户的全部素材文件，无法恢复。"
                      okText="彻底删除"
                      cancelText="取消"
                      okButtonProps={{ danger: true }}
                      onConfirm={() => onHardDeleteFromRecycle(r)}
                    >
                      <Button danger icon={<DeleteOutlined />}>
                        删除
                      </Button>
                    </Popconfirm>
                  </Space>
                ),
              },
            ]}
          />
        </Modal>

      {/* Excel Modal（占位可用，不白屏） */}
      <Modal open={excelOpen} title="EXCEL" onCancel={() => setExcelOpen(false)} footer={null} width={520}>
        <Space direction="vertical" style={{ width: '100%' }} size={12}>
          <Button block icon={<DownloadOutlined />} loading={excelBusy} onClick={onExcelTemplate}>
            导出 Excel 模版（占位）
          </Button>

          <Button block icon={<DownloadOutlined />} loading={excelBusy} onClick={onExcelExport}>
            导出当前客户 EXCEL（占位）
          </Button>

       <div style={{ border: '1px dashed #e5e7eb', borderRadius: 12, padding: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
            <Text>导入 Excel（按模板字段批量创建客户）</Text>

            {/* ✅ 真正的文件选择 input */}
            <input
              ref={importInputRef}
              type="file"
              accept=".xlsx"
              style={{ display: 'none' }}
              onChange={async (e) => {
                const f = e.target.files?.[0]
                if (!f) return
                await onExcelImport(f)
                e.currentTarget.value = '' // 允许重复选择同一个文件也触发 onChange
              }}
            />

            {/* ✅ 点击按钮手动触发 input.click() */}
            <Button
              icon={<UploadOutlined />}
              loading={excelBusy}
              onClick={() => importInputRef.current?.click()}
            >
              选择文件
            </Button>
          </div>

          <div style={{ marginTop: 8 }}>
            <Text type="secondary">重复客户将跳过（后端实现去重逻辑）。</Text>
          </div>
        </div>
        </Space>
      </Modal>
    </div>
  )
}

