import { useEffect, useRef, useState } from 'react'
import { Mic, MicOff, Loader2 } from 'lucide-react'
import type { Language } from '../types'

interface VoiceInputProps {
  language: Language
  onTranscript: (text: string) => void
  disabled?: boolean
}

const SPEECH_LANG: Record<Language, string> = {
  en: 'en-IN',
  hi: 'hi-IN',
  kn: 'kn-IN',
  ml: 'ml-IN',
}

export default function VoiceInput({ language, onTranscript, disabled }: VoiceInputProps) {
  const [listening, setListening] = useState(false)
  const [interim, setInterim] = useState('')
  const [supported, setSupported] = useState(true)
  const recognitionRef = useRef<SpeechRecognition | null>(null)

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      setSupported(false)
      return
    }

    const recognition = new SpeechRecognition()
    recognition.continuous = false
    recognition.interimResults = true
    recognition.lang = SPEECH_LANG[language]

    recognition.onresult = (event) => {
      let finalText = ''
      let interimText = ''
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const text = event.results[i][0].transcript
        if (event.results[i].isFinal) finalText += text
        else interimText += text
      }
      setInterim(interimText)
      if (finalText.trim()) {
        onTranscript(finalText.trim())
        setInterim('')
      }
    }

    recognition.onend = () => setListening(false)
    recognition.onerror = () => setListening(false)

    recognitionRef.current = recognition
    return () => recognition.abort()
  }, [language, onTranscript])

  const toggleListening = () => {
    if (!recognitionRef.current || disabled) return
    if (listening) {
      recognitionRef.current.stop()
      setListening(false)
    } else {
      setInterim('')
      recognitionRef.current.lang = SPEECH_LANG[language]
      recognitionRef.current.start()
      setListening(true)
    }
  }

  if (!supported) {
    return (
      <div className="card text-sm text-yellow-400">
        Speech recognition is not supported in this browser. Type your message below instead.
      </div>
    )
  }

  return (
    <div className="card">
      <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
        <Mic className="w-5 h-5 text-primary-400" />
        Voice Input
      </h2>

      <div className="flex flex-col items-center gap-4 py-4">
        <button
          onClick={toggleListening}
          disabled={disabled}
          className={`w-24 h-24 rounded-full flex items-center justify-center transition-all ${
            listening
              ? 'bg-red-600 hover:bg-red-500 animate-pulse shadow-lg shadow-red-900/50'
              : 'bg-primary-600 hover:bg-primary-500 shadow-lg shadow-primary-900/50'
          } disabled:opacity-50`}
        >
          {disabled ? (
            <Loader2 className="w-10 h-10 text-white animate-spin" />
          ) : listening ? (
            <MicOff className="w-10 h-10 text-white" />
          ) : (
            <Mic className="w-10 h-10 text-white" />
          )}
        </button>

        <p className="text-sm text-gray-400">
          {listening ? 'Listening… tap to stop' : 'Tap microphone and speak'}
        </p>

        {interim && (
          <p className="text-gray-300 italic text-center">{interim}</p>
        )}
      </div>
    </div>
  )
}
