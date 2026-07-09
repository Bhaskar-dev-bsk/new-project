/** Reference-style hand icon paths (viewBox 0 0 100 100). */
export type IconType = 'shaka'

export const ICON_PURPLE = '#8A4FFF'
export const ICON_SHADOW = '#5E35B1'

/** Single stroked path per icon — render with fill="none", round caps/joins. */
export const HAND_ICON_PATHS: Record<IconType, string> = {
  shaka: [
    'M 17 74 C 10 65 7 54 10 46 C 12 41 16 41 22 46',
    'M 17 74 H 72',
    'M 72 74 C 80 66 86 59 91 50 C 93 45 90 42 85 43 C 79 44 74 47 68 52',
    'M 22 46 L 35 58',
    'M 35 58 C 37 46 40 35 46 31 C 50 28 55 31 55 36 C 55 43 52 50 49 55',
    'M 48 54 C 50 44 53 34 59 30 C 63 27 68 30 68 35 C 68 42 64 48 60 54',
    'M 58 53 C 60 43 64 35 69 33 C 73 31 77 34 77 38 C 77 44 73 50 69 55',
    'M 43 55 C 45 49 49 46 53 48',
    'M 54 54 C 56 48 60 46 64 49',
    'M 46 69 C 52 62 60 60 68 61',
  ].join(' '),
}

export function getIconType(_gloss: string): IconType {
  return 'shaka'
}

export function getIconPath(_gloss: string): string {
  return HAND_ICON_PATHS.shaka
}
