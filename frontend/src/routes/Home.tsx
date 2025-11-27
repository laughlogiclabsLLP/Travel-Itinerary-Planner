import { useEffect, useState } from 'react'
import { getHealth } from '../lib/api'

export default function Home() {
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>('loading')

  useEffect(() => {
    getHealth()
      .then((health) => {
        setStatus(health.status === 'ok' ? 'ok' : 'error')
      })
      .catch(() => setStatus('error'))
  }, [])

  return (
    <main className="mx-auto max-w-2xl p-8 text-center">
      <h1 className="text-4xl font-bold">Travel Itinerary Planner</h1>
      <p className="mt-4" aria-live="polite">
        {status === 'loading' && 'API: checking'}
        {status === 'ok' && 'API: ok'}
        {status === 'error' && 'API: unavailable'}
      </p>
    </main>
  )
}
