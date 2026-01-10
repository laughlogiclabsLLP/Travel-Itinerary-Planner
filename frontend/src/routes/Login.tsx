import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { safeReturnTo } from '../components/ProtectedRoute'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { Input } from '../components/ui/Input'
import { ApiError } from '../lib/api'

const schema = z.object({ email: z.string().max(255).email('Enter a valid email address'), password: z.string().min(1, 'Enter your password').max(128) })
type Values = z.infer<typeof schema>
export default function Login() {
  const { login, loading } = useAuth()
  const [error, setError] = useState('')
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema) })
  const submit = async ({ email, password }: Values) => {
    setError('')
    try { await login(email, password); navigate(safeReturnTo(params.get('returnTo')), { replace: true }) }
    catch (err) { setError(err instanceof ApiError && err.status === 401 ? 'Invalid email or password.' : 'Unable to sign in. Please try again.') }
  }
  return <Card className="mx-auto max-w-md"><p className="text-xs font-bold uppercase tracking-widest text-ocean">Welcome back</p><h1 className="mt-3 text-3xl font-semibold">Sign in</h1><p className="mt-2 text-sm text-slate-600">Pick up where your journey left off.</p>
    <form noValidate onSubmit={handleSubmit(submit)} className="mt-7 space-y-5">
      <Input label="Email" type="email" autoComplete="email" {...register('email')} error={errors.email?.message} />
      <Input label="Password" type="password" autoComplete="current-password" {...register('password')} error={errors.password?.message} />
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <Button type="submit" disabled={loading || isSubmitting} className="w-full">{isSubmitting ? 'Signing in…' : 'Sign in'}</Button>
    </form><p className="mt-6 text-sm text-slate-600">New here? <Link className="font-semibold text-ocean underline" to={`/register${params.get('returnTo') ? `?${new URLSearchParams({ returnTo: safeReturnTo(params.get('returnTo')) })}` : ''}`}>Create an account</Link></p></Card>
}
