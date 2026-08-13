const BASE_URL = import.meta.env.VITE_API_URL || 'https://contexttra-backend.onrender.com'

async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, options)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || 'Something went wrong. Please try again.')
  return data
}

export function uploadDocument(file) {
  const body = new FormData(); body.append('file', file)
  return request('/api/documents/upload', { method: 'POST', body })
}
export const generateSummary = id => request(`/api/documents/${id}/summary`, { method: 'POST' })
export const askQuestion = (id, question) => request(`/api/documents/${id}/query`, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question}) })
