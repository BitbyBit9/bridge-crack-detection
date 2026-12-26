export const BACKEND_ORIGIN = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
const API_BASE = `${BACKEND_ORIGIN}/api`;

export function toBackendUrl(path: string): string {
  if (!path) return path;
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('data:')) return path;
  return `${BACKEND_ORIGIN}${path.startsWith('/') ? '' : '/'}${path}`;
}

export function getWebSocketUrl(path: string): string {
  if (BACKEND_ORIGIN) {
    const wsOrigin = BACKEND_ORIGIN.replace(/^http/, 'ws');
    return `${wsOrigin}${path}`;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}${path}`;
}

function getAuthHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const token = localStorage.getItem('token');
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

async function handleResponse(res: Response) {
  if (res.status === 401) {
    localStorage.removeItem('token');
    window.dispatchEvent(new Event('auth:unauthorized'));
    throw new Error('Session expired or unauthorized. Please log in.');
  }
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (errData?.detail) msg = errData.detail;
    } catch {
      // ignore non-json error
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  // Auth
  async login(email: string, password: string) {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    return handleResponse(res);
  },

  async register(email: string, password: string, full_name: string, role = 'engineer') {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, full_name, role }),
    });
    return handleResponse(res);
  },

  async getMe(token?: string) {
    const headers: Record<string, string> = token
      ? { Authorization: `Bearer ${token}` }
      : getAuthHeaders();
    const res = await fetch(`${API_BASE}/auth/me`, { headers });
    return handleResponse(res);
  },

  // Bridges
  async getBridges(search?: string, bridge_type?: string, material?: string) {
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (bridge_type) params.append('bridge_type', bridge_type);
    if (material) params.append('material', material);
    const res = await fetch(`${API_BASE}/bridges?${params.toString()}`, {
      headers: getAuthHeaders(),
    });
    return handleResponse(res);
  },

  async getBridge(id: number) {
    const res = await fetch(`${API_BASE}/bridges/${id}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  async createBridge(data: any) {
    const res = await fetch(`${API_BASE}/bridges`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },

  async updateBridge(id: number, data: any) {
    const res = await fetch(`${API_BASE}/bridges/${id}`, {
      method: 'PUT',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },

  async deleteBridge(id: number) {
    const res = await fetch(`${API_BASE}/bridges/${id}`, {
      method: 'DELETE',
      headers: getAuthHeaders(),
    });
    return handleResponse(res);
  },

  async getBridgeHistory(id: number) {
    const res = await fetch(`${API_BASE}/bridges/${id}/history`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Inspections
  async getInspections(bridge_id?: number, severity?: string) {
    const params = new URLSearchParams();
    if (bridge_id) params.append('bridge_id', bridge_id.toString());
    if (severity) params.append('severity', severity);
    const res = await fetch(`${API_BASE}/inspections?${params.toString()}`, {
      headers: getAuthHeaders(),
    });
    return handleResponse(res);
  },

  async getInspection(id: number) {
    const res = await fetch(`${API_BASE}/inspections/${id}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  async createInspection(data: any) {
    const res = await fetch(`${API_BASE}/inspections`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },

  async overrideSeverity(id: number, category: string, notes: string, reviewer: string) {
    const res = await fetch(`${API_BASE}/inspections/severity/${id}/override`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ category, engineer_notes: notes, reviewer_name: reviewer }),
    });
    return handleResponse(res);
  },

  async getInspectionComparison(id: number, otherId?: number) {
    const q = otherId ? `?other_id=${otherId}` : '';
    const res = await fetch(`${API_BASE}/inspections/${id}/comparison${q}`, {
      headers: getAuthHeaders(),
    });
    return handleResponse(res);
  },

  // Computer Vision Detection & Segmentation
  async detectImage(formData: FormData) {
    const res = await fetch(`${API_BASE}/detection/image`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    return handleResponse(res);
  },

  async segmentImage(formData: FormData) {
    const res = await fetch(`${API_BASE}/segmentation/image`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    return handleResponse(res);
  },

  async detectVideo(formData: FormData) {
    const res = await fetch(`${API_BASE}/detection/video`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    return handleResponse(res);
  },

  // Reports
  async getReports() {
    const res = await fetch(`${API_BASE}/reports`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  async generateReport(inspection_id: number, title?: string) {
    const res = await fetch(`${API_BASE}/reports/generate`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ inspection_id, title }),
    });
    return handleResponse(res);
  },

  async regenerateReport(id: number) {
    const res = await fetch(`${API_BASE}/reports/${id}/regenerate`, {
      method: 'POST',
      headers: getAuthHeaders(),
    });
    return handleResponse(res);
  },

  async downloadReportPdf(id: number, filename: string) {
    const res = await fetch(`${API_BASE}/reports/${id}/pdf`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error('Failed to download PDF report');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename.endsWith('.pdf') ? filename : `${filename}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  getReportHtmlUrl(id: number) {
    const token = localStorage.getItem('token') || '';
    return `${API_BASE}/reports/${id}/html?token=${encodeURIComponent(token)}`;
  },

  // AI Chat & RAG
  async sendChatMessage(content: string, session_id?: number, bridge_id?: number) {
    const res = await fetch(`${API_BASE}/chat`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ content, session_id, bridge_id }),
    });
    return handleResponse(res);
  },

  async getChatHistory(session_id?: number) {
    const url = session_id ? `${API_BASE}/chat/history?session_id=${session_id}` : `${API_BASE}/chat/history`;
    const res = await fetch(url, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Model Metrics & Runtime Config
  async getModelStatus() {
    const res = await fetch(`${API_BASE}/model/status`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  async getModelMetrics() {
    const res = await fetch(`${API_BASE}/model/metrics`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  async getRuntimeConfig() {
    const res = await fetch(`${API_BASE}/model/config`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  async updateRuntimeConfig(data: any) {
    const res = await fetch(`${API_BASE}/model/config`, {
      method: 'PUT',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },
};
