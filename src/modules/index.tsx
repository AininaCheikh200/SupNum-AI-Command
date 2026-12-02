import { useState } from 'react'
import type { ReactNode } from 'react'
import { careSteps } from '../lib/care'
import { comfortLabel, comfortOf } from '../lib/comfort'
import { planConditions, type Weather } from '../lib/conditions'
import { planPaddle, type Wind } from '../lib/paddle'
import { recommendFrameSize } from '../lib/frameSize'
import { computeGearing } from '../lib/gearing'
import { recommendSockSize, shoeSizeToFootLength, type FootShape } from '../lib/sizeFinder'
import { compareToBaseline } from '../lib/specCompare'
import { terrainScores, type TerrainAxis } from '../lib/terrain'
import { computeTyrePressure, type Surface } from '../lib/tyrePressure'
import { computeWeekBundle } from '../lib/weekBundle'
import { nationalTheme } from '../theme/national.config'
import type { Level, Persona, Product } from '../types'
import { Button, LiveResult, NumberField, Panel, SelectField } from './ui'

export interface ModuleContext {
  product: Product
  persona: Persona
  level: Level
}

export interface ModuleDef {
  id: string
  title: string
  priority: number
  applies: (context: ModuleContext) => boolean
  Component: (context: ModuleContext) => ReactNode
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Valeur invalide.'
}

function SizeFinder({ product }: ModuleContext) {
  const [foot, setFoot] = useState(25)
  const [shape, setShape] = useState<FootShape>('standard')
  let body: ReactNode
  try {
    const result = recommendSockSize(foot, shape)
    body = (
      <>
        <p className="result__value">
          Pointure <strong>{result.size}</strong> EU
        </p>
        <p className="result__range">Plage confortable : {result.range[0]}–{result.range[1]}</p>
        <p>{result.explanation}</p>
        <p className="muted">Repère : une pointure {result.size + 2} correspond à environ {shoeSizeToFootLength(result.size + 2)} cm de pied.</p>
      </>
    )
  } catch (error) {
    body = <LiveResult error={errorMessage(error)} />
  }
  return (
    <Panel title="Trouver sa taille" hint={`Chaussettes ${product.brand} — mesurez le pied, pas la chaussure.`}>
      <div className="fields">
        <NumberField id="sock-foot" label="Longueur de pied" value={foot} onChange={setFoot} min={15} max={35} step={0.5} unit="cm" />
        <SelectField
          id="sock-shape"
          label="Forme du pied"
          value={shape}
          onChange={setShape}
          options={[
            { value: 'etroit', label: 'Étroit' },
            { value: 'standard', label: 'Standard' },
            { value: 'large', label: 'Large' },
          ]}
        />
      </div>
      <LiveResult>{body}</LiveResult>
    </Panel>
  )
}

function CareGuide({ product }: ModuleContext) {
  const material = product.specs.find((spec) => /matière|surface/i.test(spec.label))?.value ?? product.category
  return (
    <Panel title="Bien l’entretenir" hint="Quatre gestes suffisent pour garder la maille souple.">
      <ul className="care">
        {careSteps(material).map((step) => (
          <li key={step.title}>
            <span aria-hidden="true" className="care__icon">{step.icon}</span>
            <div>
              <strong>{step.title}</strong>
              <p>{step.detail}</p>
            </div>
          </li>
        ))}
      </ul>
    </Panel>
  )
}

function WeekBundle() {
  const [sessions, setSessions] = useState(3)
  let body: ReactNode
  try {
    const result = computeWeekBundle(sessions)
    body = (
      <>
        <p className="result__value">
          <strong>{result.pairs}</strong> paires
        </p>
        <p>{result.summary}</p>
      </>
    )
  } catch (error) {
    body = <LiveResult error={errorMessage(error)} />
  }
  return (
    <Panel title="La semaine en paires" hint="Combien de paires pour ne jamais courir avec une chaussette humide ?">
      <NumberField id="week-sessions" label="Séances par semaine" value={sessions} onChange={setSessions} min={1} max={14} unit="séances" />
      <LiveResult>{body}</LiveResult>
    </Panel>
  )
}

function ComfortMeter({ product }: ModuleContext) {
  const value = comfortOf(product)
  const radius = 54
  const circumference = Math.PI * radius
  const offset = circumference * (1 - value / 100)
  return (
    <Panel title="Confort ressenti" hint={comfortLabel(value)}>
      <div className="gauge">
        <svg viewBox="0 0 140 80" role="img" aria-label={`Confort ${value} sur 100`}>
          <path d="M16 70 A54 54 0 0 1 124 70" className="gauge__track" />
          <path
            d="M16 70 A54 54 0 0 1 124 70"
            className="gauge__fill"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
          />
        </svg>
        <p className="gauge__value">
          {value}
          <span>/100</span>
        </p>
      </div>
      <p className="muted">Score calculé à partir des données d’amorti et de matière du produit de démonstration.</p>
    </Panel>
  )
}

function FrameSize() {
  const [height, setHeight] = useState(178)
  const [inseam, setInseam] = useState(84)
  let body: ReactNode
  try {
    const result = recommendFrameSize(height, inseam)
    body = (
      <>
        <p className="result__value">
          Cadre <strong>{result.frameCm} cm</strong>
        </p>
        <p className="result__range">Plage : {result.range[0]}–{result.range[1]} cm</p>
        <p className="mono">{result.formula}</p>
        <p>{result.explanation}</p>
      </>
    )
  } catch (error) {
    body = <LiveResult error={errorMessage(error)} />
  }
  return (
    <Panel title="Choisir sa taille de cadre" hint="La formule gravel utilise l’entrejambe, pas la taille totale.">
      <div className="fields">
        <NumberField id="frame-height" label="Taille du cycliste" value={height} onChange={setHeight} min={140} max={210} unit="cm" />
        <NumberField id="frame-inseam" label="Entrejambe" value={inseam} onChange={setInseam} min={60} max={110} unit="cm" />
      </div>
      <LiveResult>{body}</LiveResult>
    </Panel>
  )
}

function TyrePressure() {
  const [rider, setRider] = useState(75)
  const [bike, setBike] = useState(10)
  const [width, setWidth] = useState(40)
  const [surface, setSurface] = useState<Surface>('gravel')
  let body: ReactNode
  try {
    const result = computeTyrePressure(rider, bike, width, surface)
    body = (
      <>
        <p className="result__value">
          Avant <strong>{result.frontBar} bar</strong> ({result.frontPsi} psi)
        </p>
        <p className="result__value">
          Arrière <strong>{result.rearBar} bar</strong> ({result.rearPsi} psi)
        </p>
        {result.warning ? <p className="result__warning">{result.warning}</p> : null}
        <p className="muted">Mesurez à froid, vélo au sol, et ajustez par pas de 0,1 bar.</p>
      </>
    )
  } catch (error) {
    body = <LiveResult error={errorMessage(error)} />
  }
  return (
    <Panel title="Pression des pneus" hint="Le bon compromis entre rendement et accroche.">
      <div className="fields">
        <NumberField id="tyre-rider" label="Poids cycliste" value={rider} onChange={setRider} min={30} max={150} unit="kg" />
        <NumberField id="tyre-bike" label="Poids vélo" value={bike} onChange={setBike} min={5} max={30} unit="kg" />
        <NumberField id="tyre-width" label="Largeur pneu" value={width} onChange={setWidth} min={23} max={60} unit="mm" />
        <SelectField
          id="tyre-surface"
          label="Terrain"
          value={surface}
          onChange={setSurface}
          options={[
            { value: 'tarmac', label: 'Bitume' },
            { value: 'gravel', label: 'Gravel' },
            { value: 'mud', label: 'Boue' },
          ]}
        />
      </div>
      <LiveResult>{body}</LiveResult>
    </Panel>
  )
}

function Gearing({ product }: ModuleContext) {
  const chainring = typeof product.data.chainring === 'number' ? product.data.chainring : 40
  const cassette = Array.isArray(product.data.cassette) ? product.data.cassette : []
  const circumference = typeof product.data.wheelCircumferenceM === 'number' ? product.data.wheelCircumferenceM : 2.15
  const [cadence, setCadence] = useState(80)
  let body: ReactNode
  try {
    const rows = computeGearing(chainring, cassette, cadence, circumference)
    body = (
      <table className="table">
        <caption className="sr-only">Vitesses théoriques par pignon</caption>
        <thead>
          <tr>
            <th scope="col">Pignon</th>
            <th scope="col">Développement</th>
            <th scope="col">Vitesse</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.cog}>
              <td>{row.cog} dents</td>
              <td>{row.developmentM} m</td>
              <td>{row.speedKmh} km/h</td>
            </tr>
          ))}
        </tbody>
      </table>
    )
  } catch (error) {
    body = <LiveResult error={errorMessage(error)} />
  }
  return (
    <Panel title="Développement et vitesses" hint={`Plateau ${chainring} dents, roue ${circumference} m.`}>
      <NumberField id="gear-cadence" label="Cadence" value={cadence} onChange={setCadence} min={40} max={140} unit="tr/min" />
      <LiveResult>{body}</LiveResult>
    </Panel>
  )
}

const AXIS_LABEL: Record<TerrainAxis, string> = {
  route: 'Route',
  gravel: 'Gravel',
  boue: 'Boue',
  montagne: 'Montagne',
  ville: 'Ville',
  confort: 'Confort',
}

function TerrainRadar({ product }: ModuleContext) {
  const points = terrainScores(product)
  const center = 90
  const radius = 68
  const coords = points.map((point, index) => {
    const angle = (Math.PI * 2 * index) / points.length - Math.PI / 2
    const r = (point.value / 100) * radius
    return `${center + Math.cos(angle) * r},${center + Math.sin(angle) * r}`
  })
  const grid = [0.33, 0.66, 1].map((factor) =>
    points
      .map((_, index) => {
        const angle = (Math.PI * 2 * index) / points.length - Math.PI / 2
        return `${center + Math.cos(angle) * radius * factor},${center + Math.sin(angle) * radius * factor}`
      })
      .join(' '),
  )
  return (
    <Panel title="Radar des terrains" hint="Lecture directe des données produit, sans bibliothèque de graphiques.">
      <div className="radar">
        <svg viewBox="0 0 180 180" role="img" aria-label={points.map((point) => `${AXIS_LABEL[point.axis]} ${point.value}`).join(', ')}>
          {grid.map((polygon) => (
            <polygon key={polygon} points={polygon} className="radar__grid" />
          ))}
          {points.map((point, index) => {
            const angle = (Math.PI * 2 * index) / points.length - Math.PI / 2
            return (
              <line
                key={point.axis}
                x1={center}
                y1={center}
                x2={center + Math.cos(angle) * radius}
                y2={center + Math.sin(angle) * radius}
                className="radar__axis"
              />
            )
          })}
          <polygon points={coords.join(' ')} className="radar__shape" />
        </svg>
        <ul className="radar__legend">
          {points.map((point) => (
            <li key={point.axis}>
              <span>{AXIS_LABEL[point.axis]}</span>
              <strong>{point.value}</strong>
            </li>
          ))}
        </ul>
      </div>
    </Panel>
  )
}

function SpecCompare({ product }: ModuleContext) {
  const rows = compareToBaseline(product)
  return (
    <Panel title="Face à la référence" hint="Écart avec un produit moyen de la même catégorie (données de démonstration).">
      <ul className="compare">
        {rows.map((row) => (
          <li key={row.label}>
            <div className="compare__head">
              <span>{row.label}</span>
              <strong className={row.deltaPct === 0 ? '' : row.deltaPct > 0 ? 'up' : 'down'}>
                {row.deltaPct > 0 ? '+' : ''}
                {row.deltaPct} %
              </strong>
            </div>
            <div className="compare__bars">
              <span className="compare__bar" style={{ width: '100%' }} aria-hidden="true" />
              <span className="compare__bar compare__bar--base" style={{ width: `${Math.min(100, Math.max(4, 50 + row.deltaPct / 4))}%` }} aria-hidden="true" />
            </div>
            <p className="muted">
              {row.value} contre {row.baseline}
            </p>
          </li>
        ))}
      </ul>
    </Panel>
  )
}

function BeginnerTips({ persona }: ModuleContext) {
  const kid = persona.audience === 'kid'
  const tips = kid
    ? ['Jouer pieds nus ou en chaussettes pour sentir le ballon.', 'Commencer à deux, à trois mètres, sans force.', 'Gonfler légèrement : un ballon souple fait moins mal.']
    : ['Première sortie courte : 20 minutes suffisent.', 'Vérifiez les pressions et la hauteur de selle avant de partir.', 'Emportez de l’eau, même pour une heure.']
  return (
    <Panel title={kid ? 'Premiers pas' : 'Conseils de départ'} hint="Trois repères, pas plus.">
      <ul className="tips">
        {tips.map((tip) => (
          <li key={tip}>{tip}</li>
        ))}
      </ul>
    </Panel>
  )
}

function ExpertNotes({ product }: ModuleContext) {
  const numeric = product.specs.filter((spec) => spec.numeric !== undefined)
  return (
    <Panel title="Notes d’expert" hint="Tolérances, entretien, conditions d’usage.">
      <ul className="notes">
        <li>Contrôler le couple de serrage des axes avant chaque sortie longue.</li>
        <li>Remplacer les pièces d’usure selon les intervalles du fabricant, pas au ressenti.</li>
        {numeric.slice(0, 3).map((spec) => (
          <li key={spec.label}>
            {spec.label} : {spec.value} {spec.unit ?? ''} — valeur de démonstration à vérifier sur la fiche officielle.
          </li>
        ))}
      </ul>
    </Panel>
  )
}

function WeatherPlanner({ product }: { product: Product }) {
  const waterproof = typeof product.data.waterproofMm === 'number' ? product.data.waterproofMm : 0
  const capacity = typeof product.data.capacity === 'number' ? product.data.capacity : 1
  const [weather, setWeather] = useState<Weather>('sec')
  const [hours, setHours] = useState(8)
  const [people, setPeople] = useState(1)
  let body: ReactNode
  try {
    const result = planConditions(weather, hours, waterproof, capacity, people)
    body = (
      <>
        <p className={`verdict verdict--${result.verdict.replace('é', 'e')}`}>{result.verdict}</p>
        <p>{result.explanation}</p>
        <ul className="checklist">
          {result.checklist.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </>
    )
  } catch (error) {
    body = <LiveResult error={errorMessage(error)} />
  }
  return (
    <Panel title="Planifier la sortie" hint="Météo, durée, nombre de personnes : le verdict s’adapte.">
      <div className="fields">
        <SelectField
          id="cond-weather"
          label="Météo"
          value={weather}
          onChange={setWeather}
          options={[
            { value: 'sec', label: 'Sec' },
            { value: 'pluie', label: 'Pluie' },
            { value: 'froid', label: 'Froid' },
            { value: 'chaud', label: 'Chaud' },
          ]}
        />
        <NumberField id="cond-hours" label="Durée" value={hours} onChange={setHours} min={1} max={72} unit="h" />
        <NumberField id="cond-people" label="Personnes" value={people} onChange={setPeople} min={1} max={12} />
      </div>
      <LiveResult>{body}</LiveResult>
    </Panel>
  )
}

function PaddlePlanner({ product }: { product: Product }) {
  const maxLoad = typeof product.data.maxLoadKg === 'number' ? product.data.maxLoadKg : 100
  const [wind, setWind] = useState<Wind>('calme')
  const [hours, setHours] = useState(2)
  const [load, setLoad] = useState(85)
  let body: ReactNode
  try {
    const result = planPaddle(wind, hours, load, maxLoad)
    body = (
      <>
        <p className={`verdict verdict--${result.verdict.replace('é', 'e')}`}>{result.verdict}</p>
        <p>{result.explanation}</p>
        <ul className="checklist">
          {result.checklist.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </>
    )
  } catch (error) {
    body = <LiveResult error={errorMessage(error)} />
  }
  return (
    <Panel title="Préparer la navigation" hint="Vent, durée et charge embarquée : le verdict s’adapte.">
      <div className="fields">
        <SelectField
          id="paddle-wind"
          label="Vent"
          value={wind}
          onChange={setWind}
          options={[
            { value: 'calme', label: 'Calme' },
            { value: 'modere', label: 'Modéré' },
            { value: 'fort', label: 'Fort' },
          ]}
        />
        <NumberField id="paddle-hours" label="Durée" value={hours} onChange={setHours} min={1} max={8} unit="h" />
        <NumberField id="paddle-load" label="Charge embarquée" value={load} onChange={setLoad} min={0} max={200} unit="kg" />
      </div>
      <LiveResult>{body}</LiveResult>
    </Panel>
  )
}

function ConditionsPlanner({ product }: ModuleContext) {
  if (typeof product.data.waterproofMm === 'number') return <WeatherPlanner product={product} />
  return <PaddlePlanner product={product} />
}

function ThemeElan() {
  const choices: string[] = [...nationalTheme.slotCopy.choices]
  const [choice, setChoice] = useState<string>(choices[0] ?? '')
  const index = choices.indexOf(choice)
  const lines = [
    'Vous découvrez : la page met en avant l’essentiel et un seul geste à essayer.',
    'Vous progressez : la page ajoute les repères de régularité et les outils de mesure.',
    'Vous repoussez vos limites : la page déplie les specs, les tolérances et les conditions d’usage.',
  ]
  return (
    <Panel title={nationalTheme.slotCopy.title} hint={nationalTheme.slotCopy.body}>
      <div className="choices" role="group" aria-label="Choisir son élan">
        {nationalTheme.slotCopy.choices.map((option) => (
          <Button key={option} onClick={() => setChoice(option)}>
            {option}
          </Button>
        ))}
      </div>
      <LiveResult>
        <p>
          <strong>{choice}</strong> — {lines[index] ?? lines[0]}
        </p>
      </LiveResult>
    </Panel>
  )
}

export const modules: ModuleDef[] = [
  {
    id: 'theme-elan',
    title: 'Élan du jour',
    priority: 5,
    applies: () => nationalTheme.moduleEnabled,
    Component: ThemeElan,
  },
  {
    id: 'comfort',
    title: 'Confort',
    priority: 10,
    applies: ({ product }) => typeof product.data.comfort === 'number',
    Component: ComfortMeter,
  },
  {
    id: 'size-finder',
    title: 'Taille',
    priority: 20,
    applies: ({ product }) => product.category === 'chaussettes',
    Component: SizeFinder,
  },
  {
    id: 'week-bundle',
    title: 'Semaine',
    priority: 30,
    applies: ({ product }) => product.category === 'chaussettes',
    Component: WeekBundle,
  },
  {
    id: 'care',
    title: 'Entretien',
    priority: 40,
    applies: ({ product }) => product.category === 'chaussettes' || /textile/i.test(product.specs.map((s) => s.value).join(' ')),
    Component: CareGuide,
  },
  {
    id: 'frame-size',
    title: 'Cadre',
    priority: 20,
    applies: ({ product }) => product.category === 'vélo',
    Component: FrameSize,
  },
  {
    id: 'tyre-pressure',
    title: 'Pression',
    priority: 30,
    applies: ({ product }) => product.category === 'vélo',
    Component: TyrePressure,
  },
  {
    id: 'gearing',
    title: 'Transmission',
    priority: 40,
    applies: ({ product }) => Array.isArray(product.data.cassette),
    Component: Gearing,
  },
  {
    id: 'terrain-radar',
    title: 'Terrains',
    priority: 50,
    applies: ({ product }) => product.usage.environment !== 'eau',
    Component: TerrainRadar,
  },
  {
    id: 'conditions',
    title: 'Conditions',
    priority: 60,
    applies: ({ product }) => ['montagne', 'eau'].includes(product.usage.environment),
    Component: ConditionsPlanner,
  },
  {
    id: 'spec-compare',
    title: 'Comparaison',
    priority: 70,
    applies: ({ product }) => compareToBaseline(product).length > 0,
    Component: SpecCompare,
  },
  {
    id: 'beginner-tips',
    title: 'Débuter',
    priority: 80,
    applies: ({ persona }) => persona.audience === 'kid' || persona.audience === 'beginner',
    Component: BeginnerTips,
  },
  {
    id: 'expert-notes',
    title: 'Expertise',
    priority: 85,
    applies: ({ persona }) => persona.depth === 3,
    Component: ExpertNotes,
  },
]

export function activeModules(context: ModuleContext): ModuleDef[] {
  return modules.filter((module) => module.applies(context)).sort((a, b) => a.priority - b.priority)
}
