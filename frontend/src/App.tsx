import { useState, useCallback, useEffect, useRef } from 'react'
import { Sparkles, Hand, Mic } from 'lucide-react'
import VideoFeed, { type MediaSource } from './components/VideoFeed'
import DetectedSigns from './components/DetectedSigns'
import LanguageSelector from './components/LanguageSelector'
import HistoryPanel from './components/HistoryPanel'
import VoiceInput from './components/VoiceInput'
import SignPlayer from './components/SignPlayer'
import { api } from './api/client'
import { localizeSigns } from './utils/signLabels'
import type { HistoryItem, Language, AppMode, SignGloss } from './types'

const CONFIDENCE_PREVIEW = 0.5
const CONFIDENCE_COMMIT = 0.6
const STABLE_FRAMES = 3

export default function App() {
  const [mode, setMode] = useState<AppMode>('sign-to-speech')
  const [cameraActive, setCameraActive] = useState(false)
  const [mediaSource, setMediaSource] = useState<MediaSource>('camera')
  const [isUploadProcessing, setIsUploadProcessing] = useState(false)
  const [uploadProgress, setUploadProgress] = useState<string | null>(null)
  const [words, setWords] = useState<string[]>([])
  const [currentSign, setCurrentSign] = useState<string | null>(null)
  const [detectHint, setDetectHint] = useState<string | null>(null)
  const [handsSeen, setHandsSeen] = useState(false)
  const [sentence, setSentence] = useState('')
  const [translated, setTranslated] = useState('')
  const [language, setLanguage] = useState<Language>('en')
  const [isGenerating, setIsGenerating] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [sessionId] = useState(() => `sess_${Date.now()}`)
  const recentPredictionsRef = useRef<{ sign: string; confidence: number }[]>([])

  const [voiceTranscript, setVoiceTranscript] = useState('')
  const [voiceText, setVoiceText] = useState('')
  const [signGlosses, setSignGlosses] = useState<SignGloss[]>([])
  const [isConverting, setIsConverting] = useState(false)

  useEffect(() => {
    api.getHistory().then((res) => setHistory(res.items)).catch(() => {})
  }, [])

  useEffect(() => {
    setSentence('')
    setTranslated('')
  }, [language])

  const applyDetectionResult = useCallback((data: {
    detected_sign?: string | null
    confidence?: number
    hands_detected?: number
    hint?: string | null
  }, options?: { immediateCommit?: boolean }) => {
    const hands = data.hands_detected ?? 0
    setHandsSeen(hands > 0)

    if (data.hint) {
      setDetectHint(data.hint)
    } else if (hands === 0) {
      setDetectHint('Show your hand clearly toward the camera (better lighting helps)')
    } else if (!data.detected_sign) {
      setDetectHint('Hand found — hold a clear ISL sign steady for 1–2 seconds')
    } else if ((data.confidence ?? 0) < CONFIDENCE_COMMIT) {
      setDetectHint('Sign detected — hold steady until confidence is high enough')
    } else {
      setDetectHint(null)
    }

    const sign = data.detected_sign ?? null
    const confidence = data.confidence ?? 0

    if (!sign || confidence < CONFIDENCE_PREVIEW) {
      recentPredictionsRef.current = []
      if (!sign) setCurrentSign(null)
      return
    }

    setCurrentSign(sign)

    if (options?.immediateCommit && confidence >= CONFIDENCE_COMMIT) {
      setWords((prev) => {
        if (prev.length > 0 && prev[prev.length - 1] === sign) return prev
        return [...prev, sign]
      })
      recentPredictionsRef.current = []
      return
    }

    const recent = recentPredictionsRef.current
    recent.push({ sign, confidence })
    if (recent.length > STABLE_FRAMES) recent.shift()

    const stable =
      recent.length === STABLE_FRAMES &&
      recent.every((p) => p.sign === sign && p.confidence >= CONFIDENCE_COMMIT)

    if (stable) {
      setWords((prev) => {
        if (prev.length > 0 && prev[prev.length - 1] === sign) return prev
        return [...prev, sign]
      })
      recentPredictionsRef.current = []
    }
  }, [])

  const handleFrame = useCallback(async (blob: Blob) => {
    const formData = new FormData()
    formData.append('file', blob, 'frame.jpg')
    formData.append('session_id', sessionId)

    try {
      const res = await fetch('/api/v1/detect/frame', { method: 'POST', body: formData })
      if (!res.ok) return
      const data = await res.json()
      applyDetectionResult(data)
    } catch {
      setDetectHint('Detection service unavailable')
    }
  }, [sessionId, applyDetectionResult])

  const handleImageUpload = useCallback(async (file: File) => {
    setIsUploadProcessing(true)
    setUploadProgress('Analyzing image…')
    try {
      const data = await api.detectImage(file, sessionId)
      applyDetectionResult(data, { immediateCommit: true })
      if (data.detected_sign && (data.confidence ?? 0) >= CONFIDENCE_COMMIT) {
        setDetectHint(`Detected: ${data.detected_sign} — added to word buffer`)
      }
    } catch (err) {
      setDetectHint(err instanceof Error ? err.message : 'Image upload failed')
    } finally {
      setIsUploadProcessing(false)
      setUploadProgress(null)
    }
  }, [sessionId, applyDetectionResult])

  const handleVideoUpload = useCallback(async (file: File) => {
    setIsUploadProcessing(true)
    setUploadProgress('Uploading video…')
    try {
      const { job_id } = await api.detectVideo(file, sessionId, language)
      setUploadProgress('Processing video frames…')

      const poll = async (): Promise<void> => {
        const job = await api.getVideoJob(job_id)
        if (job.status === 'completed') {
          const detected = job.detected_words ?? []
          if (detected.length > 0) {
            setWords(detected)
            setCurrentSign(detected[detected.length - 1])
          }
          if (job.sentence) setSentence(job.sentence)
          if (job.translated) setTranslated(job.translated)
          setDetectHint(
            detected.length > 0
              ? `Video analyzed — ${detected.length} sign(s), ${job.frames_processed ?? 0} frames processed`
              : 'No signs detected in video — try better lighting and clearer gestures',
          )
          return
        }
        if (job.status === 'failed') {
          throw new Error(job.error_message || 'Video processing failed')
        }
        setUploadProgress(`Processing video… (${job.status})`)
        await new Promise((r) => setTimeout(r, 2000))
        return poll()
      }

      await poll()
    } catch (err) {
      setDetectHint(err instanceof Error ? err.message : 'Video upload failed')
    } finally {
      setIsUploadProcessing(false)
      setUploadProgress(null)
    }
  }, [sessionId, language])

  const handleMediaSourceChange = useCallback((source: MediaSource) => {
    setMediaSource(source)
    if (source !== 'camera') setCameraActive(false)
    setDetectHint(null)
  }, [])

  const handleGenerate = async () => {
    if (words.length === 0) return
    setIsGenerating(true)
    try {
      const result = await api.generateSentence(words, 'en')
      setSentence(result.generated_sentence)

      let outputTranslated = result.generated_sentence
      if (language !== 'en') {
        const translation = await api.translate(result.generated_sentence, language)
        outputTranslated = translation.translated
        setTranslated(translation.translated)
      } else {
        setTranslated(result.generated_sentence)
      }

      await api.saveHistory({
        detected_words: words,
        generated_sentence: result.generated_sentence,
        translated_sentence: language !== 'en' ? outputTranslated : undefined,
        language,
      })

      const histRes = await api.getHistory()
      setHistory(histRes.items)
    } catch (err) {
      console.error('Generation failed:', err)
    } finally {
      setIsGenerating(false)
    }
  }

  const speakWithBrowser = (text: string, lang: Language) =>
    new Promise<void>((resolve, reject) => {
      if (!window.speechSynthesis) {
        reject(new Error('Browser speech not supported'))
        return
      }
      window.speechSynthesis.cancel()
      const utter = new SpeechSynthesisUtterance(text)
      const langMap: Record<Language, string> = {
        en: 'en-IN',
        hi: 'hi-IN',
        kn: 'kn-IN',
        ml: 'ml-IN',
      }
      utter.lang = langMap[lang]
      const voices = window.speechSynthesis.getVoices()
      const match = voices.find((v) => v.lang.toLowerCase().startsWith(langMap[lang].slice(0, 2)))
      if (match) utter.voice = match
      // Only trust browser speech when a matching voice exists (often missing for kn/ml on Windows)
      if (lang !== 'en' && !match) {
        reject(new Error(`No browser voice for ${lang}`))
        return
      }
      utter.onend = () => resolve()
      utter.onerror = () => reject(new Error('Browser speech failed'))
      window.speechSynthesis.speak(utter)
    })

  const speakWithServer = async (text: string, lang: Language) => {
    const blob = await api.speak(text, lang)
    if (!blob || blob.size === 0) throw new Error('Empty audio')
    const url = URL.createObjectURL(blob)
    const audio = new Audio(url)
    await new Promise<void>((resolve, reject) => {
      audio.onended = () => {
        URL.revokeObjectURL(url)
        resolve()
      }
      audio.onerror = () => {
        URL.revokeObjectURL(url)
        reject(new Error('Audio playback failed'))
      }
      audio.play().catch(reject)
    })
  }

  const handleSpeak = async () => {
    const bufferText = localizeSigns(words, language).join(' ')
    const text = (translated || sentence || bufferText).trim()
    if (!text) return

    setIsSpeaking(true)
    try {
      // Indian languages: always use server gTTS (Windows browsers usually lack kn/ml voices)
      if (language === 'hi' || language === 'kn' || language === 'ml') {
        await speakWithServer(text, language)
      } else {
        try {
          await speakWithBrowser(text, language)
        } catch {
          await speakWithServer(text, language)
        }
      }
    } catch (err) {
      console.error('Speak aloud failed:', err)
      alert(
        language === 'en'
          ? 'Speak Aloud failed. Allow sound for this site, then try again.'
          : 'Speak Aloud failed for this language. Check internet (Google TTS) and try again.'
      )
    } finally {
      setIsSpeaking(false)
    }
  }

  const convertToSigns = useCallback(async (text: string) => {
    if (!text.trim()) return
    setIsConverting(true)
    try {
      const result = await api.voiceToSign(text.trim(), language)
      setVoiceTranscript(result.transcript)
      setSignGlosses(result.signs)
    } catch (err) {
      console.error('Voice-to-sign failed:', err)
    } finally {
      setIsConverting(false)
    }
  }, [language])

  const handleVoiceTranscript = useCallback((text: string) => {
    setVoiceText(text)
    convertToSigns(text)
  }, [convertToSigns])

  const handleExport = () => {
    window.open(api.exportPdf(), '_blank')
  }

  const handleDeleteHistory = async (id: string) => {
    try {
      await fetch(`/api/v1/history/${id}`, { method: 'DELETE' })
      setHistory((prev) => prev.filter((h) => h.id !== id))
    } catch {
      // ignore
    }
  }

  const handleClearWords = () => {
    recentPredictionsRef.current = []
    setWords([])
    setCurrentSign(null)
    setSentence('')
    setTranslated('')
    setDetectHint(null)
    setHandsSeen(false)
  }

  const handleClearVoice = () => {
    setVoiceText('')
    setVoiceTranscript('')
    setSignGlosses([])
  }

  return (
    <div className="min-h-screen bg-gray-950">
      <header className="border-b border-gray-800 bg-gray-900/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary-600 rounded-xl flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white tracking-wide">SIGNVERSE</h1>
              <p className="text-xs text-gray-400">Connecting Hands, Empowering Voices...</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex bg-gray-800 rounded-lg p-1 border border-gray-700">
              <button
                onClick={() => setMode('sign-to-speech')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  mode === 'sign-to-speech'
                    ? 'bg-primary-600 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                <Hand className="w-4 h-4" />
                Sign → Speech
              </button>
              <button
                onClick={() => setMode('voice-to-sign')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  mode === 'voice-to-sign'
                    ? 'bg-primary-600 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                <Mic className="w-4 h-4" />
                Voice → Sign
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6">
        {mode === 'sign-to-speech' ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              <VideoFeed
                isActive={cameraActive}
                onToggle={() => setCameraActive(!cameraActive)}
                onFrame={handleFrame}
                onImageUpload={handleImageUpload}
                onVideoUpload={handleVideoUpload}
                mediaSource={mediaSource}
                onMediaSourceChange={handleMediaSourceChange}
                isProcessing={isUploadProcessing}
                processingLabel={uploadProgress}
              />
              <DetectedSigns
                words={words}
                currentSign={currentSign}
                language={language}
                detectHint={detectHint}
                handsSeen={handsSeen}
                cameraActive={cameraActive || mediaSource !== 'camera'}
                onClear={handleClearWords}
                onGenerate={handleGenerate}
                isGenerating={isGenerating}
                sentence={sentence}
                translated={translated}
                onSpeak={handleSpeak}
                isSpeaking={isSpeaking}
              />
            </div>

            <div className="space-y-6">
              <LanguageSelector selected={language} onChange={setLanguage} />
              <HistoryPanel
                items={history}
                onExport={handleExport}
                onDelete={handleDeleteHistory}
              />
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              <VoiceInput
                language={language}
                onTranscript={handleVoiceTranscript}
                disabled={isConverting}
              />

              <div className="card">
                <label className="text-sm text-gray-400 mb-2 block">Or type your message</label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={voiceText}
                    onChange={(e) => setVoiceText(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && convertToSigns(voiceText)}
                    placeholder="e.g. I need water please"
                    className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:border-primary-500"
                  />
                  <button
                    onClick={() => convertToSigns(voiceText)}
                    disabled={!voiceText.trim() || isConverting}
                    className="btn-primary"
                  >
                    Convert
                  </button>
                  <button onClick={handleClearVoice} className="btn-secondary">
                    Clear
                  </button>
                </div>
              </div>

              <SignPlayer
                transcript={voiceTranscript}
                signs={signGlosses}
                isLoading={isConverting}
              />
            </div>

            <div className="space-y-6">
              <LanguageSelector selected={language} onChange={setLanguage} />
              <div className="card text-sm text-gray-400">
                <h3 className="font-semibold text-gray-200 mb-2">How it works</h3>
                <ol className="list-decimal list-inside space-y-1">
                  <li>Speak or type in your language</li>
                  <li>Text is converted to ISL glosses</li>
                  <li>Signs play in sequence with descriptions</li>
                </ol>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
