import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ActivityDrawer from './ActivityDrawer'

afterEach(cleanup)

describe('activity drawer', () => {
  it('validates input and submits normalized fields', async () => {
    const save = vi.fn().mockResolvedValue(undefined)
    const close = vi.fn()
    render(<ActivityDrawer currency="USD" onClose={close} onSave={save} />)
    expect(screen.getByRole('textbox', { name: 'Title' })).toHaveFocus()
    await userEvent.click(screen.getByRole('button', { name: 'Save activity' }))
    expect(screen.getByText('Enter a title of 1 to 255 characters.')).toBeInTheDocument()
    expect(save).not.toHaveBeenCalled()
    await userEvent.type(screen.getByRole('textbox', { name: 'Title' }), 'Museum')
    await userEvent.type(screen.getByRole('textbox', { name: /Cost in minor units/ }), '1500')
    await userEvent.click(screen.getByRole('button', { name: 'Save activity' }))
    expect(save).toHaveBeenCalledWith({ title: 'Museum', category: 'sightseeing', start_time: null, end_time: null, notes: null, cost_minor: 1500 })
    expect(close).toHaveBeenCalledOnce()
  })
  it('retains input after a failed save and supports escape', async () => {
    const save = vi.fn().mockRejectedValue(new Error('offline'))
    const close = vi.fn()
    render(<ActivityDrawer currency="JPY" onClose={close} onSave={save} />)
    await userEvent.type(screen.getByRole('textbox', { name: 'Title' }), 'Temple')
    await userEvent.click(screen.getByRole('button', { name: 'Save activity' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Couldn’t save')
    expect(screen.getByRole('textbox', { name: 'Title' })).toHaveValue('Temple')
    await userEvent.keyboard('{Escape}')
    expect(close).toHaveBeenCalledOnce()
  })
})