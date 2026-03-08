export interface HealthResponse {
  status: string
  version: string
}

export interface User {
  id: number
  email: string
  display_name: string
  role: string
}
export type Features = Record<string, { enabled: boolean; reason: string | null }>
export interface Trip {
  id: number
  title: string
  destination: string
  start_date: string
  end_date: string
  currency: string
  status: string
  cover_url: string | null
}
export interface Activity {
  id: number
  day_id: number
  title: string
  category: 'sightseeing' | 'food' | 'transport' | 'accommodation' | 'other'
  start_time: string | null
  end_time: string | null
  notes: string | null
  cost_minor: number | null
  position: number
}
export interface ItineraryDay { id: number; trip_id: number; date: string; activities: Activity[] }
export interface Itinerary extends Trip { days: ItineraryDay[] }
export type ActivityInput = Pick<Activity, 'title' | 'category' | 'start_time' | 'end_time' | 'notes' | 'cost_minor'>
export function reorderActivities(tripId: number, dayId: number, activityIds: number[]): Promise<Activity[]> {
  return apiRequest<Activity[]>(`/trips/${tripId}/days/${dayId}/activities/order`, {
    method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ activity_ids: activityIds }),
  })
}
export function moveActivity(tripId: number, activityId: number, dayId: number, position: number): Promise<Activity> {
  return apiRequest<Activity>(`/trips/${tripId}/activities/${activityId}`, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ day_id: dayId, position }),
  })
}
export function saveActivity(tripId: number, dayId: number, data: ActivityInput, activityId?: number): Promise<Activity> {
  return apiRequest<Activity>(activityId === undefined ? `/trips/${tripId}/days/${dayId}/activities` : `/trips/${tripId}/activities/${activityId}`, {
    method: activityId === undefined ? 'POST' : 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
}
export function getItinerary(id: number, signal?: AbortSignal): Promise<Itinerary> {
  return apiRequest<Itinerary>(`/trips/${id}/itinerary`, { signal })
}
interface TripPage { items: Trip[]; total: number; offset: number; limit: number }
export type TripInput = Omit<Trip, 'id'>
type TokenResponse = { access_token: string }
export class ApiError extends Error {
  constructor(public status: number) { super(`Request failed with status ${status}`) }
}
const baseUrl = () => `${(import.meta.env.VITE_API_URL || '/api').replace(/\/+$/, '')}/v1`
let token: string | null = null
let generation = 0
let refreshPromise: Promise<string | null> | null = null
const listeners = new Set<() => void>()
export function onSessionExpired(listener: () => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}
export function clearSession() {
  generation++
  token = null
  refreshPromise = null
}
async function publicRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${baseUrl()}${path}`, { credentials: 'include', ...init })
  if (!response.ok) throw new ApiError(response.status)
  if (response.status === 204) return undefined as T
  return await response.json() as T
}
const jsonPost = (body: object): RequestInit => ({
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
})
export async function refreshSession(): Promise<string | null> {
  if (refreshPromise) return refreshPromise
  const currentGeneration = generation
  const operation = (async () => {
    try {
      const result = await publicRequest<TokenResponse>('/auth/refresh', { method: 'POST' })
      if (currentGeneration !== generation) return null
      token = result.access_token
      return token
    } catch {
      if (currentGeneration === generation) {
        token = null
        listeners.forEach((listener) => listener())
      }
      return null
    }
  })()
  refreshPromise = operation
  try { return await operation } finally {
    if (refreshPromise === operation) refreshPromise = null
  }
}
export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const requestGeneration = generation
  const usedToken = token
  const send = (accessToken: string | null) => {
    const headers = new Headers(init.headers)
    if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
    return fetch(`${baseUrl()}${path}`, { ...init, headers, credentials: 'include' })
  }
  let response = await send(usedToken)
  if (response.status === 401 && usedToken && requestGeneration === generation) {
    const nextToken = token && token !== usedToken ? token : await refreshSession()
    if (nextToken && requestGeneration === generation) {
      response = await send(nextToken)
      if (response.status === 401 && requestGeneration === generation && token === nextToken) {
        clearSession()
        listeners.forEach((listener) => listener())
      }
    }
  }
  if (!response.ok) throw new ApiError(response.status)
  if (response.status === 204) return undefined as T
  return await response.json() as T
}
export async function loginRequest(email: string, password: string): Promise<void> {
  const currentGeneration = generation
  const result = await publicRequest<TokenResponse>('/auth/login', jsonPost({ email, password }))
  if (generation !== currentGeneration) throw new Error('Session changed')
  generation++
  token = result.access_token
}
export function registerRequest(data: { email: string; display_name: string; password: string }) {
  return publicRequest<{ message: string }>('/auth/register', jsonPost(data))
}
export async function logoutRequest() {
  clearSession()
  await publicRequest<void>('/auth/logout', { method: 'POST' })
}
export const getCurrentUser = () => apiRequest<User>('/me')
export const getFeatures = () => publicRequest<Features>('/config/features')

export function saveTrip(data: TripInput, id?: number): Promise<Trip> {
  return apiRequest<Trip>(id === undefined ? '/trips' : `/trips/${id}`, {
    method: id === undefined ? 'POST' : 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
}

export async function getAllTrips(signal?: AbortSignal): Promise<Trip[]> {
  const sessionGeneration = generation
  const trips = new Map<number, Trip>()
  let offset = 0
  while (true) {
    const page = await apiRequest<TripPage>(`/trips?limit=100&offset=${offset}`, { signal })
    if (sessionGeneration !== generation) throw new Error('Session changed')
    for (const trip of page.items) trips.set(trip.id, trip)
    offset += page.items.length
    if (offset >= page.total) return [...trips.values()]
    if (page.items.length === 0) throw new Error('Trip pagination did not advance')
  }
}

export async function getHealth(): Promise<HealthResponse> {
  const baseUrl = (import.meta.env.VITE_API_URL || '/api').replace(/\/+$/, '')
  const response = await fetch(`${baseUrl}/v1/health`)
  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`)
  }
  return (await response.json()) as HealthResponse
}
