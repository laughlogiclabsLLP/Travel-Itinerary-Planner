import { createContext, useContext, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { getFeatures } from '../lib/api'
import type { Features } from '../lib/api'

type FeaturesState = { features: Features; loading: boolean; error: boolean }
const FeaturesContext = createContext<FeaturesState | null>(null)
export function FeaturesProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<FeaturesState>({ features: {}, loading: true, error: false })
  const request = useRef<ReturnType<typeof getFeatures> | null>(null)
  useEffect(() => {
    let active = true
    request.current ??= getFeatures()
    request.current.then((features) => { if (active) setState({ features, loading: false, error: false }) })
      .catch(() => { if (active) setState({ features: {}, loading: false, error: true }) })
    return () => { active = false }
  }, [])
  return <FeaturesContext.Provider value={state}>{children}</FeaturesContext.Provider>
}
export function useFeatures() {
  const context = useContext(FeaturesContext)
  if (!context) throw new Error('useFeatures requires FeaturesProvider')
  return context
}