import type { ReactNode } from 'react'

export function Toast({ children }: { children: ReactNode }) {
  return <div role="status" className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-900">{children}</div>
}