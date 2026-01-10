import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link, useSearchParams } from 'react-router-dom'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { Input } from '../components/ui/Input'
import { safeReturnTo } from '../components/ProtectedRoute'
import { registerRequest } from '../lib/api'

const schema = z.object({
  email: z.string().max(255).email('Enter a valid email address'),
  display_name: z.string().max(255).refine((value) => value.trim().length > 0, 'Enter your name'),
  password: z.string().min(12, 'Use at least 12 characters').max(128, 'Use at most 128 characters').refine((value) => value.trim().length > 0, 'Enter a password'),
})
type Values = z.infer<typeof schema>
export default function Register() {
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [params] = useSearchParams()
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema) })
  const submit = async (data: Values) => {
    setError('')
    try { const result = await registerRequest(data); setMessage(result.message) }
    catch { setError('Unable to register. Please try again.') }
  }
  const loginUrl = `/login${params.get('returnTo') ? `?${new URLSearchParams({ returnTo: safeReturnTo(params.get('returnTo')) })}` : ''}`
  return <Card className="mx-auto max-w-md"><p className="text-xs font-bold uppercase tracking-widest text-ocean">Start exploring</p><h1 className="mt-3 text-3xl font-semibold">Create an account</h1><p className="mt-2 text-sm text-slate-600">A little more room for your next journey.</p>
    {message ? <p role="status" className="mt-6 text-sm text-teal-800">{message}</p> : <form noValidate onSubmit={handleSubmit(submit)} className="mt-7 space-y-5">
      <Input label="Name" autoComplete="name" {...register('display_name')} error={errors.display_name?.message} />
      <Input label="Email" type="email" autoComplete="email" {...register('email')} error={errors.email?.message} />
      <Input label="Password" type="password" autoComplete="new-password" {...register('password')} error={errors.password?.message} />
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <Button type="submit" disabled={isSubmitting} className="w-full">{isSubmitting ? 'Creating account…' : 'Create account'}</Button>
    </form>}<p className="mt-6 text-sm text-slate-600">Already have an account? <Link className="font-semibold text-ocean underline" to={loginUrl}>Sign in</Link></p></Card>
}
