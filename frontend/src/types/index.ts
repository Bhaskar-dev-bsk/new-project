export interface HistoryItem {
  id: string
  timestamp: string
  detected_words: string[]
  raw_sequence: string
  generated_sentence: string
  translated_sentence?: string
  language: string
  audio_url?: string
}

export interface AppSettings {
  default_language: string
  tts_engine: string
  offline_mode: boolean
  emergency_mode_enabled: boolean
}

export type Language = 'en' | 'hi' | 'kn' | 'ml'

export type AppMode = 'sign-to-speech' | 'voice-to-sign'

export interface SignGloss {
  gloss: string
  type: 'word' | 'letter'
  description: string
}

export interface VoiceToSignResult {
  transcript: string
  glosses: string[]
  signs: SignGloss[]
  source_language: string
}

export const LANGUAGES: { code: Language; name: string; native: string }[] = [
  { code: 'en', name: 'English', native: 'English' },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी' },
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം' },
]
