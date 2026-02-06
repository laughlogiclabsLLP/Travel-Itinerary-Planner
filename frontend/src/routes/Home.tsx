import { useEffect, useState } from 'react'
import { getHealth } from '../lib/api'
import { Card } from '../components/ui/Card'
import { EmptyState } from '../components/ui/EmptyState'
import { Spinner } from '../components/ui/Spinner'
import { useAuth } from '../auth/AuthContext'
import { Dashboard } from '../components/Dashboard'
import { Link } from 'react-router-dom'

export default function Home() {
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>('loading')
  const { user, loading } = useAuth()

  useEffect(() => {
    getHealth()
      .then((health) => {
        setStatus(health.status === 'ok' ? 'ok' : 'error')
      })
      .catch(() => setStatus('error'))
  }, [])

  return (
    <div className="space-y-12">
      <section aria-labelledby="welcome-title" className="relative overflow-hidden rounded-[2rem] bg-ink px-7 py-12 text-white sm:px-12 sm:py-16">
        <div aria-hidden="true" className="absolute -right-20 -top-32 h-80 w-80 rounded-full border-[48px] border-white/5" />
        <div className="relative max-w-2xl">
          <p className="text-xs font-bold uppercase tracking-[0.24em] text-teal-200">A little more journey, a little less juggling</p>
          <h1 id="welcome-title" className="mt-5 text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">Travel Itinerary Planner</h1>
          <p className="mt-5 max-w-lg text-base leading-7 text-slate-300">Bring your travel ideas together, one thoughtful day at a time. Your next adventure starts with a little inspiration.</p>
        </div>
      </section>
      {user ? <Dashboard userId={user.id} /> : <div className="grid gap-6 md:grid-cols-[1fr_19rem]">
        <section aria-labelledby="trips-title">
          <div className="mb-5"><p className="text-xs font-bold uppercase tracking-[0.2em] text-ocean">Your space</p><h2 id="trips-title" className="mt-2 text-2xl font-semibold tracking-tight">Your journeys</h2><p className="mt-1 text-sm text-slate-600">A calm place for all the places you want to go.</p></div>
          {loading ? <Spinner label="Restoring session" /> : <EmptyState title="Your itinerary starts here" description="Sign in to see your journeys." action={<Link to="/login" className="font-semibold text-ocean underline">Sign in</Link>} />}
        </section>
        <Card aria-labelledby="status-title" className="self-start">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-ocean">Connection</p>
          <h2 id="status-title" className="mt-3 text-lg font-semibold">System status</h2>
          <p className="mt-2 text-sm leading-6 text-slate-600">A quick check that the planner and API are connected.</p>
          <div className="mt-5 border-t border-slate-100 pt-4 text-sm font-medium" aria-live="polite">
            {status === 'loading' && <Spinner label="API: checking" />}
            {status === 'ok' && <span className="text-teal-800">● API: ok</span>}
            {status === 'error' && <span className="text-red-700">● API: unavailable</span>}
          </div>
        </Card>
      </div>}
    </div>
  )
}
