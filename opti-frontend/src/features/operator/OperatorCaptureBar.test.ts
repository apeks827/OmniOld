import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import OperatorCaptureBar from './OperatorCaptureBar.vue'
import { operatorApi } from '@/api/operator'

vi.mock('@/api/operator', () => ({
  operatorApi: {
    capture: vi.fn()
  }
}))

const mockOperatorApi = vi.mocked(operatorApi)

describe('OperatorCaptureBar', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('captures input and emits refresh event on success', async () => {
    mockOperatorApi.capture.mockResolvedValue({
      data: {
        inbox_item_id: 'item-1',
        status: 'captured',
        source: 'operator:web',
        accepted: true,
        duplicate_of: null
      },
      error: null
    })

    const wrapper = mount(OperatorCaptureBar)
    await wrapper.get('input').setValue('Call the dentist')
    await wrapper.get('button').trigger('click')
    await nextTick()

    expect(mockOperatorApi.capture).toHaveBeenCalledWith('Call the dentist', 'web')
    expect(wrapper.text()).toContain('Сохранено в операторский inbox.')
    expect(wrapper.emitted('captured')).toBeTruthy()
  })

  it('shows duplicate capture feedback as neutral success', async () => {
    mockOperatorApi.capture.mockResolvedValue({
      data: {
        inbox_item_id: 'item-1',
        status: 'captured',
        source: 'operator:web',
        accepted: true,
        duplicate_of: 'item-1'
      },
      error: null
    })

    const wrapper = mount(OperatorCaptureBar)
    await wrapper.get('input').setValue('Pay rent')
    await wrapper.get('button').trigger('click')
    await nextTick()

    expect(wrapper.text()).toContain('Это уже захвачено. Оставляем существующий элемент inbox.')
  })
})
