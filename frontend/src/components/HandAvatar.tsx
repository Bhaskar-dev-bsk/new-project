import { getIconPath, ICON_PURPLE, ICON_SHADOW } from '../utils/handIcons'

interface HandAvatarProps {
  gloss: string
  size?: 'sm' | 'md' | 'lg'
  active?: boolean
  showLabel?: boolean
}

const SIZE_MAP = {
  sm: { box: 'w-[92px] h-[92px]', svg: 80, text: 'text-[11px]' },
  md: { box: 'w-[116px] h-[116px]', svg: 100, text: 'text-xs' },
  lg: { box: 'w-[180px] h-[180px]', svg: 154, text: 'text-sm' },
}

const STROKE = 4.2
const SHADOW_OFFSET = 2.8

function HandIconGraphic({ path }: { path: string }) {
  return (
    <svg
      viewBox="0 0 100 100"
      className="w-[78%] h-[78%]"
      aria-hidden
    >
      <g
        transform={`translate(${SHADOW_OFFSET} ${SHADOW_OFFSET})`}
        fill="none"
        stroke={ICON_SHADOW}
        strokeWidth={STROKE}
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d={path} />
      </g>
      <g
        fill="none"
        stroke="white"
        strokeWidth={STROKE}
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d={path} />
      </g>
    </svg>
  )
}

export default function HandAvatar({
  gloss,
  size = 'md',
  active = false,
  showLabel = true,
}: HandAvatarProps) {
  const dims = SIZE_MAP[size]
  const label = gloss.replace(/_/g, ' ')
  const path = getIconPath(gloss)

  return (
    <div
      className={`flex flex-col items-center gap-2 ${active ? 'scale-105' : ''}`}
      title={label}
    >
      <div
        className={`${dims.box} rounded-[30px] flex items-center justify-center transition-all shadow-xl ${
          active ? 'ring-2 ring-white/70 ring-offset-2 ring-offset-gray-900' : ''
        }`}
        style={{ backgroundColor: ICON_PURPLE }}
      >
        <HandIconGraphic path={path} />
      </div>
      {showLabel && (
        <span
          className={`${dims.text} font-semibold text-center text-gray-200 max-w-[5.5rem] leading-tight uppercase tracking-wide ${
            active ? 'text-white' : ''
          }`}
        >
          {label}
        </span>
      )}
    </div>
  )
}
