import type { ButtonHTMLAttributes } from 'react'

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary'
}

export function Button({ variant = 'primary', className = '', type = 'button', ...props }: ButtonProps) {
  const color = variant === 'primary'
    ? 'bg-ocean text-white hover:bg-teal-800'
    : 'border border-slate-300 bg-white text-ink hover:bg-slate-50'
  return (
    <button
      type={type}
      className={`rounded-xl px-5 py-3 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ocean disabled:cursor-not-allowed disabled:opacity-50 ${color} ${className}`}
      {...props}
    />
  )
}