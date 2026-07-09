import { useEffect, useState } from 'react'
import { Hand, Play, Pause, RotateCcw } from 'lucide-react'
import type { SignGloss } from '../types'
import HandAvatar from './HandAvatar'

interface SignPlayerProps {
  transcript: string
  signs: SignGloss[]
  isLoading?: boolean
}

export default function SignPlayer({ transcript, signs, isLoading }: SignPlayerProps) {
  const [activeIndex, setActiveIndex] = useState(-1)
  const [playing, setPlaying] = useState(false)

  useEffect(() => {
    if (signs.length > 0) setActiveIndex(0)
    else setActiveIndex(-1)
    setPlaying(false)
  }, [signs])

  useEffect(() => {
    if (!playing || signs.length === 0) return

    setActiveIndex(0)
    let i = 0
    const timer = setInterval(() => {
      i += 1
      if (i >= signs.length) {
        setPlaying(false)
        setActiveIndex(-1)
        clearInterval(timer)
      } else {
        setActiveIndex(i)
      }
    }, 1200)

    return () => clearInterval(timer)
  }, [playing, signs])

  const handlePlay = () => {
    if (signs.length === 0) return
    setPlaying(true)
  }

  const handleReset = () => {
    setPlaying(false)
    setActiveIndex(-1)
  }

  const activeSign = activeIndex >= 0 ? signs[activeIndex] : null

  return (
    <div className="card">
      <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
        <Hand className="w-5 h-5 text-primary-400" />
        Sign Language Output
      </h2>

      {transcript && (
        <div className="mb-4 p-3 bg-gray-800/50 rounded-lg border border-gray-700">
          <div className="text-xs text-gray-400 mb-1">You said</div>
          <div className="text-gray-200">{transcript}</div>
        </div>
      )}

      {isLoading ? (
        <div className="text-center py-8 text-gray-500">Converting to signs…</div>
      ) : signs.length === 0 ? (
        <div className="text-center py-8 text-gray-600 italic">
          Speak or type to see ISL hand symbols here
        </div>
      ) : (
        <>
          <div className="mb-6 flex flex-col items-center">
            <HandAvatar
              gloss={(activeSign ?? signs[0]).gloss}
              size="lg"
              active
              showLabel={false}
            />
            <div className="mt-4 text-xl font-bold text-white uppercase tracking-wide">
              {(activeSign ?? signs[0]).gloss.replace(/_/g, ' ')}
            </div>
            {activeSign && (
              <div className="text-sm text-gray-400 mt-1 text-center max-w-sm">
                {activeSign.description}
              </div>
            )}
          </div>

          {signs.length > 1 && (
            <>
              <div className="mb-3 text-xs text-gray-500 uppercase tracking-wide text-center">
                Sign sequence
              </div>
              <div className="flex flex-wrap gap-3 justify-center mb-5">
                {signs.map((sign, i) => (
                  <button
                    key={`${sign.gloss}-${i}`}
                    type="button"
                    onClick={() => {
                      setPlaying(false)
                      setActiveIndex(i)
                    }}
                    className="transition-transform hover:scale-105"
                  >
                    <HandAvatar
                      gloss={sign.gloss}
                      size="sm"
                      active={i === activeIndex}
                    />
                  </button>
                ))}
              </div>
            </>
          )}

          <div className="flex gap-2">
            <button
              onClick={handlePlay}
              disabled={playing}
              className="btn-primary flex items-center gap-2"
            >
              <Play className="w-4 h-4" />
              Play Sequence
            </button>
            <button onClick={handleReset} className="btn-secondary flex items-center gap-2">
              <RotateCcw className="w-4 h-4" />
              Reset
            </button>
            {playing && (
              <button onClick={() => setPlaying(false)} className="btn-secondary flex items-center gap-2">
                <Pause className="w-4 h-4" />
                Pause
              </button>
            )}
          </div>
        </>
      )}
    </div>
  )
}
