// api.js - Funções de integração Frontend/Backend (Flask)

const API_BASE_URL = '/api';

class ApiService {
  constructor() {
    this.token = localStorage.getItem('jwt_token');
  }

  setToken(token) {
    this.token = token;
    if (token) {
      localStorage.setItem('jwt_token', token);
    } else {
      localStorage.removeItem('jwt_token');
    }
  }

  getHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }
    return headers;
  }

  async request(endpoint, options = {}) {
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers: {
          ...this.getHeaders(),
          ...options.headers,
        },
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        if (response.status === 401) {
          if (endpoint !== '/auth/login' && endpoint !== '/auth/register') {
            this.setToken(null);
            if (typeof showPage === 'function') {
              showPage('page-landing');
            }
          }
        }
        const errorMsg = data.error
          ? (typeof data.error === 'object' ? Object.values(data.error).flat().join(', ') : data.error)
          : (data.msg || data.message || 'Erro na requisição');
        throw new Error(errorMsg);
      }

      return data;
    } catch (error) {
      console.error(`Erro em ${endpoint}:`, error);
      throw error;
    }
  }

  // --- Auth ---
  async login(email, password) {
    const data = await this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password })
    });
    this.setToken(data.access_token);
    return data;
  }

  async register(userData) {
    return await this.request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData)
    });
  }

  async me() {
    return await this.request('/auth/me');
  }

  async forgotPassword(email, identifier = null) {
    return await this.request('/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email, identifier })
    });
  }

  async resetPassword({ email, new_password, identifier = null, reset_token = null }) {
    return await this.request('/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ email, new_password, identifier, reset_token })
    });
  }

  // --- Estágios ---
  async getInternships(params = {}) {
    const query = new URLSearchParams(params).toString();
    const endpoint = '/internships' + (query ? `?${query}` : '');
    return await this.request(endpoint);
  }

  async getPendingInternships() {
    return await this.request('/internships/pending');
  }

  async createInternship(internshipData) {
    return await this.request('/internships', {
      method: 'POST',
      body: JSON.stringify(internshipData)
    });
  }

  async approveInternship(internshipId, notes = '', asRole = null) {
    const payload = { notes };
    if (asRole) payload['as'] = asRole;
    return await this.request(`/internships/${internshipId}/approve`, {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async rejectInternship(internshipId, notes = '') {
    return await this.request(`/internships/${internshipId}/reject`, {
      method: 'POST',
      body: JSON.stringify({ notes })
    });
  }

  // --- Empresas e Instituições ---
  async getCompanies(params = {}) {
    const query = new URLSearchParams(params).toString();
    const endpoint = '/companies' + (query ? `?${query}` : '');
    return await this.request(endpoint);
  }

  async getInstitutions() {
    return await this.request('/institutions');
  }


  // --- Relatórios ---
  async getReports(params = {}) {
    const query = new URLSearchParams(params).toString();
    const endpoint = '/reports' + (query ? `?${query}` : '');
    return await this.request(endpoint);
  }

  async getReport(reportId) {
    return await this.request(`/reports/${reportId}`);
  }

  async createReport(reportData) {
    return await this.request('/reports', {
      method: 'POST',
      body: JSON.stringify(reportData)
    });
  }

  async updateReport(reportId, reportData) {
    return await this.request(`/reports/${reportId}`, {
      method: 'PATCH',
      body: JSON.stringify(reportData)
    });
  }

  async submitReport(reportId, extraData = {}) {
    return await this.request(`/reports/${reportId}/submit`, {
      method: 'POST',
      body: JSON.stringify(extraData)
    });
  }

  async approveReport(reportId, notes = '', extraData = {}) {
    return await this.request(`/reports/${reportId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ notes, ...extraData })
    });
  }

  async rejectReport(reportId, notes = '') {
    return await this.request(`/reports/${reportId}/reject`, {
      method: 'POST',
      body: JSON.stringify({ notes })
    });
  }

  async downloadReportPdf(reportId, filename = 'relatorio.pdf') {
    const response = await fetch(`${API_BASE_URL}/reports/${reportId}/pdf`, {
      headers: this.getHeaders()
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.error || 'Erro ao fazer download do PDF.');
    }
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => window.URL.revokeObjectURL(url), 1000);
  }

  async getReportPdfBlob(reportId) {
    const response = await fetch(`${API_BASE_URL}/reports/${reportId}/pdf?view=inline`, {
      headers: this.getHeaders()
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.error || 'Erro ao carregar visualização do PDF.');
    }
    return await response.blob();
  }

  async previewDraftReportBlob(payload) {
    const response = await fetch(`${API_BASE_URL}/reports/preview-draft`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify(payload)
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.error || 'Erro ao gerar prévia do relatório.');
    }
    return await response.blob();
  }

  // --- Assinaturas ---
  async signDocument(reportId) {
    return await this.request(`/signatures/report/${reportId}/sign`, {
      method: 'POST'
    });
  }
}

const api = new ApiService();
