import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Button } from './Button'
import { Card } from './Card'
import { EmptyState } from './EmptyState'
import { Input } from './Input'
import { Spinner } from './Spinner'
import { Toast } from './Toast'

afterEach(cleanup)

describe('UI kit', () => {
  it('renders a keyboard-operable button', async () => {
    const click = vi.fn()
    render(<Button onClick={click}>Continue</Button>)
    await userEvent.tab()
    expect(screen.getByRole('button', { name: 'Continue' })).toHaveFocus()
    await userEvent.keyboard('{Enter}')
    expect(click).toHaveBeenCalledOnce()
  })

  it('renders a labelled input with an accessible error', () => {
    render(<Input label="Destination" error="Required" />)
    expect(screen.getByLabelText('Destination')).toHaveAttribute('aria-describedby')
    expect(screen.getByLabelText('Destination')).toHaveAccessibleDescription('Required')
  })

  it('renders a card', () => {
    render(<Card>Trip details</Card>)
    expect(screen.getByText('Trip details')).toBeInTheDocument()
  })

  it('announces toast content', () => {
    render(<Toast>Saved</Toast>)
    expect(screen.getByRole('status')).toHaveTextContent('Saved')
  })

  it('renders an accessible spinner', () => {
    render(<Spinner label="Checking" />)
    expect(screen.getByRole('status', { name: 'Checking' })).toBeInTheDocument()
  })

  it('renders an empty state and action', () => {
    render(<EmptyState title="No trips" description="Plan your first trip." action={<Button>Start</Button>} />)
    expect(screen.getByRole('heading', { name: 'No trips' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start' })).toBeInTheDocument()
  })
})