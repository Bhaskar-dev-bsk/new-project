import { Hand, Eraser, Sparkles, Volume2, Loader2 } from 'lucide-react'
import { localizeSign, localizeSigns, languageDisplayName } from '../utils/signLabels'
import type { Language } from '../types'

interface DetectedSignsProps {
  words: string[]
  currentSign: string | null
  language: Language
  detectHint?: string | null
  handsSeen?: boolean
  cameraActive?: boolean
  onClear: () => void
  onGenerate: () => void
  isGenerating: boolean
  sentence: string
  translated: string
  onSpeak: () => void
  isSpeaking: boolean
}

export default function DetectedSigns({
  words,
  currentSign,
  language,
  detectHint,
  handsSeen,
  cameraActive,
  onClear,
  onGenerate,
  isGenerating,
  sentence,
  translated,
  onSpeak,
  isSpeaking,
}: DetectedSignsProps) {
  const displayCurrent = localizeSign(currentSign, language)
  const displayWords = localizeSigns(words, language)
  const languageName = languageDisplayName(language)
  const outputText = language === 'en' ? sentence : translated || sentence

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Hand className="w-5 h-5 text-primary-400" />
          Detected Signs
          <span className="text-xs font-normal text-gray-500">({languageName})</span>
        </h2>
        <button
          onClick={onClear}
          disabled={words.length === 0 && !currentSign && !sentence}
          className="btn-secondary flex items-center gap-1.5 text-sm py-1.5"
        >
          <Eraser className="w-3.5 h-3.5" />
          Clear
        </button>
      </div>

      {currentSign && (
        <div className="mb-4 p-3 bg-primary-900/30 border border-primary-700/50 rounded-lg">
          <div className="text-xs text-primary-300 mb-1">Current Sign</div>
          <div className="text-2xl font-bold text-primary-200">{displayCurrent}</div>
          {language !== 'en' && (
            <div className="text-xs text-gray-500 mt-1">{currentSign.replace(/_/g, ' ')}</div>
          )}
        </div>
      )}

      <div className="text-xs text-gray-400 mb-2">Word Buffer</div>
      {detectHint && (
        <div className={`mb-3 text-sm rounded-lg px-3 py-2 border ${
          handsSeen
            ? 'bg-primary-900/20 border-primary-700/40 text-primary-200'
            : 'bg-yellow-900/20 border-yellow-700/40 text-yellow-200'
        }`}>
          {detectHint}
        </div>
      )}
      <div className="flex flex-wrap gap-2 min-h-[48px]">
        {words.length === 0 ? (
          <span className="text-gray-600 text-sm italic">
            {cameraActive ? 'Hold each sign steady for ~1.5s to add it' : 'Start the camera to detect signs'}
          </span>
        ) : (
          displayWords.map((word, i) => (
            <span
              key={`${words[i]}-${i}`}
              className="px-3 py-1.5 bg-gray-800 border border-gray-700 rounded-lg text-sm font-medium text-gray-200"
              title={words[i]}
            >
              {word}
            </span>
          ))
        )}
      </div>

      {words.length > 0 && (
        <div className="mt-3 text-sm text-gray-500">
          Spelled: <span className="text-gray-300 font-mono">{displayWords.join(' ')}</span>
        </div>
      )}

      <div className="flex gap-3 mt-5">
        <button
          onClick={onGenerate}
          disabled={words.length === 0 || isGenerating}
          className="btn-primary flex-1 flex items-center justify-center gap-2"
        >
          {isGenerating ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Generating...
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              Generate Sentence
            </>
          )}
        </button>
      </div>

      {isGenerating ? (
        <div className="flex items-center gap-2 text-gray-400 py-4 mt-4">
          <Loader2 className="w-5 h-5 animate-spin" />
          Generating sentence...
        </div>
      ) : outputText ? (
        <div className="space-y-3 mt-5 pt-5 border-t border-gray-800">
          <div className="p-4 bg-green-900/20 border border-green-800/50 rounded-lg">
            <div className="text-xs text-green-400 mb-1">{languageName}</div>
            <div className="text-lg text-green-100">{outputText}</div>
          </div>

          {language !== 'en' && sentence && translated && translated !== sentence && (
            <div className="p-3 bg-gray-800/50 border border-gray-700 rounded-lg">
              <div className="text-xs text-gray-500 mb-1">English</div>
              <div className="text-sm text-gray-300">{sentence}</div>
            </div>
          )}

          <button
            onClick={onSpeak}
            disabled={isSpeaking}
            className="btn-primary flex items-center gap-2"
          >
            {isSpeaking ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Speaking...
              </>
            ) : (
              <>
                <Volume2 className="w-4 h-4" />
                Speak Aloud
              </>
            )}
          </button>
        </div>
      ) : words.length > 0 ? (
        <div className="mt-5 pt-5 border-t border-gray-800">
          <button
            onClick={onSpeak}
            disabled={isSpeaking}
            className="btn-primary flex items-center gap-2"
          >
            {isSpeaking ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Speaking...
              </>
            ) : (
              <>
                <Volume2 className="w-4 h-4" />
                Speak Aloud
              </>
            )}
          </button>
        </div>
      ) : null}
    </div>
  )
}
