import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { getItinerary, moveActivity, reorderActivities, saveActivity } from '../lib/api'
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

function ActivityCard({ activity, currency, onEdit, index, count, busy, onMove, onDrag, onDrop }: { activity: Activity; currency: string; onEdit: () => void; index: number; count: number; busy: boolean; onMove: (position: number) => void; onDrag: () => void; onDrop: () => void }) {
  const category = categories[activity.category] ?? categories.other
  return <li draggable={!busy} onDragStart={onDrag} onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); onDrop() }} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"><article className="flex gap-4">
    <span aria-hidden="true" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-xl text-ocean">{category.icon}</span>
    <div className="min-w-0"><p className="text-xs font-bold uppercase tracking-wider text-ocean">{category.label}</p><h3 className="mt-1 break-words text-lg font-semibold">{activity.title}</h3>
      {(activity.start_time || activity.end_time) && <p className="mt-2 text-sm text-slate-600">{activity.start_time?.slice(0, 5) ?? 'Start unspecified'}{activity.end_time && ` – ${activity.end_time.slice(0, 5)}`}</p>}
      {activity.notes && <p className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-600">{activity.notes}</p>}
      {activity.cost_minor !== null && <p className="mt-2 text-sm font-medium">{formatCost(activity.cost_minor, currency)}</p>}
      <button type="button" disabled={busy} onClick={onEdit} aria-label={`Edit ${activity.title}`} className="mt-3 font-semibold text-ocean underline">Edit activity</button>
      <div className="mt-3 flex gap-3"><button type="button" disabled={busy || index === 0} onClick={() => onMove(index - 1)} aria-label={`Move ${activity.title} up`} className="font-semibold text-ocean underline disabled:opacity-40">Move up</button><button type="button" disabled={busy || index === count - 1} onClick={() => onMove(index + 1)} aria-label={`Move ${activity.title} down`} className="font-semibold text-ocean underline disabled:opacity-40">Move down</button></div>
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
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const refs = useRef<(HTMLButtonElement | null)[]>([])
  const drag = useRef<{ dayId: number; activityId: number } | null>(null)
  const pending = useRef(false)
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
  async function relocate(sourceId: number, activityId: number, targetId: number, position: number) {
    if (!data || pending.current || drawer) return
    const source = data.days.find((day) => day.id === sourceId)
    const target = data.days.find((day) => day.id === targetId)
    const activity = source?.activities.find((item) => item.id === activityId)
    if (!source || !target || !activity) return
    const remaining = source.activities.filter((item) => item.id !== activityId)
    const nextTarget = sourceId === targetId ? remaining : [...target.activities]
    const insertAt = Math.max(0, Math.min(position, nextTarget.length))
    nextTarget.splice(insertAt, 0, { ...activity, day_id: targetId })
    if (sourceId === targetId && source.activities.every((item, index) => item.id === nextTarget[index].id)) return
    const normalize = (items: Activity[]) => items.map((item, index) => ({ ...item, position: index }))
    const previous = data
    const updated = { ...data, days: data.days.map((day) => day.id === targetId ? { ...day, activities: normalize(nextTarget) } : day.id === sourceId ? { ...day, activities: normalize(remaining) } : day) }
    pending.current = true
    setBusy(true); setMessage('Saving activity order…'); setData(updated)
    try {
      if (sourceId === targetId) await reorderActivities(Number(tripId), sourceId, nextTarget.map((item) => item.id))
      else await moveActivity(Number(tripId), activityId, targetId, insertAt)
      setMessage(`${activity.title} moved successfully.`)
    } catch {
      setData(previous)
      setMessage('Could not save the move; the previous order was restored. Reload to check the latest saved itinerary before retrying.')
    } finally { pending.current = false; setBusy(false) }
  }
  return <section className="space-y-6"><Link to="/" className="font-semibold text-ocean underline focus-visible:outline focus-visible:outline-2">← Back to journeys</Link>
    {status === 'loading' && <p role="status">Loading itinerary…</p>}
    {status === 'error' && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 p-6 text-red-900"><p>We couldn’t load this itinerary. It may be unavailable or you may not have access.</p><button type="button" className="mt-3 font-semibold underline" onClick={() => setAttempt((value) => value + 1)}>Try again</button></div>}
    {status === 'ready' && data && <><header><p className="text-xs font-bold uppercase tracking-widest text-ocean">Your itinerary</p><h1 className="mt-2 break-words text-3xl font-semibold">{data.title}</h1><p className="mt-2 text-slate-600">{data.destination}</p></header>
      {data.days.length === 0 ? <p>No itinerary days yet.</p> : <><p className="text-sm text-slate-600">Drag activities onto another activity or day tab. Use move buttons and the day selector for keyboard access.</p><div role="tablist" aria-label="Itinerary days" className="flex gap-2 overflow-x-auto border-b border-slate-200">{data.days.map((day, index) => <button key={day.id} ref={(node) => { refs.current[index] = node }} role="tab" type="button" id={`day-tab-${day.id}`} aria-controls={`day-panel-${day.id}`} aria-selected={selected === index} tabIndex={selected === index ? 0 : -1} onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); if (drag.current) void relocate(drag.current.dayId, drag.current.activityId, day.id, day.activities.length); drag.current = null }} onClick={() => setSelected(index)} onKeyDown={(event) => onKey(event, index)} className={`shrink-0 border-b-2 px-4 py-3 text-left text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-ocean ${selected === index ? 'border-ocean text-ocean' : 'border-transparent text-slate-600'}`}><span className="block font-semibold">Day {index + 1}</span><span>{dateLabel(day.date)}</span></button>)}</div>
      {data.days.map((day, index) => <div key={day.id} role="tabpanel" id={`day-panel-${day.id}`} aria-labelledby={`day-tab-${day.id}`} hidden={selected !== index} tabIndex={0} className="focus-visible:outline focus-visible:outline-2 focus-visible:outline-ocean">{selected === index && <><button type="button" disabled={busy} onClick={() => setDrawer({ dayId: day.id })} className="mb-4 rounded-lg bg-ocean px-4 py-2 font-semibold text-white disabled:opacity-40">Add activity</button>{day.activities.length === 0 ? <p className="rounded-2xl bg-slate-50 p-6 text-slate-600">No activities planned for this day yet.</p> : <ul className="grid gap-3">{day.activities.map((activity, activityIndex) => <ActivityCard key={activity.id} activity={activity} currency={data.currency} onEdit={() => setDrawer({ dayId: day.id, activity })} index={activityIndex} count={day.activities.length} busy={busy} onMove={(position) => { void relocate(day.id, activity.id, day.id, position) }} onDrag={() => { drag.current = { dayId: day.id, activityId: activity.id } }} onDrop={() => { if (drag.current) void relocate(drag.current.dayId, drag.current.activityId, day.id, activityIndex); drag.current = null }} />)}</ul>}{day.activities.map((activity) => data.days.length > 1 && <label key={activity.id} className="mt-3 block text-sm">Move {activity.title} to day <select aria-label={`Move ${activity.title} to day`} value="" disabled={busy} onChange={(event) => { const target = data.days.find((item) => item.id === Number(event.target.value)); if (target) void relocate(day.id, activity.id, target.id, target.activities.length) }} className="ml-2 rounded border border-slate-300 p-2"><option value="">Choose day</option>{data.days.map((target, targetIndex) => target.id !== day.id && <option key={target.id} value={target.id}>Day {targetIndex + 1} — {dateLabel(target.date)}</option>)}</select></label>)}</>}</div>)}</>}
      {drawer && <ActivityDrawer activity={drawer.activity} currency={data.currency} onClose={() => setDrawer(null)} onSave={save} />}
      <p role="status" aria-live="polite" className="text-slate-600">{message}</p>
    </>}
  </section>
}