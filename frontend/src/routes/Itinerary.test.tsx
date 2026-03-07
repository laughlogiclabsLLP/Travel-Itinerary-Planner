import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Itinerary from './Itinerary'
import { getItinerary, saveActivity } from '../lib/api'
import type { Itinerary as ItineraryData } from '../lib/api'

vi.mock('../auth/AuthContext', () => ({ useAuth: () => ({ user: { id: 1 } }) }))
vi.mock('../lib/api', () => ({ getItinerary: vi.fn(), saveActivity: vi.fn() }))
const load = vi.mocked(getItinerary)
const data: ItineraryData = { id: 1, title: 'Kyoto', destination: 'Japan', start_date: '2030-01-01', end_date: '2030-01-02', currency: 'JPY', status: 'draft', cover_url: null, days: [
  { id: 10, trip_id: 1, date: '2030-01-01', activities: [{ id: 20, day_id: 10, title: 'Temple', category: 'sightseeing', start_time: '09:30:00', end_time: null, notes: 'Bring water', cost_minor: null, position: 0 }] },
  { id: 11, trip_id: 1, date: '2030-01-02', activities: [] },
] }
function show() { return render(<MemoryRouter initialEntries={['/trips/1/itinerary']}><Routes><Route path="/trips/:tripId/itinerary" element={<Itinerary />} /></Routes></MemoryRouter>) }
afterEach(() => { cleanup(); vi.resetAllMocks() })

describe('read-only itinerary', () => {
  it('adds and edits activities in the selected day', async () => {
    load.mockResolvedValue(data)
    const saved = { ...data.days[0].activities[0], id: 21, day_id: 11, title: 'Garden' }
    vi.mocked(saveActivity).mockResolvedValueOnce(saved).mockResolvedValueOnce({ ...saved, title: 'Garden walk' })
    show()
    await screen.findByText('Temple')
    await userEvent.click(screen.getByRole('tab', { name: /Day 2/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Add activity' }))
    await userEvent.type(screen.getByRole('textbox', { name: 'Title' }), 'Garden')
    await userEvent.click(screen.getByRole('button', { name: 'Save activity' }))
    expect(await screen.findByText('Garden')).toBeInTheDocument()
    expect(saveActivity).toHaveBeenNthCalledWith(1, 1, 11, expect.objectContaining({ title: 'Garden' }), undefined)
    await userEvent.click(screen.getByRole('button', { name: 'Edit Garden' }))
    await userEvent.clear(screen.getByRole('textbox', { name: 'Title' }))
    await userEvent.type(screen.getByRole('textbox', { name: 'Title' }), 'Garden walk')
    await userEvent.click(screen.getByRole('button', { name: 'Save activity' }))
    expect(await screen.findByText('Garden walk')).toBeInTheDocument()
    expect(saveActivity).toHaveBeenNthCalledWith(2, 1, 11, expect.objectContaining({ title: 'Garden walk' }), 21)
  })
  it('loads activities and supports keyboard day navigation', async () => {
    load.mockResolvedValue(data)
    show()
    expect(await screen.findByRole('heading', { name: 'Kyoto' })).toBeInTheDocument()
    expect(screen.getByText('Temple')).toBeInTheDocument()
    expect(screen.getByText('Sightseeing')).toBeInTheDocument()
    expect(screen.getByText('09:30')).toBeInTheDocument()
    const first = screen.getByRole('tab', { name: /Day 1/ })
    first.focus()
    await userEvent.keyboard('{ArrowRight}')
    expect(screen.getByRole('tab', { name: /Day 2/ })).toHaveFocus()
    expect(screen.getByText('No activities planned for this day yet.')).toBeInTheDocument()
    expect(screen.queryByText('Temple')).not.toBeInTheDocument()
  })
  it('shows a retryable error', async () => {
    load.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce(data)
    show()
    expect(await screen.findByRole('alert')).toHaveTextContent('couldn’t load')
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Temple')).toBeInTheDocument()
  })
  it('formats currency minor units using the currency precision', async () => {
    load.mockResolvedValue({ ...data, days: [{ ...data.days[0], activities: [{ ...data.days[0].activities[0], cost_minor: 1200 }] }] })
    show()
    expect(await screen.findByText(new Intl.NumberFormat(undefined, { style: 'currency', currency: 'JPY' }).format(1200))).toBeInTheDocument()
  })
  it('renders every activity category and supports Home and End navigation', async () => {
    const categories = ['sightseeing', 'food', 'transport', 'accommodation', 'other'] as const
    load.mockResolvedValue({ ...data, days: [
      { ...data.days[0], activities: categories.map((category, index) => ({ ...data.days[0].activities[0], id: 20 + index, title: `Activity ${index}`, category })) },
      data.days[1],
    ] })
    show()
    for (const label of ['Sightseeing', 'Food', 'Transport', 'Accommodation', 'Other']) {
      expect(await screen.findByText(label)).toBeInTheDocument()
    }
    screen.getByRole('tab', { name: /Day 1/ }).focus()
    await userEvent.keyboard('{End}')
    expect(screen.getByRole('tab', { name: /Day 2/ })).toHaveFocus()
    await userEvent.keyboard('{Home}')
    expect(screen.getByRole('tab', { name: /Day 1/ })).toHaveFocus()
  })
  it('shows an empty state when the itinerary has no days', async () => {
    load.mockResolvedValue({ ...data, days: [] })
    show()
    expect(await screen.findByText('No itinerary days yet.')).toBeInTheDocument()
  })
})