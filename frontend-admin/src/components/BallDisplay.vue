<template>
  <div class="ball-display" :class="{ small: size === 'small', mini: size === 'mini' }">
    <span 
      v-for="ball in redBalls" 
      :key="'r' + ball" 
      class="ball red"
    >
      {{ formatBall(ball) }}
    </span>
    <span v-if="showDivider" class="divider">+</span>
    <span class="ball blue">{{ formatBall(blueBall) }}</span>
  </div>
</template>

<script setup>
defineProps({
  redBalls: { type: Array, required: true },
  blueBall: { type: Number, required: true },
  size: { type: String, default: 'normal' }, // normal, small, mini
  showDivider: { type: Boolean, default: true }
})

const formatBall = (ball) => String(ball).padStart(2, '0')
</script>

<style scoped>
.ball-display {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.ball-display.small { gap: 6px; }
.ball-display.mini { gap: 4px; }

.ball {
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  color: white;
}

/* Normal size */
.ball-display:not(.small):not(.mini) .ball {
  width: 44px;
  height: 44px;
  font-size: 16px;
}

/* Small size */
.ball-display.small .ball {
  width: 36px;
  height: 36px;
  font-size: 13px;
}

/* Mini size */
.ball-display.mini .ball {
  width: 28px;
  height: 28px;
  font-size: 11px;
}

.ball.red {
  background: linear-gradient(135deg, #ef4444, #dc2626);
  box-shadow: 0 4px 12px rgba(239, 68, 68, 0.3);
}

.ball.blue {
  background: linear-gradient(135deg, #3b82f6, #2563eb);
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

.divider {
  color: var(--text-muted);
  font-size: 18px;
  padding: 0 4px;
}

.ball-display.small .divider { font-size: 14px; }
.ball-display.mini .divider { font-size: 12px; display: none; }
</style>
