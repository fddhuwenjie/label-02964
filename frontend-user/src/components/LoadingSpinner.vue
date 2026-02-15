<template>
  <div class="loading-container" :class="{ fullscreen: fullscreen, inline: !fullscreen }">
    <div class="spinner" :class="size">
      <div class="ball ball-1"></div>
      <div class="ball ball-2"></div>
      <div class="ball ball-3"></div>
    </div>
    <p v-if="text" class="loading-text">{{ text }}</p>
  </div>
</template>

<script setup>
defineProps({
  text: {
    type: String,
    default: ''
  },
  size: {
    type: String,
    default: 'medium' // small, medium, large
  },
  fullscreen: {
    type: Boolean,
    default: false
  }
})
</script>

<style scoped>
.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.loading-container.fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(13, 17, 23, 0.9);
  z-index: 1000;
}

.loading-container.inline {
  padding: 20px;
}

.spinner {
  display: flex;
  gap: 8px;
}

.ball {
  border-radius: 50%;
  animation: bounce 1.4s ease-in-out infinite;
}

.ball-1 {
  background: #ef4444;
  animation-delay: 0s;
}

.ball-2 {
  background: #f59e0b;
  animation-delay: 0.2s;
}

.ball-3 {
  background: #3b82f6;
  animation-delay: 0.4s;
}

/* Sizes */
.spinner.small .ball {
  width: 8px;
  height: 8px;
}

.spinner.medium .ball {
  width: 12px;
  height: 12px;
}

.spinner.large .ball {
  width: 16px;
  height: 16px;
}

.loading-text {
  font-size: 14px;
  color: #8b949e;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes bounce {
  0%, 80%, 100% {
    transform: translateY(0);
  }
  40% {
    transform: translateY(-12px);
  }
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
</style>
