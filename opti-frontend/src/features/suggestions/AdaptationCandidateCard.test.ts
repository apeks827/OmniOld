import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import AdaptationCandidateCard from './AdaptationCandidateCard.vue'
import type { AdaptationCandidate } from '@/types/suggestion'

const acceptAdaptationCandidate = vi.fn()
const dismissAdaptationCandidate = vi.fn()
const push = vi.fn()

vi.mock('@/stores/suggestions', () => ({
  useSuggestionsStore: () => ({
    acceptAdaptationCandidate,
    dismissAdaptationCandidate
  })
}))

vi.mock('@/composables/useLanguage', async () => {
  const { ref, computed } = await import('vue')
  const currentLanguage = ref<'en' | 'ru'>('en')
  const dictionary = {
    suggestions: {
      candidateKinds: {
        reduce_scope: 'Reduce scope',
        schedule_buffer: 'Schedule buffer',
        increase_energy: 'Increase energy',
        delegate_task: 'Delegate task',
        create_min_viable_version: 'Create minimal version'
      },
      pending: 'Pending',
      accepted: 'Accepted',
      dismissed: 'Dismissed',
      accept: 'Accept',
      dismiss: 'Dismiss',
      cannotAccept: 'Cannot auto-accept',
      cannotAcceptHint: 'This adaptation can be reviewed, but automatic acceptance is not available yet.',
      viewCalendarSlot: 'View Calendar Slot'
    }
  }

  return {
    useLanguage: () => ({
      currentLanguage,
      t: computed(() => dictionary)
    })
  }
})

vi.mock('vue-router', () => ({
  useRouter: () => ({ push }),
  RouterLink: {
    name: 'RouterLink',
    props: ['to'],
    template: '<a :href="to"><slot /></a>'
  }
}))

function buildCandidate(overrides: Partial<AdaptationCandidate> = {}): AdaptationCandidate {
  return {
    id: 'candidate-1',
    candidate_kind: 'reduce_scope',
    target_ref: null,
    proposed_change: 'Reduce scope tomorrow',
    reason_summary: 'Capacity mismatch',
    status: 'pending',
    can_accept: false,
    acceptance: {
      can_accept: false,
      reason_code: 'not_materializable',
      reason_text: {
        ru: 'Эту адаптацию пока нельзя принять автоматически — для неё нет структурированного действия.',
        en: 'This adaptation cannot be accepted automatically yet because it has no structured action.'
      }
    },
    action_spec: null,
    applied_entity_type: null,
    applied_entity_id: null,
    applied_result: null,
    applied_at: null,
    created_at: '2026-03-25T12:00:00.000Z',
    ...overrides
  }
}

describe('AdaptationCandidateCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('hides Accept and shows a non-accept badge for unsupported pending candidates', () => {
    const wrapper = mount(AdaptationCandidateCard, {
      props: {
        candidate: buildCandidate()
      },
      global: {
        stubs: {
          RouterLink: true
        }
      }
    })

    const buttons = wrapper.findAll('button')

    expect(wrapper.text()).toContain('Cannot auto-accept')
    expect(buttons).toHaveLength(1)
    expect(buttons[0].text()).toBe('Dismiss')
    expect(acceptAdaptationCandidate).not.toHaveBeenCalled()
  })

  it('shows Accept for materializable pending candidates', () => {
    const wrapper = mount(AdaptationCandidateCard, {
      props: {
        candidate: buildCandidate({
          candidate_kind: 'schedule_buffer',
          can_accept: true,
          acceptance: {
            can_accept: true,
            reason_code: null,
            reason_text: null
          },
          action_spec: {
            action_type: 'create_calendar_slot',
            payload: {
              title: 'Buffer block',
              start_time: '2026-03-26T14:00:00',
              end_time: '2026-03-26T15:00:00',
              description: 'Reserve time',
              location: null,
              all_day: false
            }
          }
        })
      },
      global: {
        stubs: {
          RouterLink: true
        }
      }
    })

    expect(wrapper.text()).toContain('Accept')
    expect(wrapper.text()).toContain('Dismiss')
    expect(wrapper.text()).not.toContain('Cannot auto-accept')
  })
})
