import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'
import type { Level } from '../types'

interface UiState {
  level: Level
  setLevel: (level: Level) => void
  inspectorOpen: boolean
  setInspectorOpen: (open: boolean) => void
}

const UiContext = createContext<UiState | null>(null)

export function UiProvider({ children }: { children: ReactNode }) {
  const [level, setLevel] = useState<Level>('sportif')
  const [inspectorOpen, setInspectorOpen] = useState(false)
  const value = useMemo(() => ({ level, setLevel, inspectorOpen, setInspectorOpen }), [level, inspectorOpen])
  return <UiContext.Provider value={value}>{children}</UiContext.Provider>
}

export function useUi(): UiState {
  const value = useContext(UiContext)
  if (!value) throw new Error('useUi doit être utilisé dans UiProvider')
  return value
}
