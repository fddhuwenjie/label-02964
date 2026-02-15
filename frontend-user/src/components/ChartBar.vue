<template>
  <div class="chart-bar-container">
    <div class="chart-header" v-if="title">
      <h4>{{ title }}</h4>
      <span v-if="subtitle" class="subtitle">{{ subtitle }}</span>
    </div>
    <div class="chart-body" :style="{ height: height + 'px' }">
      <div 
        v-for="(item, idx) in data" 
        :key="item.label"
        class="bar-item"
        @mouseenter="hoveredIndex = idx"
        @mouseleave="hoveredIndex = null"
      >
        <transition name="bar-grow">
          <div 
            class="bar-fill"
            :class="type"
            :style="{ 
              height: getBarHeight(item.value) + '%',
              transitionDelay: (idx * 0.05) + 's'
            }"
          >
            <div v-if="hoveredIndex === idx" class="bar-tooltip">
              {{ item.value }}
            </div>
          </div>
        </transition>
        <div class="bar-label" :class="type">
          {{ formatLabel(item.label) }}
        </div>
        <div class="bar-value">{{ item.value }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  data: {
    type: Array,
    required: true // [{ label: 1, value: 45 }, ...]
  },
  title: {
    type: String,
    default: ''
  },
  subtitle: {
    type: String,
    default: ''
  },
  type: {
    type: String,
    default: 'red' // red, blue
  },
  height: {
    type: Number,
    default: 120
  }
})

const hoveredIndex = ref(null)

const maxValue = computed(() => {
  return Math.max(...props.data.map(d => d.value), 1)
})

const getBarHeight = (value) => {
  return (value / maxValue.value) * 100
}

const formatLabel = (label) => {
  return String(label).padStart(2, '0')
}
</script>

<style scoped>
.chart-bar-container {
  width: 100%;
}

.chart-header {
  margin-bottom: 12px;
}

.chart-header h4 {
  font-size: 14px;
  font-weight: 600;
  color: #e6edf3;
  margin: 0;
}

.subtitle {
  font-size: 11px;
  color: #8b949e;
}

.chart-body {
  display: flex;
  justify-content: space-around;
  align-items: flex-end;
  padding: 0 4px;
}

.bar-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 40px;
  cursor: pointer;
}

.bar-fill {
  width: 20px;
  min-height: 4px;
  border-radius: 4px 4px 0 0;
  transition: height 0.5s ease;
  position: relative;
}

.bar-fill.red {
  background: linear-gradient(180deg, #ef4444, #b91c1c);
}

.bar-fill.blue {
  background: linear-gradient(180deg, #3b82f6, #1d4ed8);
}

.bar-tooltip {
  position: absolute;
  top: -28px;
  left: 50%;
  transform: translateX(-50%);
  background: #1f2937;
  color: #fff;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 11px;
  white-space: nowrap;
  animation: fadeIn 0.2s ease;
}

.bar-tooltip::after {
  content: '';
  position: absolute;
  bottom: -4px;
  left: 50%;
  transform: translateX(-50%);
  border-left: 4px solid transparent;
  border-right: 4px solid transparent;
  border-top: 4px solid #1f2937;
}

.bar-label {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-weight: 600;
  color: #fff;
  margin-top: 8px;
  transition: transform 0.2s;
}

.bar-item:hover .bar-label {
  transform: scale(1.1);
}

.bar-label.red {
  background: #ef4444;
}

.bar-label.blue {
  background: #3b82f6;
}

.bar-value {
  font-size: 10px;
  color: #8b949e;
  margin-top: 4px;
}

/* Animation */
.bar-grow-enter-active {
  transition: height 0.5s ease;
}

.bar-grow-enter-from {
  height: 0 !important;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateX(-50%) translateY(4px); }
  to { opacity: 1; transform: translateX(-50%) translateY(0); }
}
</style>
