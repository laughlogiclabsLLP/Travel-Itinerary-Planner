import { useAuth } from '../auth/AuthContext'
import { Card } from '../components/ui/Card'

export default function Account() {
  const { user } = useAuth()
  return <Card><p className="text-xs font-bold uppercase tracking-widest text-ocean">Your space</p><h1 className="mt-3 text-3xl font-semibold">Your account</h1><p className="mt-4 text-slate-600">Signed in as {user?.display_name}</p><p className="mt-2 text-sm text-slate-600">{user?.email}</p></Card>
}