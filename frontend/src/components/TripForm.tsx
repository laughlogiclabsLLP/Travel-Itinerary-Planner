import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import type { Trip, TripInput } from '../lib/api'

const currencies = ['USD', 'EUR', 'GBP', 'CAD', 'AUD', 'JPY', 'INR']
const initial: TripInput = { title: '', destination: '', start_date: '', end_date: '', currency: 'USD', status: 'draft', cover_url: null }
type Errors = Partial<Record<keyof TripInput, string>>

function validDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith('0000')) return false
  const parsed = new Date(`${value}T00:00:00Z`)
  return !Number.isNaN(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value
}

export function TripForm({ trip, saving, error, onSave, onCancel }: {
  trip: Trip | null; saving: boolean; error: string | null
  onSave: (data: TripInput) => void; onCancel: () => void
}) {
  const [values, setValues] = useState<TripInput>(() => trip ? {
    title: trip.title, destination: trip.destination, start_date: trip.start_date,
    end_date: trip.end_date, currency: trip.currency, status: trip.status, cover_url: trip.cover_url,
  } : initial)
  const [otherCurrency, setOtherCurrency] = useState(() => !!trip && !currencies.includes(trip.currency))
  const [errors, setErrors] = useState<Errors>({})
  const heading = useRef<HTMLHeadingElement>(null)
  const summary = useRef<HTMLDivElement>(null)
  useEffect(() => { heading.current?.focus() }, [])
  function change<K extends keyof TripInput>(key: K, value: TripInput[K]) {
    setValues((current) => ({ ...current, [key]: value }))
    setErrors((current) => {
      const next = { ...current }
      delete next[key]
      if (key === 'start_date') delete next.end_date
      return next
    })
  }
  function submit(event: FormEvent) {
    event.preventDefault()
    const next: Errors = {}
    for (const [field, max] of [['title', 255], ['destination', 255], ['status', 32]] as const) {
      const length = Array.from(values[field]).length
      if (length < 1 || length > max) next[field] = `Enter 1 to ${max} characters.`
    }
    if (!validDate(values.start_date)) next.start_date = 'Enter a valid start date.'
    if (!validDate(values.end_date)) next.end_date = 'Enter a valid end date.'
    if (!next.start_date && !next.end_date && values.end_date < values.start_date) next.end_date = 'End date cannot precede start date.'
    if (!/^[A-Z]{3}$/.test(values.currency)) next.currency = 'Enter three uppercase letters.'
    if (values.cover_url !== null && Array.from(values.cover_url).length > 2048) next.cover_url = 'Enter at most 2048 characters.'
    setErrors(next)
    if (Object.keys(next).length) { requestAnimationFrame(() => summary.current?.focus()); return }
    onSave(values)
  }
  const fieldClass = 'mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-ocean'
  const errorText = (name: keyof TripInput) => errors[name] && <span id={`trip-${name}-error`} className="mt-1 block text-sm text-red-700">{errors[name]}</span>
  const labels: Record<keyof TripInput, string> = { title: 'Trip title', destination: 'Destination', start_date: 'Start date', end_date: 'End date', currency: 'Other currency code', status: 'Status', cover_url: 'Cover URL (optional)' }
  const attributes = (name: keyof TripInput) => ({ id: `trip-${name}`, 'aria-label': labels[name], 'aria-invalid': !!errors[name], 'aria-describedby': [name === 'status' ? 'trip-status-help' : null, errors[name] ? `trip-${name}-error` : null].filter(Boolean).join(' ') || undefined })
  return <section aria-labelledby="trip-form-title" className="mb-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
    <h3 id="trip-form-title" ref={heading} tabIndex={-1} className="text-xl font-semibold focus-visible:outline focus-visible:outline-2">{trip ? 'Edit trip' : 'Create trip'}</h3>
    <p className="mt-1 text-sm text-slate-600">Add the details for your journey. All fields except cover URL are required.</p>
    <form noValidate onSubmit={submit} className="mt-5 space-y-4">
      {Object.keys(errors).length > 0 && <div ref={summary} tabIndex={-1} role="alert" className="rounded-lg bg-red-50 p-3 text-red-900">
        <p>Please correct the following fields:</p>
        <ul className="list-inside list-disc">{(Object.keys(errors) as (keyof TripInput)[]).map((name) => <li key={name}><a className="underline" href={`#trip-${name}`} onClick={(event) => { event.preventDefault(); document.getElementById(`trip-${name}`)?.focus() }}>{labels[name]}: {errors[name]}</a></li>)}</ul>
      </div>}
      {error && <div role="alert" className="rounded-lg bg-red-50 p-3 text-red-900">{error}</div>}
      <fieldset disabled={saving} className="space-y-4 disabled:opacity-70">
        <label className="block text-sm font-medium">Trip title<input className={fieldClass} value={values.title} onChange={(e) => change('title', e.target.value)} {...attributes('title')} required />{errorText('title')}</label>
        <label className="block text-sm font-medium">Destination<input className={fieldClass} value={values.destination} onChange={(e) => change('destination', e.target.value)} {...attributes('destination')} required />{errorText('destination')}</label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block text-sm font-medium">Start date<input className={fieldClass} type="date" value={values.start_date} onChange={(e) => change('start_date', e.target.value)} {...attributes('start_date')} required />{errorText('start_date')}</label>
          <label className="block text-sm font-medium">End date<input className={fieldClass} type="date" value={values.end_date} onChange={(e) => change('end_date', e.target.value)} {...attributes('end_date')} required />{errorText('end_date')}</label>
        </div>
        <label className="block text-sm font-medium">Currency<select className={fieldClass} value={otherCurrency ? 'other' : values.currency} onChange={(e) => { setOtherCurrency(e.target.value === 'other'); change('currency', e.target.value === 'other' ? '' : e.target.value) }}>
          {currencies.map((currency) => <option key={currency} value={currency}>{currency}</option>)}<option value="other">Other currency code</option>
        </select></label>
        {otherCurrency && <label className="block text-sm font-medium">Other currency code<input className={fieldClass} value={values.currency} onChange={(e) => change('currency', e.target.value)} {...attributes('currency')} required />{errorText('currency')}</label>}
        <label className="block text-sm font-medium">Status<input className={fieldClass} value={values.status} onChange={(e) => change('status', e.target.value)} {...attributes('status')} required />{errorText('status')}<span id="trip-status-help" className="mt-1 block text-xs text-slate-500">Use draft to keep this trip in Draft.</span></label>
        <label className="block text-sm font-medium">Cover URL (optional)<input className={fieldClass} value={values.cover_url ?? ''} onChange={(e) => change('cover_url', e.target.value || null)} {...attributes('cover_url')} />{errorText('cover_url')}</label>
        <div className="flex flex-wrap gap-3 pt-2"><button type="submit" className="rounded-lg bg-ocean px-4 py-2 font-semibold text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ocean">{saving ? 'Saving…' : 'Save trip'}</button><button type="button" onClick={onCancel} className="rounded-lg border border-slate-300 px-4 py-2 font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-ocean">Cancel</button></div>
      </fieldset>
    </form>
  </section>
}