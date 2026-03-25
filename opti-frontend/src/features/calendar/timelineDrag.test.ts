import { describe, expect, it } from 'vitest'
import { findOverlappingRangeIds, getDragTarget, type TimelineRange } from './timelineDrag'

describe('timelineDrag', () => {
  it('flags cross-day drag targets instead of silently clamping them', () => {
    expect(getDragTarget({ rawStartMinutes: -20, durationMinutes: 60 })).toMatchObject({
      snappedStartMinutes: -15,
      displayStartMinutes: 0,
      isOutsideDay: true
    })

    expect(getDragTarget({ rawStartMinutes: 1410, durationMinutes: 60 })).toMatchObject({
      snappedStartMinutes: 1410,
      displayStartMinutes: 1380,
      isOutsideDay: true
    })
  })

  it('returns an in-day snapped target when the move stays inside the current day', () => {
    expect(getDragTarget({ rawStartMinutes: 606, durationMinutes: 45 })).toMatchObject({
      snappedStartMinutes: 600,
      displayStartMinutes: 600,
      isOutsideDay: false
    })
  })

  it('finds overlaps for soft-warning awareness', () => {
    const ranges: TimelineRange[] = [
      { id: 'focus', startMinutes: 9 * 60, endMinutes: 10 * 60 },
      { id: 'standup', startMinutes: 10 * 60 + 15, endMinutes: 11 * 60 },
      { id: 'moving', startMinutes: 12 * 60, endMinutes: 13 * 60 }
    ]

    expect(findOverlappingRangeIds(ranges, 'moving', 9 * 60 + 30, 10 * 60 + 30)).toEqual(['focus', 'standup'])
    expect(findOverlappingRangeIds(ranges, 'moving', 11 * 60, 12 * 60)).toEqual([])
  })
})
