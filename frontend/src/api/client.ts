import type { HistoryItem, AppSettings, VoiceToSignResult } from '../types'

const API_BASE = '/api/v1'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(error.detail || error.message || 'Request failed')
  }
  return res.json()
}

async function parseApiError(res: Response, fallback: string): Promise<string> {
  const err = await res.json().catch(() => ({ detail: res.statusText }))
  const detail = err.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join(', ') || fallback
  return fallback
}

export const api = {
  health: () => request<{ status: string }>('/health'),

  generateSentence: (words: string[], language: string) =>
    request<{ raw_input: string; generated_sentence: string }>('/sentences/generate', {
      method: 'POST',
      body: JSON.stringify({ words, language }),
    }),

  translate: (text: string, targetLanguage: string) =>
    request<{ translated: string }>('/translate', {
      method: 'POST',
      body: JSON.stringify({ text, source_language: 'en', target_language: targetLanguage }),
    }),

  speak: async (text: string, language: string, engine = 'gtts') => {
    const res = await fetch(`${API_BASE}/tts/speak`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language, engine }),
    })
    if (!res.ok) {
      const detail = await res.text().catch(() => res.statusText)
      throw new Error(detail || 'TTS failed')
    }
    const buffer = await res.arrayBuffer()
    return new Blob([buffer], { type: 'audio/mpeg' })
  },

  getHistory: (page = 1, limit = 20) =>
    request<{ items: HistoryItem[]; total: number }>(`/history?page=${page}&limit=${limit}`),

  saveHistory: (data: {
    detected_words: string[]
    generated_sentence: string
    translated_sentence?: string
    language: string
  }) =>
    request<HistoryItem>('/history', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  exportPdf: () => `${API_BASE}/history/export/pdf`,

  getSettings: () => request<AppSettings>('/settings'),

  updateSettings: (settings: AppSettings) =>
    request<AppSettings>('/settings', {
      method: 'PUT',
      body: JSON.stringify(settings),
    }),

  voiceToSign: (text: string, sourceLanguage: string) =>
    request<VoiceToSignResult>('/voice-to-sign/convert', {
      method: 'POST',
      body: JSON.stringify({ text, source_language: sourceLanguage }),
    }),

  detectImage: async (file: File, sessionId: string) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('session_id', sessionId)
    const res = await fetch(`${API_BASE}/detect/image`, { method: 'POST', body: formData })
    if (!res.ok) {
      throw new Error(await parseApiError(res, 'Image detection failed'))
    }
    return res.json()
  },

  detectVideo: async (file: File, sessionId: string, language: string) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('session_id', sessionId)
    formData.append('language', language)
    const res = await fetch(`${API_BASE}/detect/video`, { method: 'POST', body: formData })
    if (!res.ok) {
      throw new Error(await parseApiError(res, 'Video upload failed'))
    }
    return res.json() as Promise<{ job_id: string; status: string }>
  },

  getVideoJob: (jobId: string) =>
    request<{
      job_id: string
      status: string
      detected_words?: string[]
      sentence?: string
      translated?: string
      error_message?: string
      frames_processed?: number
    }>(`/detect/video/${jobId}`),
}
