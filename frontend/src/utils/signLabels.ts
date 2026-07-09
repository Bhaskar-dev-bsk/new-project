import type { Language } from '../types'

/** Native-script labels for ISL glosses in each supported language. */
const SIGN_LABELS: Record<string, Partial<Record<Language, string>>> = {
  A: { hi: 'ए', kn: 'ಎ', ml: 'എ' },
  B: { hi: 'बी', kn: 'ಬಿ', ml: 'ബി' },
  C: { hi: 'सी', kn: 'ಸಿ', ml: 'സി' },
  D: { hi: 'डी', kn: 'ಡಿ', ml: 'ഡി' },
  E: { hi: 'ई', kn: 'ಇ', ml: 'ഇ' },
  F: { hi: 'एफ', kn: 'ಎಫ್', ml: 'എഫ്' },
  G: { hi: 'जी', kn: 'ಜಿ', ml: 'ജി' },
  H: { hi: 'एच', kn: 'ಹೆಚ್', ml: 'എച്ച്' },
  I: { hi: 'आई', kn: 'ಐ', ml: 'ഐ' },
  J: { hi: 'जे', kn: 'ಜೆ', ml: 'ജെ' },
  K: { hi: 'के', kn: 'ಕೆ', ml: 'കെ' },
  L: { hi: 'एल', kn: 'ಎಲ್', ml: 'എൽ' },
  M: { hi: 'एम', kn: 'ಎಂ', ml: 'എം' },
  N: { hi: 'एन', kn: 'ಎನ್', ml: 'എൻ' },
  O: { hi: 'ओ', kn: 'ಓ', ml: 'ഓ' },
  P: { hi: 'पी', kn: 'ಪಿ', ml: 'പി' },
  Q: { hi: 'क्यू', kn: 'ಕ್ಯೂ', ml: 'ക്യൂ' },
  R: { hi: 'आर', kn: 'ಆರ್', ml: 'ആർ' },
  S: { hi: 'एस', kn: 'ಎಸ್', ml: 'എസ്' },
  T: { hi: 'टी', kn: 'ಟಿ', ml: 'ടി' },
  U: { hi: 'यू', kn: 'ಯು', ml: 'യു' },
  V: { hi: 'वी', kn: 'ವಿ', ml: 'വി' },
  W: { hi: 'डब्ल्यू', kn: 'ಡಬ್ಲ್ಯೂ', ml: 'ഡബ്ല്യു' },
  X: { hi: 'एक्स', kn: 'ಎಕ್ಸ್', ml: 'എക്സ്' },
  Y: { hi: 'वाय', kn: 'ವೈ', ml: 'വൈ' },
  Z: { hi: 'जेड', kn: 'ಝೆಡ್', ml: 'ഇസഡ്' },
  HELLO: { hi: 'नमस्ते', kn: 'ನಮಸ್ಕಾರ', ml: 'നമസ്കാരം' },
  GOODBYE: { hi: 'अलविदा', kn: 'ವಿದಾಯ', ml: 'വിട' },
  THANK_YOU: { hi: 'धन्यवाद', kn: 'ಧನ್ಯವಾದ', ml: 'നന്ദി' },
  PLEASE: { hi: 'कृपया', kn: 'ದಯವಿಟ್ಟು', ml: 'ദയവായി' },
  SORRY: { hi: 'माफ़ करें', kn: 'ಕ್ಷಮಿಸಿ', ml: 'ക്ഷമിക്കണം' },
  YES: { hi: 'हाँ', kn: 'ಹೌದು', ml: 'അതെ' },
  NO: { hi: 'नहीं', kn: 'ಇಲ್ಲ', ml: 'ഇല്ല' },
  HELP: { hi: 'मदद', kn: 'ಸಹಾಯ', ml: 'സഹായം' },
  WATER: { hi: 'पानी', kn: 'ನೀರು', ml: 'വെള്ളം' },
  FOOD: { hi: 'खाना', kn: 'ಆಹಾರ', ml: 'ഭക്ഷണം' },
  DOCTOR: { hi: 'डॉक्टर', kn: 'ವೈದ್ಯರು', ml: 'ഡോക്ടർ' },
  NEED: { hi: 'ज़रूरत', kn: 'ಬೇಕು', ml: 'വേണം' },
  WANT: { hi: 'चाहिए', kn: 'ಬಯಸು', ml: 'ആഗ്രഹം' },
  PAIN: { hi: 'दर्द', kn: 'ನೋವು', ml: 'വേദന' },
  HUNGRY: { hi: 'भूख', kn: 'ಹಸಿವು', ml: 'വിശപ്പ്' },
  TIRED: { hi: 'थका हुआ', kn: 'ಆಯಾಸ', ml: 'ക്ഷീണം' },
  QUICK: { hi: 'जल्दी', kn: 'ಬೇಗ', ml: 'പെട്ടെന്ന്' },
  POLICE: { hi: 'पुलिस', kn: 'ಪೊಲೀಸ್', ml: 'പോലീസ്' },
  CALL: { hi: 'कॉल', kn: 'ಕರೆ', ml: 'കോൾ' },
}

const LANGUAGE_LABELS: Record<Language, string> = {
  en: 'English',
  hi: 'हिन्दी',
  kn: 'ಕನ್ನಡ',
  ml: 'മലയാളം',
}

/** Display a detected ISL gloss in the selected language (native script). */
export function localizeSign(gloss: string | null, language: Language): string {
  if (!gloss) return ''
  if (language === 'en') return gloss.replace(/_/g, ' ')
  const key = gloss.toUpperCase()
  return SIGN_LABELS[key]?.[language] ?? gloss.replace(/_/g, ' ')
}

export function localizeSigns(glosses: string[], language: Language): string[] {
  return glosses.map((g) => localizeSign(g, language))
}

export function languageDisplayName(language: Language): string {
  return LANGUAGE_LABELS[language]
}
