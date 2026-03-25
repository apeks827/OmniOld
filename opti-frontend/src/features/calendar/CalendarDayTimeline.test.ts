import { beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, nextTick, ref } from 'vue'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import CalendarDayTimeline from './CalendarDayTimeline.vue'
import { useCalendarStore } from '@/stores/calendar'
import { useSettingsStore } from '@/stores/settings'
import type { CalendarSlot } from '@/types/calendar'

const baseSlot: CalendarSlot = {
  id: 'slot-1',
  title: 'Deep work',
  description: null,
  start_time: '2026-03-26T09:00:00.000Z',
  end_time: '2026-03-26T10:00:00.000Z',
  location: null,
  all_day: false,
  created_at: '2026-03-25T12:00:00.000Z',
  updated_at: '2026-03-25T12:00:00.000Z'
}

function createSlot(overrides: Partial<CalendarSlot> = {}): CalendarSlot {
  return {
    ...baseSlot,
    ...overrides
  }
}

function mountTimeline(slots: CalendarSlot[]) {
  const localSlots = ref(slots)
  const selectedSlotId = ref<string | null>(null)

  const Harness = defineComponent({
    setup() {
      return () => h(CalendarDayTimeline, {
        loading: false,
        error: null,
        slots: localSlots.value,
        selectedDate: '2026-03-26',
        selectedSlotId: selectedSlotId.value,
        'onUpdate:selectedDate': () => undefined,
        onSelect: (slotId: string) => {
          selectedSlotId.value = slotId
        }
      })
    }
  })

  const wrapper = mount(Harness)
  const calendarStore = useCalendarStore()

  return {
    wrapper,
    calendarStore,
    localSlots,
    getCard: (slotId = 'slot-1') => wrapper.get(`[data-testid="timeline-card-${slotId}"]`)
  }
}

function mockCardRect(card: ReturnType<ReturnType<typeof mountTimeline>['getCard']>, rect: Partial<DOMRect> = {}) {
  Object.defineProperty(card.element, 'getBoundingClientRect', {
    configurable: true,
    value: () => ({
      x: 0,
      y: 100,
      top: 100,
      left: 0,
      width: 240,
      height: 64,
      right: 240,
      bottom: 164,
      toJSON: () => undefined,
      ...rect
    })
  })
}

async function flushInteraction() {
  await Promise.resolve()
  await nextTick()
}

describe('CalendarDayTimeline', () => {
  beforeEach(() => {
    setActivePinia(createPinia())

    const settingsStore = useSettingsStore()
    settingsStore.settings = [{
      key: 'language',
      value: 'en',
      created_at: '2026-03-25T12:00:00.000Z',
      updated_at: '2026-03-25T12:00:00.000Z'
    } as any]

    vi.restoreAllMocks()
  })

  it('starts drag-reschedule from the normal card zone and not resize', async () => {
    const { getCard, calendarStore } = mountTimeline([createSlot()])
    const updateSlot = vi.spyOn(calendarStore, 'updateSlot').mockResolvedValue(createSlot({
      start_time: '2026-03-26T09:30:00.000Z',
      end_time: '2026-03-26T10:30:00.000Z'
    }))
    const applyOptimisticSlotUpdate = vi.spyOn(calendarStore, 'applyOptimisticSlotUpdate')
    const restoreSlot = vi.spyOn(calendarStore, 'restoreSlot')

    const card = getCard()
    mockCardRect(card)

    await card.trigger('mousedown', { button: 0, clientY: 120 })
    window.dispatchEvent(new MouseEvent('mousemove', { clientY: 144 }))
    window.dispatchEvent(new MouseEvent('mouseup', { clientY: 144 }))
    await flushInteraction()

    expect(updateSlot).toHaveBeenCalledTimes(1)
    expect(updateSlot).toHaveBeenCalledWith(
      'slot-1',
      {
        start_time: '2026-03-26T09:30:00.000Z',
        end_time: '2026-03-26T10:30:00.000Z'
      },
      'drag'
    )
    expect(applyOptimisticSlotUpdate).toHaveBeenCalledWith('slot-1', {
      start_time: '2026-03-26T09:30:00.000Z',
      end_time: '2026-03-26T10:30:00.000Z'
    })
    expect(restoreSlot).not.toHaveBeenCalled()
  })

  it('starts resize from the bottom-edge handle zone and not drag', async () => {
    const { getCard, calendarStore } = mountTimeline([createSlot()])
    const updateSlot = vi.spyOn(calendarStore, 'updateSlot').mockResolvedValue(createSlot({
      end_time: '2026-03-26T10:30:00.000Z'
    }))
    const applyOptimisticSlotUpdate = vi.spyOn(calendarStore, 'applyOptimisticSlotUpdate')

    const card = getCard()
    mockCardRect(card)

    await card.trigger('mousedown', { button: 0, clientY: 160 })
    window.dispatchEvent(new MouseEvent('mousemove', { clientY: 184 }))
    window.dispatchEvent(new MouseEvent('mouseup', { clientY: 184 }))
    await flushInteraction()

    expect(updateSlot).toHaveBeenCalledTimes(1)
    expect(updateSlot).toHaveBeenCalledWith(
      'slot-1',
      {
        end_time: '2026-03-26T10:30:00.000Z'
      },
      'drag'
    )
    expect(applyOptimisticSlotUpdate).toHaveBeenCalledWith('slot-1', {
      end_time: '2026-03-26T10:30:00.000Z'
    })
  })

  it('rolls back optimistic resize update when persistence fails', async () => {
    const { getCard, calendarStore, localSlots, wrapper } = mountTimeline([createSlot()])
    const originalSlot = createSlot()
    
    vi.spyOn(calendarStore, 'applyOptimisticSlotUpdate').mockReturnValue(originalSlot)
    vi.spyOn(calendarStore, 'updateSlot').mockResolvedValue(null)
    vi.spyOn(calendarStore, 'restoreSlot').mockImplementation((slot) => {
      localSlots.value = [slot]
    })
    
    calendarStore.error = {
      code: 'drag_failed',
      message: 'Resize failed on server',
      details: {}
    }

    const card = getCard()
    mockCardRect(card)

    await card.trigger('mousedown', { button: 0, clientY: 160 })
    window.dispatchEvent(new MouseEvent('mousemove', { clientY: 184 }))
    window.dispatchEvent(new MouseEvent('mouseup', { clientY: 184 }))
    await flushInteraction()

    expect(calendarStore.restoreSlot).toHaveBeenCalledWith(originalSlot)
    expect(localSlots.value[0].end_time).toBe('2026-03-26T10:00:00.000Z')
    expect(wrapper.text()).toContain('Resize failed on server')
  })

  it('keeps existing drag behavior working outside the resize zone', async () => {
    const { getCard, calendarStore, localSlots } = mountTimeline([createSlot()])
    vi.spyOn(calendarStore, 'updateSlot').mockImplementation(async (slotId, patch) => {
      const nextSlot = { ...localSlots.value[0], ...patch }
      localSlots.value = [nextSlot]
      return nextSlot
    })

    const card = getCard()
    mockCardRect(card)

    await card.trigger('mousedown', { button: 0, clientY: 120 })
    window.dispatchEvent(new MouseEvent('mousemove', { clientY: 96 }))
    window.dispatchEvent(new MouseEvent('mouseup', { clientY: 96 }))
    await flushInteraction()

    expect(localSlots.value[0].start_time).toBe('2026-03-26T08:30:00.000Z')
    expect(localSlots.value[0].end_time).toBe('2026-03-26T09:30:00.000Z')
  })
})
