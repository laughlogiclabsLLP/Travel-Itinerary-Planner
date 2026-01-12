import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Register from './Register.tsx'

const response = (status: number, data: unknown = {}) => ({ ok: status >= 200 && status < 300, status, json: async () => data })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

function fillForm(name: string, password: string) {
  fireEvent.change(screen.getByLabelText('Name'), { target: { value: name } })
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'alex@example.com' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: password } })
}

describe('registration edge cases', () => {
  it('rejects whitespace-only names and passwords without making a request', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    render(<MemoryRouter><Register /></MemoryRouter>)
    fillForm('   ', '            ')
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Enter your name')).toBeInTheDocument()
    expect(screen.getByText('Enter a password')).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects passwords over 128 characters and accepts the boundary', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(201, { message: 'Request accepted' }))
    vi.stubGlobal('fetch', fetchMock)
    render(<MemoryRouter><Register /></MemoryRouter>)
    fillForm('Alex', 'a'.repeat(129))
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Use at most 128 characters')).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'a'.repeat(128) } })
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Request accepted')
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ display_name: 'Alex', email: 'alex@example.com', password: 'a'.repeat(128) })
  })

  it('shows a generic error and allows retry after a failed registration', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(response(503)).mockResolvedValueOnce(response(201, { message: 'Request accepted' }))
    vi.stubGlobal('fetch', fetchMock)
    render(<MemoryRouter><Register /></MemoryRouter>)
    fillForm('Alex', 'long-password-123')
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Unable to register. Please try again.')
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Request accepted')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })
})