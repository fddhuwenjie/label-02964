<template>
  <Teleport to="body">
    <Transition name="slide">
      <div v-if="visible" class="toast" :class="type">
        <span class="toast-icon">{{ icon }}</span>
        <span class="toast-message">{{ message }}</span>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  visible: { type: Boolean, default: false },
  message: { type: String, default: '' },
  type: { type: String, default: 'success' } // success, warning, error
})

const icon = computed(() => {
  const icons = { success: '✓', warning: '⚠', error: '✕' }
  return icons[props.type] || '✓'
})
</script>

<style scoped>
.toast {
  position: fixed;
  bottom: 32px;
  right: 32px;
  padding: 14px 24px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 500;
  display: flex;
  align-items: center;
  gap: 10px;
  z-index: 9999;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.toast.success { background: linear-gradient(135deg, #10b981, #059669); color: white; }
.toast.warning { background: linear-gradient(135deg, #f59e0b, #d97706); color: white; }
.toast.error { background: linear-gradient(135deg, #ef4444, #dc2626); color: white; }

.toast-icon {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}

.slide-enter-active { animation: slideIn 0.3s ease; }
.slide-leave-active { animation: slideOut 0.3s ease; }

@keyframes slideIn {
  from { transform: translateX(100%); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}

@keyframes slideOut {
  from { transform: translateX(0); opacity: 1; }
  to { transform: translateX(100%); opacity: 0; }
}
</style>
