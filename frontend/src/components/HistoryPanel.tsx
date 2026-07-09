import { History, Download, Trash2 } from 'lucide-react'
import type { HistoryItem } from '../types'

interface HistoryPanelProps {
  items: HistoryItem[]
  onExport: () => void
  onDelete: (id: string) => void
}

export default function HistoryPanel({ items, onExport, onDelete }: HistoryPanelProps) {
  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <History className="w-5 h-5 text-primary-400" />
          Conversation History
        </h2>
        <button onClick={onExport} className="btn-secondary text-sm flex items-center gap-1">
          <Download className="w-4 h-4" />
          Export PDF
        </button>
      </div>

      <div className="space-y-3 max-h-80 overflow-y-auto">
        {items.length === 0 ? (
          <p className="text-gray-600 text-sm italic text-center py-6">No history yet</p>
        ) : (
          items.map((item) => (
            <div
              key={item.id}
              className="p-3 bg-gray-800/50 border border-gray-700/50 rounded-lg group"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <div className="text-xs text-gray-500 mb-1">
                    {new Date(item.timestamp).toLocaleString()}
                  </div>
                  <div className="text-xs font-mono text-gray-400 mb-1">{item.raw_sequence}</div>
                  <div className="text-sm text-gray-200">{item.generated_sentence}</div>
                  {item.translated_sentence && (
                    <div className="text-sm text-blue-300 mt-1">{item.translated_sentence}</div>
                  )}
                </div>
                <button
                  onClick={() => onDelete(item.id)}
                  className="opacity-0 group-hover:opacity-100 p-1 text-gray-500 hover:text-red-400 transition-opacity"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
