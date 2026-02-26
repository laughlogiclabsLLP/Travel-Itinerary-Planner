import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { getAllTrips, saveTrip } from '../lib/api'
import type { Trip, TripInput } from '../lib/api'
import { EmptyState } from './ui/EmptyState'
import { TripForm } from './TripForm'

const tabs = ['Upcoming', 'Past', 'Draft'] as const
type Tab = typeof tabs[number]

function todayDate(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}
function daysBetween(start: string, end: string): number {
  return Math.round((Date.parse(`${end}T00:00:00Z`) - Date.parse(`${start}T00:00:00Z`)) / 86400000)
}
function formatDate(date: string): string {
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }).format(new Date(`${date}T00:00:00Z`))
}
function group(trip: Trip, today: string): Tab {
  if (trip.status === 'draft') return 'Draft'
  return trip.end_date < today ? 'Past' : 'Upcoming'
}
function countdown(trip: Trip, today: string): string {
  if (trip.status === 'draft') return 'Draft itinerary'
  if (trip.end_date < today) return 'Completed'
  const days = daysBetween(today, trip.start_date)
  if (days < 0) return 'Trip in progress'
  if (days === 0) return 'Starts today'
  return `${days} ${days === 1 ? 'day' : 'days'} to go`
}

export function Dashboard({ userId }: { userId: number }) {
  return <UserDashboard key={userId} userId={userId} />
}

function UserDashboard({ userId }: { userId: number }) {
  const [tab, setTab] = useState<Tab>('Upcoming')
  const [trips, setTrips] = useState<Trip[]>([])
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading')
  const [attempt, setAttempt] = useState(0)
  const [today, setToday] = useState(todayDate)
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([])
  const createRef = useRef<HTMLButtonElement>(null)
  const editRefs = useRef(new Map<number, HTMLButtonElement>())
  const pendingFocus = useRef<number | 'create' | null>(null)
  const activeRequest = useRef(false)
  const requestGeneration = useRef(0)
  const [form, setForm] = useState<Trip | 'create' | null>(null)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [notice, setNotice] = useState('')
  useLayoutEffect(() => {
    if (form !== null || saving || pendingFocus.current === null) return
    const target = pendingFocus.current
    pendingFocus.current = null
    if (target === 'create') createRef.current?.focus()
    else (editRefs.current.get(target) ?? tabRefs.current[tabs.indexOf(tab)])?.focus()
  }, [form, saving, tab, trips])
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>
    function refreshDate() {
      clearTimeout(timer)
      setToday(todayDate())
      const now = new Date()
      const midnight = new Date(now)
      midnight.setHours(24, 0, 0, 0)
      timer = setTimeout(refreshDate, midnight.getTime() - now.getTime())
    }
    refreshDate()
    window.addEventListener('focus', refreshDate)
    document.addEventListener('visibilitychange', refreshDate)
    return () => {
      clearTimeout(timer)
      window.removeEventListener('focus', refreshDate)
      document.removeEventListener('visibilitychange', refreshDate)
    }
  }, [])
  useEffect(() => {
    const controller = new AbortController()
    requestGeneration.current++
    activeRequest.current = false
    setForm(null)
    setSaving(false)
    setSaveError(null)
    setNotice('')
    setStatus('loading')
    setTrips([])
    void getAllTrips(controller.signal).then((result) => {
      if (!controller.signal.aborted) { setTrips(result); setStatus('ready') }
    }).catch(() => {
      if (!controller.signal.aborted) setStatus('error')
    })
    return () => { controller.abort(); requestGeneration.current++ }
  }, [userId, attempt])

  const visible = trips.filter((trip) => group(trip, today) === tab)
  function closeForm() {
    pendingFocus.current = form === 'create' ? 'create' : form?.id ?? null
    setForm(null)
    setSaveError(null)
  }
  async function submitTrip(data: TripInput) {
    if (activeRequest.current || form === null) return
    activeRequest.current = true
    const generation = requestGeneration.current
    const original = form === 'create' ? null : form
    const optimistic: Trip = { ...data, id: original?.id ?? -1 }
    const previousTab = tab
    const optimisticTab = group(optimistic, today)
    setSaving(true)
    setSaveError(null)
    setNotice('Saving trip…')
    setTrips((current) => original ? current.map((trip) => trip.id === original.id ? optimistic : trip) : [...current, optimistic])
    setTab(optimisticTab)
    try {
      const saved = await saveTrip(data, original?.id)
      if (requestGeneration.current !== generation) return
      setTrips((current) => current.map((trip) => trip.id === optimistic.id ? saved : trip))
      setTab((current) => current === optimisticTab ? group(saved, today) : current)
      setNotice('Trip saved.')
      closeForm()
    } catch {
      if (requestGeneration.current !== generation) return
      setTrips((current) => original ? current.map((trip) => trip.id === original.id ? original : trip) : current.filter((trip) => trip.id !== optimistic.id))
      setTab((current) => current === optimisticTab ? previousTab : current)
      setNotice('')
      setSaveError('Could not save your trip. Your changes are still here; please try again.')
    } finally {
      if (requestGeneration.current === generation) { activeRequest.current = false; setSaving(false) }
    }
  }
  function onTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    let next = index
    if (event.key === 'ArrowRight') next = (index + 1) % tabs.length
    else if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length
    else if (event.key === 'Home') next = 0
    else if (event.key === 'End') next = tabs.length - 1
    else return
    event.preventDefault()
    setTab(tabs[next])
    tabRefs.current[next]?.focus()
  }

  return <section aria-labelledby="trips-title">
    <div className="mb-6"><p className="text-xs font-bold uppercase tracking-[0.2em] text-ocean">Your space</p><h2 id="trips-title" className="mt-2 text-2xl font-semibold tracking-tight">Your journeys</h2><p className="mt-1 text-sm text-slate-600">All your plans, together in one place.</p><button ref={createRef} type="button" disabled={status !== 'ready' || saving || form !== null} onClick={() => { setNotice(''); setForm('create') }} className="mt-4 rounded-lg bg-ocean px-4 py-2 font-semibold text-white disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ocean">Create trip</button></div>
    <p role="status" aria-live="polite" className="mb-2 text-sm text-slate-600">{notice}</p>
    {form !== null && <TripForm trip={form === 'create' ? null : form} saving={saving} error={saveError} onSave={submitTrip} onCancel={closeForm} />}
    <div role="tablist" aria-label="Trip categories" className="flex gap-2 overflow-x-auto border-b border-slate-200">
      {tabs.map((name, index) => <button key={name} ref={(node) => { tabRefs.current[index] = node }} id={`tab-${name}`} type="button" role="tab" aria-selected={tab === name} aria-controls={`panel-${name}`} tabIndex={tab === name ? 0 : -1} onClick={() => setTab(name)} onKeyDown={(event) => onTabKeyDown(event, index)} className={`border-b-2 px-4 py-3 text-sm font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-ocean ${tab === name ? 'border-ocean text-ocean' : 'border-transparent text-slate-600 hover:text-ocean'}`}>{name}</button>)}
    </div>
    {tabs.map((name) => <div key={name} role="tabpanel" id={`panel-${name}`} aria-labelledby={`tab-${name}`} hidden={tab !== name} tabIndex={0} className="pt-6 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ocean">
      {tab === name && <>
        {status === 'loading' && <div role="status" aria-label="Loading trips"><span className="sr-only">Loading trips</span><div aria-hidden="true" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{[1, 2, 3].map((n) => <div key={n} className="h-48 animate-pulse rounded-2xl bg-slate-200 motion-reduce:animate-none" />)}</div></div>}
        {status === 'error' && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 p-6 text-red-900"><p>We couldn’t load your trips. Please try again.</p><button type="button" onClick={() => setAttempt((value) => value + 1)} className="mt-3 font-semibold underline focus-visible:outline focus-visible:outline-2">Try again</button></div>}
        {status === 'ready' && (visible.length === 0 ? <EmptyState title={`No ${name.toLowerCase()} trips yet`} description="Your journeys will appear here when they’re available." /> : <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{visible.map((trip) => <li key={trip.id} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"><article><p className="text-xs font-bold uppercase tracking-[0.16em] text-ocean">{countdown(trip, today)}</p><h3 className="mt-4 break-words text-xl font-semibold">{trip.title}</h3><p className="mt-1 break-words text-sm text-slate-600">{trip.destination}</p><p className="mt-5 border-t border-slate-100 pt-4 text-sm text-slate-600"><time dateTime={trip.start_date}>{formatDate(trip.start_date)}</time> – <time dateTime={trip.end_date}>{formatDate(trip.end_date)}</time></p>{trip.id > 0 && <a href={`/trips/${trip.id}/itinerary`} aria-label={`View itinerary for ${trip.title}`} className="mt-4 mr-4 inline-block font-semibold text-ocean underline focus-visible:outline focus-visible:outline-2">View itinerary</a>}<button ref={(node) => { if (node) editRefs.current.set(trip.id, node); else editRefs.current.delete(trip.id) }} type="button" aria-label={`Edit ${trip.title}`} disabled={saving || form !== null} onClick={() => { setNotice(''); setForm(trip) }} className="mt-4 font-semibold text-ocean underline disabled:opacity-50 focus-visible:outline focus-visible:outline-2">Edit trip</button></article></li>)}</ul>)}
      </>}
    </div>)}
  </section>
}