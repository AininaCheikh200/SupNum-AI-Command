import type { ReactNode } from 'react'

interface ArtProps {
  kind: string
  accent: string
  label: string
}

const shapes: Record<string, (accent: string) => ReactNode> = {
  socks: (accent) => (
    <>
      <path d="M40 18h22v44c0 10 8 16 18 16s16 6 16 14-8 14-18 14H62c-12 0-22-8-22-20V18z" fill={accent} opacity="0.9" />
      <path d="M40 30h22M40 42h22" stroke="#fff" strokeWidth="3" opacity="0.5" />
    </>
  ),
  bike: (accent) => (
    <>
      <circle cx="44" cy="104" r="26" fill="none" stroke={accent} strokeWidth="5" />
      <circle cx="146" cy="104" r="26" fill="none" stroke={accent} strokeWidth="5" />
      <path d="M44 104l30-46h40l32 46M74 58l30 46H44M104 58l8-14h18" fill="none" stroke={accent} strokeWidth="5" strokeLinecap="round" />
    </>
  ),
  ball: (accent) => (
    <>
      <circle cx="95" cy="72" r="46" fill={accent} />
      <path d="M95 26l18 22-8 26H85l-8-26 18-22z" fill="#fff" opacity="0.85" />
      <path d="M60 50l17 2M130 50l-17 2M68 104l14-14M122 104l-14-14" stroke="#fff" strokeWidth="4" opacity="0.7" />
    </>
  ),
  tent: (accent) => (
    <>
      <path d="M95 20L30 118h130L95 20z" fill={accent} />
      <path d="M95 44l-26 74h52L95 44z" fill="#fff" opacity="0.35" />
      <path d="M95 20v98" stroke="#fff" strokeWidth="3" opacity="0.6" />
    </>
  ),
  kayak: (accent) => (
    <>
      <path d="M20 74c30-20 120-20 150 0-30 20-120 20-150 0z" fill={accent} />
      <ellipse cx="95" cy="74" rx="22" ry="9" fill="#fff" opacity="0.5" />
      <path d="M95 40v68" stroke={accent} strokeWidth="4" />
    </>
  ),
}

export function ProductArt({ kind, accent, label }: ArtProps) {
  const draw = shapes[kind] ?? shapes.ball!
  return (
    <svg className="art" viewBox="0 0 190 150" role="img" aria-label={label}>
      {draw(accent)}
    </svg>
  )
}
