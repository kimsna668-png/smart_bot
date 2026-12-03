const BASE = import.meta.env.VITE_API_URL || ''
const APP_BASE = (import.meta.env.BASE_URL || '/').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

function token() {
  return localStorage.getItem('smartshop_token')
}

async function request(path, { method = 'GET', body, form } = {}) {
  const headers = {}
  const t = token()
  if (t) headers.Authorization = `Bearer ${t}`
  if (body && !form) headers['Content-Type'] = 'application/json'

  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: form ? body : body ? JSON.stringify(body) : undefined,
  })

  if (res.status === 401) {
    localStorage.removeItem('smartshop_token')
    localStorage.removeItem('smartshop_admin')
    if (!window.location.pathname.startsWith(`${APP_BASE}/login`)) window.location.href = `${APP_BASE}/login`
    throw new ApiError('Session expired', 401)
  }

  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = typeof data.detail === 'string' ? data.detail : 'Request failed'
    throw new ApiError(detail, res.status)
  }
  return data
}

export const api = {
  get: (p) => request(p),
  post: (p, body) => request(p, { method: 'POST', body }),
  patch: (p, body) => request(p, { method: 'PATCH', body }),
  put: (p, body) => request(p, { method: 'PUT', body }),
  del: (p) => request(p, { method: 'DELETE' }),
  upload: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('/api/admin/uploads', { method: 'POST', body: fd, form: true })
  },
  download: async (path, filename) => {
    const res = await fetch(`${BASE}${path}`, {
      headers: { Authorization: `Bearer ${token()}` },
    })
    if (!res.ok) throw new ApiError('Download failed', res.status)
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  },
}

export const money = (v) => `$${Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
export const dateTime = (v) =>
  v ? new Date(v).toLocaleString('en-GB', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—'
export const dateOnly = (v) => (v ? new Date(v).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }) : '—')
