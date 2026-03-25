import { describe, expect, it } from 'vitest'
import { findOverlappingRangeIds, getDragTarget, getResizeTarget, type TimelineRange } from './timelineDrag'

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

  describe('getResizeTarget', () => {
    it('snaps end time to 15-minute grid', () => {
      expect(getResizeTarget({ rawEndMinutes: 607, startMinutes: 540 })).toMatchObject({
        snappedEndMinutes: 600,
        displayEndMinutes: 600,
        isOutsideDay: false
      })
    })

    it('enforces minimum duration of 15 minutes', () => {
      expect(getResizeTarget({ rawEndMinutes: 545, startMinutes: 540, minDurationMinutes: 15 })).toMatchObject({
        snappedEndMinutes: 540,
        displayEndMinutes: 555,
        isOutsideDay: false
      })
    })

    it('clamps end time to day boundary', () => {
      expect(getResizeTarget({ rawEndMinutes: 1500, startMinutes: 1380, dayMinutes: 1440 })).toMatchObject({
        snappedEndMinutes: 1500,
        displayEndMinutes: 1440,
        isOutsideDay: true
      })
    })

    it('allows resize to exactly 23:59 (1440 minutes)', () => {
      expect(getResizeTarget({ rawEndMinutes: 1440, startMinutes: 1380, dayMinutes: 1440 })).toMatchObject({
        snappedEndMinutes: 1440,
        displayEndMinutes: 1440,
        isOutsideDay: false
      })
    })

    it('flags resize past day boundary', () => {
      expect(getResizeTarget({ rawEndMinutes: 1455, startMinutes: 1380, dayMinutes: 1440 })).toMatchObject({
        snappedEndMinutes: 1455,
        displayEndMinutes: 1440,
        isOutsideDay: true
      })
    })

    it('respects custom snap increment', () => {
      expect(getResizeTarget({ rawEndMinutes: 607, startMinutes: 540, snapMinutes: 30 })).toMatchObject({
        snappedEndMinutes: 600,
        displayEndMinutes: 600,
        isOutsideDay: false
      })

      expect(getResizeTarget({ rawEndMinutes: 622, startMinutes: 540, snapMinutes: 30 })).toMatchObject({
        snappedEndMinutes: 630,
        displayEndMinutes: 630,
        isOutsideDay: false
      })
    })
  })
})
