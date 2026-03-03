import { describe, expect, it } from 'vitest'
import { activityFields, validateActivity } from './activityForm'

describe('activity form validation', () => {
  it('normalizes optional fields and preserves zero cost', () => {
    expect(validateActivity({ ...activityFields(), title: ' Temple ', cost_minor: '0' }).value).toEqual({
      title: 'Temple', category: 'sightseeing', start_time: null, end_time: null, notes: null, cost_minor: 0,
    })
  })
  it('rejects empty or oversized titles, invalid costs and reversed times', () => {
    expect(validateActivity({ ...activityFields(), title: '   ', start_time: '10:00', end_time: '09:00', cost_minor: '-1' }).errors).toEqual({
      title: expect.any(String), end_time: expect.any(String), cost_minor: expect.any(String),
    })
    expect(validateActivity({ ...activityFields(), title: '😀'.repeat(256), cost_minor: '9007199254740992' }).errors).toEqual({ title: expect.any(String), cost_minor: expect.any(String) })
  })
  it('accepts equal times and rejects malformed local times', () => {
    expect(validateActivity({ ...activityFields(), title: 'Visit', start_time: '09:00', end_time: '09:00' }).errors).toEqual({})
    expect(validateActivity({ ...activityFields(), title: 'Visit', start_time: '25:00' }).errors.start_time).toBeDefined()
  })
})