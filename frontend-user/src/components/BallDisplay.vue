<template>
  <div class="ball-display" :class="{ small: size === 'small', mini: size === 'mini' }">
    <transition-group name="ball-pop" tag="div" class="balls-container">
      <span 
        v-for="(ball, idx) in redBalls" 
        :key="'red-' + ball"
        class="ball red"
        :style="{ animationDelay: animated ? (idx * 0.1) + 's' : '0s' }"
      >
        {{ formatBall(ball) }}
      </span>
      <span v-if="showDivider" key="divider" class="divider">+</span>
      <span 
        key="blue"
        class="ball blue"
        :style="{ animationDelay: animated ? '0.6s' : '0s' }"
      >
        {{ formatBall(blueBall) }}
      </span>
    </transition-group>
  </div>
</template>

<script setup>
defineProps({
  redBalls: {
    type: Array,
    required: true
  },
  blueBall: {
    type: Number,
    required: true
  },
  size: {
    type: String,
    default: 'normal' // normal, small, mini
  },
  showDivider: {
    type: Boolean,
    default: true
  },
  animated: {
    type: Boolean,
    default: false
  }
})

const formatBall = (ball) => String(ball).padStart(2, '0')
</script>

<style scoped>
.ball-display {
  display: inline-flex;
}

.balls-container {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.ball {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
  font-weight: 600;
  color: #fff;
  transition: transform 0.2s, box-shadow 0.2s;
}

.ball:hover {
  transform: scale(1.1);
}

.ball.red {
  background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
  box-shadow: 0 4px 12px rgba(239, 68, 68, 0.3);
}

.ball.blue {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

.divider {
  color: #8b949e;
  font-size: 18px;
  padding: 0 4px;
}

/* Small size */
.small .ball {
  width: 32px;
  height: 32px;
  font-size: 13px;
}

.small .balls-container {
  gap: 4px;
}

.small .divider {
  font-size: 14px;
}

/* Mini size */
.mini .ball {
  width: 24px;
  height: 24px;
  font-size: 10px;
}

.mini .balls-container {
  gap: 3px;
}

.mini .divider {
  font-size: 12px;
  padding: 0 2px;
}

/* Animation */
.ball-pop-enter-active {
  animation: popIn 0.4s ease backwards;
}

@keyframes popIn {
  0% {
    transform: scale(0);
    opacity: 0;
  }
  60% {
    transform: scale(1.15);
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}
</style>
