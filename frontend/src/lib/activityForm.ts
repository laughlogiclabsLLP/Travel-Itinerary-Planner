import type { Activity, ActivityInput } from './api'

export interface ActivityFields {
  title: string
  category: Activity['category']
  start_time: string
  end_time: string
  notes: string
  cost_minor: string
}

export function activityFields(activity?: Activity): ActivityFields {
  return {
    title: activity?.title ?? '',
    category: activity?.category ?? 'sightseeing',
    start_time: activity?.start_time ?? '',
    end_time: activity?.end_time ?? '',
    notes: activity?.notes ?? '',
    cost_minor: activity?.cost_minor == null ? '' : String(activity.cost_minor),
  }
}

export function validateActivity(fields: ActivityFields): { errors: Partial<Record<keyof ActivityFields, string>>; value?: ActivityInput } {
  const errors: Partial<Record<keyof ActivityFields, string>> = {}
  const title = fields.title.trim()
  if (!title || Array.from(title).length > 255) errors.title = 'Enter a title of 1 to 255 characters.'
  const timePattern = /^([01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,6})?)?$/
  if (fields.start_time && !timePattern.test(fields.start_time)) errors.start_time = 'Enter a valid local time.'
  if (fields.end_time && !timePattern.test(fields.end_time)) errors.end_time = 'Enter a valid local time.'
  const seconds = (value: string) => value.split(':').reduce((total, part) => total * 60 + Number(part), 0) * (value.split(':').length === 2 ? 60 : 1)
  if (!errors.start_time && !errors.end_time && fields.start_time && fields.end_time && seconds(fields.end_time) < seconds(fields.start_time)) errors.end_time = 'End time cannot precede start time.'
  if (fields.cost_minor && (!/^\d+$/.test(fields.cost_minor) || !Number.isSafeInteger(Number(fields.cost_minor)))) errors.cost_minor = 'Enter a nonnegative whole number.'
  if (Object.keys(errors).length) return { errors }
  return { errors, value: { title, category: fields.category, start_time: fields.start_time || null, end_time: fields.end_time || null, notes: fields.notes || null, cost_minor: fields.cost_minor ? Number(fields.cost_minor) : null } }
}