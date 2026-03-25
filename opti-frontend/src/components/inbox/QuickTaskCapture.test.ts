import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import QuickTaskCapture from './QuickTaskCapture.vue'
import { inboxApi } from '@/api/inbox'
import type { ApiError } from '@/types/api'

// Mock the inbox API
vi.mock('@/api/inbox', () => ({
  inboxApi: {
    captureTask: vi.fn(),
    enrichItem: vi.fn(),
    materializeItem: vi.fn()
  }
}))

const mockInboxApi = vi.mocked(inboxApi)

describe('QuickTaskCapture', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders correctly', () => {
    const wrapper = mount(QuickTaskCapture)
    
    expect(wrapper.find('.task-input').exists()).toBe(true)
    expect(wrapper.find('.submit-button').exists()).toBe(true)
    expect(wrapper.find('.task-input').attributes('placeholder')).toBe('What needs to be done?')
  })

  it('disables submit when input is empty', () => {
    const wrapper = mount(QuickTaskCapture)
    
    const button = wrapper.find('.submit-button')
    expect(button.attributes('disabled')).toBe('')
  })

  it('enables submit when input has text', async () => {
    const wrapper = mount(QuickTaskCapture)
    
    const input = wrapper.find('.task-input')
    await input.setValue('Test task')
    
    const button = wrapper.find('.submit-button')
    expect(button.attributes('disabled')).toBeUndefined()
  })

  it('handles successful task creation flow', async () => {
    // Mock successful API calls
    mockInboxApi.captureTask.mockResolvedValue({ data: { id: 'test-id' }, error: null })
    mockInboxApi.enrichItem.mockResolvedValue({ data: null, error: null })
    mockInboxApi.materializeItem.mockResolvedValue({ data: { task_id: 'task-123' }, error: null })

    const wrapper = mount(QuickTaskCapture)
    
    // Fill input and submit
    const input = wrapper.find('.task-input')
    await input.setValue('Test task')
    await wrapper.find('.submit-button').trigger('click')

    // Wait for all async steps to complete
    await new Promise(resolve => setTimeout(resolve, 0))
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()

    // Check API calls were made in sequence
    expect(mockInboxApi.captureTask).toHaveBeenCalledWith('Test task')
    expect(mockInboxApi.enrichItem).toHaveBeenCalledWith('test-id')
    expect(mockInboxApi.materializeItem).toHaveBeenCalledWith('test-id', {})

    // Check status messages
    expect(wrapper.find('.status-message').text()).toContain('Task created!')
  })

  it('handles capture failure', async () => {
    const mockError: ApiError = {
      code: 'capture_failed',
      message: 'Failed to capture task',
      details: {}
    }
    
    mockInboxApi.captureTask.mockResolvedValue({ data: null, error: mockError })

    const wrapper = mount(QuickTaskCapture)
    
    const input = wrapper.find('.task-input')
    await input.setValue('Test task')
    await wrapper.find('.submit-button').trigger('click')

    expect(wrapper.find('.error-message').text()).toContain('Failed: Failed to capture task')
    expect(mockInboxApi.enrichItem).not.toHaveBeenCalled()
    expect(mockInboxApi.materializeItem).not.toHaveBeenCalled()
  })

  it('handles enrich failure', async () => {
    const mockError: ApiError = {
      code: 'enrich_failed',
      message: 'Failed to enrich task',
      details: {}
    }
    
    mockInboxApi.captureTask.mockResolvedValue({ data: { id: 'test-id' }, error: null })
    mockInboxApi.enrichItem.mockResolvedValue({ data: null, error: mockError })

    const wrapper = mount(QuickTaskCapture)
    
    const input = wrapper.find('.task-input')
    await input.setValue('Test task')
    await wrapper.find('.submit-button').trigger('click')

    expect(wrapper.find('.error-message').text()).toContain('Failed: Failed to enrich task')
    expect(mockInboxApi.materializeItem).not.toHaveBeenCalled()
  })

  it('handles materialize failure gracefully', async () => {
    const mockError: ApiError = {
      code: 'materialize_failed',
      message: 'Failed to create task',
      details: {}
    }
    
    mockInboxApi.captureTask.mockResolvedValue({ data: { id: 'test-id' }, error: null })
    mockInboxApi.enrichItem.mockResolvedValue({ data: null, error: null })
    mockInboxApi.materializeItem.mockResolvedValue({ data: null, error: mockError })

    const wrapper = mount(QuickTaskCapture)
    
    const input = wrapper.find('.task-input')
    await input.setValue('Test task')
    await wrapper.find('.submit-button').trigger('click')

    await new Promise(resolve => setTimeout(resolve, 100)) // Wait for the partial-success message
    await wrapper.vm.$nextTick()

    // With the new graceful failure, it should show a success-like message instead of error
    expect(wrapper.find('.status-message').text()).toContain('Saved to inbox for review')
    expect(wrapper.find('.error-message').exists()).toBe(false)
  })

  it('submits on enter key', async () => {
    mockInboxApi.captureTask.mockResolvedValue({ data: { id: 'test-id' }, error: null })
    mockInboxApi.enrichItem.mockResolvedValue({ data: null, error: null })
    mockInboxApi.materializeItem.mockResolvedValue({ data: null, error: null })

    const wrapper = mount(QuickTaskCapture)
    
    const input = wrapper.find('.task-input')
    await input.setValue('Test task')
    await input.trigger('keyup.enter')

    expect(mockInboxApi.captureTask).toHaveBeenCalled()
  })

  it('clears input after successful creation', async () => {
    mockInboxApi.captureTask.mockResolvedValue({ data: { id: 'test-id' }, error: null })
    mockInboxApi.enrichItem.mockResolvedValue({ data: null, error: null })
    mockInboxApi.materializeItem.mockResolvedValue({ data: null, error: null })

    const wrapper = mount(QuickTaskCapture)
    
    const input = wrapper.find('.task-input')
    await input.setValue('Test task')
    await wrapper.find('.submit-button').trigger('click')

    // Wait for the success timeout
    await new Promise(resolve => setTimeout(resolve, 1600))
    
    const inputElement = wrapper.find('.task-input').element as HTMLInputElement
    expect(inputElement.value).toBe('')
  })
})