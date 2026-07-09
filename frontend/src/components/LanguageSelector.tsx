import { Globe } from 'lucide-react'
import { LANGUAGES, type Language } from '../types'

interface LanguageSelectorProps {
  selected: Language
  onChange: (lang: Language) => void
}

export default function LanguageSelector({ selected, onChange }: LanguageSelectorProps) {
  return (
    <div className="card">
      <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
        <Globe className="w-5 h-5 text-primary-400" />
        Language
      </h2>
      <div className="grid grid-cols-2 gap-2">
        {LANGUAGES.map((lang) => (
          <button
            key={lang.code}
            onClick={() => onChange(lang.code)}
            className={`p-3 rounded-lg border text-left transition-colors ${
              selected === lang.code
                ? 'bg-primary-600/20 border-primary-500 text-primary-200'
                : 'bg-gray-800 border-gray-700 text-gray-300 hover:border-gray-600'
            }`}
          >
            <div className="font-medium text-sm">{lang.name}</div>
            <div className="text-xs text-gray-400">{lang.native}</div>
          </button>
        ))}
      </div>
    </div>
  )
}
