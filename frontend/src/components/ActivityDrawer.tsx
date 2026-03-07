import { useEffect, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent } from 'react'
import type { Activity, ActivityInput } from '../lib/api'
import { activityFields, validateActivity } from '../lib/activityForm'
import type { ActivityFields } from '../lib/activityForm'

interface Props {
  activity?: Activity
  currency: string
  onClose: () => void
  onSave: (value: ActivityInput) => Promise<void>
}

export default function ActivityDrawer({ activity, currency, onClose, onSave }: Props) {
  const [fields, setFields] = useState(() => activityFields(activity))
  const [errors, setErrors] = useState<Partial<Record<keyof ActivityFields, string>>>({})
  const [saving, setSaving] = useState(false)
  const [failed, setFailed] = useState(false)
  const dialog = useRef<HTMLDivElement>(null)
  const pending = useRef(false)
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null
    dialog.current?.querySelector<HTMLInputElement>('input')?.focus()
    return () => { previous?.focus() }
  }, [])
  const update = (key: keyof ActivityFields, value: string) => {
    setFields((current) => ({ ...current, [key]: value }))
    setErrors((current) => ({ ...current, [key]: undefined }))
  }
  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (pending.current) return
    const result = validateActivity(fields)
    setErrors(result.errors)
    if (!result.value) {
      const first = Object.keys(result.errors)[0]
      dialog.current?.querySelector<HTMLElement>(`[name="${first}"]`)?.focus()
      return
    }
    pending.current = true
    setSaving(true)
    setFailed(false)
    try { await onSave(result.value); onClose() } catch { setFailed(true) } finally { pending.current = false; setSaving(false) }
  }
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Escape' && !saving) { event.preventDefault(); onClose(); return }
    if (event.key !== 'Tab') return
    const controls = Array.from(dialog.current?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled)') ?? [])
    if (!controls.length) return
    if (event.shiftKey && document.activeElement === controls[0]) { event.preventDefault(); controls[controls.length - 1].focus() }
    else if (!event.shiftKey && document.activeElement === controls[controls.length - 1]) { event.preventDefault(); controls[0].focus() }
  }
  const labelClass = 'grid gap-1 text-sm font-medium text-slate-800'
  const inputClass = 'rounded-lg border border-slate-300 px-3 py-2 focus:outline focus:outline-2 focus:outline-ocean'
  return <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/50">
    <div ref={dialog} role="dialog" aria-modal="true" aria-labelledby="activity-drawer-title" onKeyDown={onKeyDown} className="h-full w-full max-w-lg overflow-y-auto bg-white p-6 shadow-xl">
      <h2 id="activity-drawer-title" className="text-2xl font-semibold">{activity ? 'Edit activity' : 'Add activity'}</h2>
      <form noValidate onSubmit={submit} className="mt-6 grid gap-4">
        {failed && <p role="alert" className="rounded-lg bg-red-50 p-3 text-red-900">Couldn’t save this activity. Check your connection or access and try again.</p>}
        <label className={labelClass}>Title<input className={inputClass} name="title" aria-label="Title" value={fields.title} onChange={(event) => update('title', event.target.value)} aria-invalid={!!errors.title} aria-describedby={errors.title ? 'activity-title-error' : undefined} />{errors.title && <span id="activity-title-error" className="text-red-700">{errors.title}</span>}</label>
        <label className={labelClass}>Category<select className={inputClass} name="category" value={fields.category} onChange={(event) => update('category', event.target.value)}><option value="sightseeing">Sightseeing</option><option value="food">Food</option><option value="transport">Transport</option><option value="accommodation">Accommodation</option><option value="other">Other</option></select></label>
        <label className={labelClass}>Start time<input className={inputClass} type="time" step="1" name="start_time" value={fields.start_time} onChange={(event) => update('start_time', event.target.value)} aria-invalid={!!errors.start_time} aria-describedby={errors.start_time ? 'activity-start-error' : undefined} />{errors.start_time && <span id="activity-start-error" className="text-red-700">{errors.start_time}</span>}</label>
        <label className={labelClass}>End time<input className={inputClass} type="time" step="1" name="end_time" value={fields.end_time} onChange={(event) => update('end_time', event.target.value)} aria-invalid={!!errors.end_time} aria-describedby={errors.end_time ? 'activity-end-error' : undefined} />{errors.end_time && <span id="activity-end-error" className="text-red-700">{errors.end_time}</span>}</label>
        <label className={labelClass}>Notes<textarea className={inputClass} name="notes" value={fields.notes} onChange={(event) => update('notes', event.target.value)} /></label>
        <label className={labelClass}>Cost in minor units ({currency})<input className={inputClass} name="cost_minor" inputMode="numeric" value={fields.cost_minor} onChange={(event) => update('cost_minor', event.target.value)} aria-invalid={!!errors.cost_minor} aria-describedby={errors.cost_minor ? 'activity-cost-error' : undefined} />{errors.cost_minor && <span id="activity-cost-error" className="text-red-700">{errors.cost_minor}</span>}</label>
        <div className="mt-2 flex gap-3"><button type="submit" disabled={saving} className="rounded-lg bg-ocean px-4 py-2 font-semibold text-white disabled:opacity-50">{saving ? 'Saving…' : 'Save activity'}</button><button type="button" disabled={saving} onClick={onClose} className="rounded-lg border border-slate-300 px-4 py-2 font-semibold">Cancel</button></div>
      </form>
    </div>
  </div>
}