<template>
  <div class="quick-task-capture">
    <div class="input-container">
      <input
        v-model="inputText"
        type="text"
        placeholder="What needs to be done?"
        class="task-input"
        :disabled="isProcessing"
        @keyup.enter="handleSubmit"
      />
      <button
        class="submit-button"
        :disabled="!inputText.trim() || isProcessing"
        @click="handleSubmit"
      >
        <span v-if="!isProcessing">Add</span>
        <span v-else class="spinner">⚡</span>
      </button>
    </div>

    <!-- Status display -->
    <div v-if="statusMessage" class="status-display">
      <div class="status-message" :class="statusClass">
        {{ statusMessage }}
      </div>
    </div>

    <!-- Error display -->
    <div v-if="errorMessage" class="error-display">
      <div class="error-message">
        {{ errorMessage }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { inboxApi } from '@/api/inbox'
import type { ApiError } from '@/types/api'

const emit = defineEmits<{
  created: []
}>()

const inputText = ref('')
const isProcessing = ref(false)
const statusMessage = ref('')
const errorMessage = ref('')
const statusClass = ref('')

const handleSubmit = async () => {
  if (!inputText.value.trim() || isProcessing.value) {
    return
  }

  isProcessing.value = true
  errorMessage.value = ''
  
  try {
    // Step 1: Capture
    setStatus('Capturing...', 'capturing')
    const captureResult = await inboxApi.captureTask(inputText.value.trim())
    
    if (captureResult.error) {
      throw captureResult.error
    }

    const itemId = captureResult.data?.id
    if (!itemId) {
      throw { code: 'capture_failed', message: 'Failed to capture task' }
    }

    // Step 2: Enrich
    setStatus('Processing...', 'enriching')
    const enrichResult = await inboxApi.enrichItem(itemId)
    
    if (enrichResult.error) {
      throw enrichResult.error
    }

    // Step 3: Materialize
    setStatus('Creating task...', 'materializing')
    const materializeResult = await inboxApi.materializeItem(itemId, {})
    
    if (materializeResult.error) {
      // Graceful failure: item stays in inbox for manual materialization
      setStatus('Saved to inbox for review', 'partial-success')
      setTimeout(() => {
        inputText.value = ''
        statusMessage.value = ''
        statusClass.value = ''
        isProcessing.value = false
      }, 2000)
      return
    }

    // Success
    setStatus('Task created!', 'success')
    
    // Clear input and reset after success
    setTimeout(() => {
      inputText.value = ''
      statusMessage.value = ''
      statusClass.value = ''
      isProcessing.value = false
      emit('created')
    }, 1500)
    
  } catch (error) {
    const apiError = error as ApiError
    errorMessage.value = `Failed: ${apiError.message}`
    statusMessage.value = ''
    statusClass.value = ''
    isProcessing.value = false
  }
}

const setStatus = (message: string, className: string) => {
  statusMessage.value = message
  statusClass.value = className
}
</script>

<style scoped>
.quick-task-capture {
  max-width: 400px;
  margin: 0 auto;
}

.input-container {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.task-input {
  flex: 1;
  padding: 12px 16px;
  border: 2px solid #e5e7eb;
  border-radius: 8px;
  font-size: 14px;
  transition: all 0.2s;
}

.task-input:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.task-input:disabled {
  background-color: #f9fafb;
  color: #9ca3af;
  cursor: not-allowed;
}

.submit-button {
  padding: 12px 20px;
  background-color: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.submit-button:hover:not(:disabled) {
  background-color: #2563eb;
}

.submit-button:disabled {
  background-color: #9ca3af;
  cursor: not-allowed;
}

.spinner {
  display: inline-block;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.status-display {
  margin-bottom: 8px;
}

.status-message {
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 500;
}

.status-message.capturing {
  background-color: #fef3c7;
  color: #92400e;
}

.status-message.enriching {
  background-color: #dbeafe;
  color: #1e40af;
}

.status-message.materializing {
  background-color: #d1fae5;
  color: #065f46;
}

.status-message.success {
  background-color: #d1fae5;
  color: #065f46;
}

.status-message.partial-success {
  background-color: #fef3c7;
  color: #92400e;
}

.error-display {
  margin-bottom: 8px;
}

.error-message {
  padding: 8px 12px;
  background-color: #fee2e2;
  color: #991b1b;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 500;
}
</style>