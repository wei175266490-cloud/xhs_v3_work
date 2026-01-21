import React from 'react'
import { Layout, Menu } from 'antd'
import { TeamOutlined, AppstoreOutlined, FileTextOutlined } from '@ant-design/icons'
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom'
import CustomerListPage from './pages/CustomerListPage'

const { Sider, Content } = Layout

const items = [
  { key: '/customers', icon: <TeamOutlined />, label: '客户管理' },
  { key: '/generator', icon: <AppstoreOutlined />, label: '生成器(对接中)' },
  { key: '/notes', icon: <FileTextOutlined />, label: '笔记库(对接中)' },
]

export default function App() {
  const nav = useNavigate()
  const loc = useLocation()

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider theme="dark" width={220} style={{ background: '#101828' }}>
        <div style={{ height: 56, display: 'flex', alignItems: 'center', padding: '0 16px', color: '#fff', fontWeight: 700 }}>
          小红书矩阵后台
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[loc.pathname]}
          items={items}
          onClick={({ key }) => nav(key)}
          style={{ background: '#101828' }}
        />
      </Sider>
      <Layout>
        <Content style={{ padding: 20, background: '#f6f7fb' }}>
          <Routes>
            <Route path="/" element={<CustomerListPage />} />
            <Route path="/customers" element={<CustomerListPage />} />
            <Route path="*" element={<CustomerListPage />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}
