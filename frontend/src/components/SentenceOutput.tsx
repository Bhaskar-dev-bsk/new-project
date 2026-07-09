import { MessageSquare, Volume2, Loader2 } from 'lucide-react'

interface SentenceOutputProps {
  rawInput: string
  sentence: string
  translated: string
  isLoading: boolean
  onSpeak: () => void
  isSpeaking: boolean
}

export default function SentenceOutput({
  rawInput,
  sentence,
  translated,
  isLoading,
  onSpeak,
  isSpeaking,
}: SentenceOutputProps) {
  return (
    <div className="card">
      <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
        <MessageSquare className="w-5 h-5 text-primary-400" />
        Generated Sentence
      </h2>

      {rawInput && (
        <div className="mb-3">
          <div className="text-xs text-gray-500 mb-1">Raw Input</div>
          <div className="font-mono text-gray-400 text-sm">{rawInput}</div>
        </div>
      )}

      {isLoading ? (
        <div className="flex items-center gap-2 text-gray-400 py-4">
          <Loader2 className="w-5 h-5 animate-spin" />
          Generating sentence...
        </div>
      ) : sentence ? (
        <div className="space-y-3">
          <div className="p-4 bg-green-900/20 border border-green-800/50 rounded-lg">
            <div className="text-xs text-green-400 mb-1">English</div>
            <div className="text-lg text-green-100">{sentence}</div>
          </div>

          {translated && translated !== sentence && (
            <div className="p-4 bg-blue-900/20 border border-blue-800/50 rounded-lg">
              <div className="text-xs text-blue-400 mb-1">Translation</div>
              <div className="text-lg text-blue-100">{translated}</div>
            </div>
          )}

          <button onClick={onSpeak} disabled={isSpeaking} className="btn-primary flex items-center gap-2">
            <Volume2 className="w-4 h-4" />
            {isSpeaking ? 'Speaking...' : 'Speak Aloud'}
          </button>
        </div>
      ) : (
        <p className="text-gray-600 text-sm italic py-4">
          Detect signs and click "Generate Sentence" to see the translation.
        </p>
      )}
    </div>
  )
}
