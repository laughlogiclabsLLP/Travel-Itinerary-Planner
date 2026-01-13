import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { useState } from 'react'

const navItems = [
  { to: '/', label: 'Home', end: true },
  { to: '/about', label: 'About' },
  { to: '/contact', label: 'Contact' },
]

export function AppShell({ children }: { children: ReactNode }) {
  const { user, loading, logout } = useAuth()
  const [logoutError, setLogoutError] = useState(false)
  return (
    <div className="flex min-h-screen flex-col bg-sand text-ink">
      <a href="#main-content" className="sr-only rounded-lg bg-white p-3 focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50">Skip to content</a>
      <header className="border-b border-slate-200/80 bg-white/90">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-5 px-5 py-5 sm:px-8">
          <Link to="/" className="flex items-center gap-3 rounded-lg focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ocean">
            <span aria-hidden="true" className="grid h-10 w-10 place-items-center rounded-xl bg-ocean text-lg font-bold text-white">W</span>
            <span><span className="block text-sm font-bold tracking-tight">WAYFINDER</span><span className="block text-xs text-slate-500">Travel itinerary planner</span></span>
          </Link>
          <nav aria-label="Main navigation" className="flex flex-wrap items-center gap-5 text-sm font-medium">
            {navItems.map(({ to, label, end }) => (
              <NavLink key={to} to={to} end={end} className={({ isActive }) => `rounded-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ocean ${isActive ? 'text-ocean' : 'text-slate-600 hover:text-ocean'}`}>{label}</NavLink>
            ))}
            {!loading && (user ? <><Link to="/account" className="text-ocean">{user.display_name}</Link><button type="button" className="rounded-full border border-slate-300 px-4 py-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ocean" onClick={() => { setLogoutError(false); void logout().catch(() => setLogoutError(true)) }}>Logout</button></> : <Link to="/login" className="rounded-full border border-slate-300 px-4 py-2 text-ink hover:border-ocean focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ocean">Sign in</Link>)}
          </nav>
        </div>
        {logoutError && <p role="alert" className="mx-auto max-w-6xl px-5 pb-3 text-sm text-red-700">Could not sign out on the server. <button type="button" className="underline" onClick={() => { void logout().then(() => setLogoutError(false)).catch(() => setLogoutError(true)) }}>Try again</button></p>}
      </header>
      <main id="main-content" className="mx-auto w-full max-w-6xl flex-1 px-5 py-10 sm:px-8 sm:py-16">{children}</main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-6 text-sm text-slate-500 sm:px-8">
          <span>Wayfinder · Make room for the journey.</span>
          <span>Thoughtful plans, memorable places.</span>
        </div>
      </footer>
    </div>
  )
}