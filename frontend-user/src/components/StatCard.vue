<template>
  <div class="stat-card" :class="{ clickable: clickable }" @click="handleClick">
    <div class="stat-icon" :style="{ background: iconBg }">
      <span>{{ icon }}</span>
    </div>
    <div class="stat-content">
      <transition name="count" mode="out-in">
        <span class="stat-value" :key="value">{{ formattedValue }}</span>
      </transition>
      <span class="stat-label">{{ label }}</span>
      <span v-if="subLabel" class="stat-sub">{{ subLabel }}</span>
    </div>
    <div v-if="trend" class="stat-trend" :class="trendClass">
      <span class="trend-icon">{{ trend > 0 ? '↑' : '↓' }}</span>
      <span class="trend-value">{{ Math.abs(trend) }}%</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  icon: {
    type: String,
    default: '📊'
  },
  value: {
    type: [Number, String],
    required: true
  },
  label: {
    type: String,
    required: true
  },
  subLabel: {
    type: String,
    default: ''
  },
  format: {
    type: String,
    default: 'number' // number, percent, text
  },
  color: {
    type: String,
    default: 'blue' // blue, green, purple, orange, red
  },
  trend: {
    type: Number,
    default: null
  },
  clickable: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['click'])

const colorMap = {
  blue: 'rgba(59, 130, 246, 0.15)',
  green: 'rgba(16, 185, 129, 0.15)',
  purple: 'rgba(139, 92, 246, 0.15)',
  orange: 'rgba(245, 158, 11, 0.15)',
  red: 'rgba(239, 68, 68, 0.15)'
}

const iconBg = computed(() => colorMap[props.color] || colorMap.blue)

const formattedValue = computed(() => {
  if (props.format === 'percent') {
    return typeof props.value === 'number' ? `${(props.value * 100).toFixed(1)}%` : props.value
  }
  if (props.format === 'number' && typeof props.value === 'number') {
    return props.value.toLocaleString()
  }
  return props.value
})

const trendClass = computed(() => ({
  positive: props.trend > 0,
  negative: props.trend < 0
}))

const handleClick = () => {
  if (props.clickable) {
    emit('click')
  }
}
</script>

<style scoped>
.stat-card {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  transition: all 0.3s ease;
}

.stat-card.clickable {
  cursor: pointer;
}

.stat-card.clickable:hover {
  background: rgba(255, 255, 255, 0.04);
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
}

.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-value {
  display: block;
  font-size: 20px;
  font-weight: 700;
  color: #58a6ff;
  line-height: 1.2;
}

.stat-label {
  display: block;
  font-size: 12px;
  color: #8b949e;
  margin-top: 2px;
}

.stat-sub {
  display: block;
  font-size: 10px;
  color: #6e7681;
  margin-top: 2px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
}

.stat-trend.positive {
  background: rgba(16, 185, 129, 0.15);
  color: #10b981;
}

.stat-trend.negative {
  background: rgba(239, 68, 68, 0.15);
  color: #ef4444;
}

/* Animation */
.count-enter-active,
.count-leave-active {
  transition: all 0.3s ease;
}

.count-enter-from {
  opacity: 0;
  transform: translateY(-10px);
}

.count-leave-to {
  opacity: 0;
  transform: translateY(10px);
}
</style>
