import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { getItinerary, saveActivity } from '../lib/api'
import type { Activity, ActivityInput, Itinerary as ItineraryData } from '../lib/api'
import ActivityDrawer from '../components/ActivityDrawer'

const categories: Record<Activity['category'], { icon: string; label: string }> = {
  sightseeing: { icon: '◉', label: 'Sightseeing' },
  food: { icon: '🍴', label: 'Food' },
  transport: { icon: '➜', label: 'Transport' },
  accommodation: { icon: '⌂', label: 'Accommodation' },
  other: { icon: '✦', label: 'Other' },
}

function dateLabel(date: string) {
  return new Intl.DateTimeFormat(undefined, { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }).format(new Date(`${date}T00:00:00Z`))
}

function formatCost(minor: number, currency: string) {
  const formatter = new Intl.NumberFormat(undefined, { style: 'currency', currency })
  const digits = formatter.resolvedOptions().maximumFractionDigits
  if (digits === undefined) throw new Error('Currency precision is unavailable')
  return formatter.format(minor / 10 ** digits)
}

function ActivityCard({ activity, currency, onEdit }: { activity: Activity; currency: string; onEdit: () => void }) {
  const category = categories[activity.category] ?? categories.other
  return <li className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"><article className="flex gap-4">
    <span aria-hidden="true" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-xl text-ocean">{category.icon}</span>
    <div className="min-w-0"><p className="text-xs font-bold uppercase tracking-wider text-ocean">{category.label}</p><h3 className="mt-1 break-words text-lg font-semibold">{activity.title}</h3>
      {(activity.start_time || activity.end_time) && <p className="mt-2 text-sm text-slate-600">{activity.start_time?.slice(0, 5) ?? 'Start unspecified'}{activity.end_time && ` – ${activity.end_time.slice(0, 5)}`}</p>}
      {activity.notes && <p className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-600">{activity.notes}</p>}
      {activity.cost_minor !== null && <p className="mt-2 text-sm font-medium">{formatCost(activity.cost_minor, currency)}</p>}
      <button type="button" onClick={onEdit} aria-label={`Edit ${activity.title}`} className="mt-3 font-semibold text-ocean underline">Edit activity</button>
    </div></article></li>
}

export default function Itinerary() {
  const { tripId = '' } = useParams()
  const { user } = useAuth()
  return <ItineraryView key={`${user?.id}-${tripId}`} tripId={tripId} />
}

function ItineraryView({ tripId }: { tripId: string }) {
  const [data, setData] = useState<ItineraryData | null>(null)
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading')
  const [attempt, setAttempt] = useState(0)
  const [selected, setSelected] = useState(0)
  const [drawer, setDrawer] = useState<{ dayId: number; activity?: Activity } | null>(null)
  const refs = useRef<(HTMLButtonElement | null)[]>([])
  useEffect(() => {
    const controller = new AbortController()
    setStatus('loading')
    setData(null)
    if (!/^[1-9]\d*$/.test(tripId) || !Number.isSafeInteger(Number(tripId))) { setStatus('error'); return () => controller.abort() }
    void getItinerary(Number(tripId), controller.signal).then((result) => {
      if (!controller.signal.aborted) { setData(result); setSelected(0); setStatus('ready') }
    }).catch(() => { if (!controller.signal.aborted) setStatus('error') })
    return () => controller.abort()
  }, [tripId, attempt])
  function onKey(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    if (!data) return
    let next = index
    if (event.key === 'ArrowRight') next = (index + 1) % data.days.length
    else if (event.key === 'ArrowLeft') next = (index + data.days.length - 1) % data.days.length
    else if (event.key === 'Home') next = 0
    else if (event.key === 'End') next = data.days.length - 1
    else return
    event.preventDefault(); setSelected(next); refs.current[next]?.focus()
  }
  async function save(value: ActivityInput) {
    if (!drawer) return
    const saved = await saveActivity(Number(tripId), drawer.dayId, value, drawer.activity?.id)
    setData((current) => current && ({ ...current, days: current.days.map((day) => day.id !== drawer.dayId ? day : {
      ...day, activities: drawer.activity ? day.activities.map((activity) => activity.id === saved.id ? saved : activity) : [...day.activities, saved],
    }) }))
  }
  return <section className="space-y-6"><Link to="/" className="font-semibold text-ocean underline focus-visible:outline focus-visible:outline-2">← Back to journeys</Link>
    {status === 'loading' && <p role="status">Loading itinerary…</p>}
    {status === 'error' && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 p-6 text-red-900"><p>We couldn’t load this itinerary. It may be unavailable or you may not have access.</p><button type="button" className="mt-3 font-semibold underline" onClick={() => setAttempt((value) => value + 1)}>Try again</button></div>}
    {status === 'ready' && data && <><header><p className="text-xs font-bold uppercase tracking-widest text-ocean">Your itinerary</p><h1 className="mt-2 break-words text-3xl font-semibold">{data.title}</h1><p className="mt-2 text-slate-600">{data.destination}</p></header>
      {data.days.length === 0 ? <p>No itinerary days yet.</p> : <><div role="tablist" aria-label="Itinerary days" className="flex gap-2 overflow-x-auto border-b border-slate-200">{data.days.map((day, index) => <button key={day.id} ref={(node) => { refs.current[index] = node }} role="tab" type="button" id={`day-tab-${day.id}`} aria-controls={`day-panel-${day.id}`} aria-selected={selected === index} tabIndex={selected === index ? 0 : -1} onClick={() => setSelected(index)} onKeyDown={(event) => onKey(event, index)} className={`shrink-0 border-b-2 px-4 py-3 text-left text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-ocean ${selected === index ? 'border-ocean text-ocean' : 'border-transparent text-slate-600'}`}><span className="block font-semibold">Day {index + 1}</span><span>{dateLabel(day.date)}</span></button>)}</div>
      {data.days.map((day, index) => <div key={day.id} role="tabpanel" id={`day-panel-${day.id}`} aria-labelledby={`day-tab-${day.id}`} hidden={selected !== index} tabIndex={0} className="focus-visible:outline focus-visible:outline-2 focus-visible:outline-ocean">{selected === index && <><button type="button" onClick={() => setDrawer({ dayId: day.id })} className="mb-4 rounded-lg bg-ocean px-4 py-2 font-semibold text-white">Add activity</button>{day.activities.length === 0 ? <p className="rounded-2xl bg-slate-50 p-6 text-slate-600">No activities planned for this day yet.</p> : <ul className="grid gap-3">{day.activities.map((activity) => <ActivityCard key={activity.id} activity={activity} currency={data.currency} onEdit={() => setDrawer({ dayId: day.id, activity })} />)}</ul>}</>}</div>)}</>}
      {drawer && <ActivityDrawer activity={drawer.activity} currency={data.currency} onClose={() => setDrawer(null)} onSave={save} />}
    </>}
  </section>
}