<template>
  <div class="predict-page">
    <div class="page-header">
      <div>
        <h1>预测中心</h1>
        <p class="subtitle">AI智能号码推荐</p>
      </div>
    </div>

    <div class="predict-grid">
      <!-- 预测卡片 -->
      <div class="predict-card">
        <div class="card-glow"></div>
        <div class="card-content">
          <div class="card-icon">🎯</div>
          <h2>获取预测号码</h2>
          <p class="card-desc">基于历史数据的AI智能分析</p>
          
          <button class="predict-btn" @click="handlePredict" :disabled="loading">
            <span class="btn-icon">{{ loading ? '⏳' : '✨' }}</span>
            <span>{{ loading ? '分析中...' : '生成预测' }}</span>
          </button>

          <div v-if="prediction" class="result-box">
            <div class="result-header">
              <span class="result-label">预测期号</span>
              <span class="result-period">第 {{ prediction.next_period }} 期</span>
            </div>
            
            <div class="result-date" v-if="prediction.predict_date">
              <span>📅 开奖日期: {{ prediction.predict_date }}</span>
            </div>
            
            <div class="result-balls">
              <div class="balls-group">
                <span v-for="(ball, idx) in prediction.red_balls" :key="idx" 
                      class="ball red" :style="{ animationDelay: idx * 0.1 + 's' }">
                  {{ String(ball).padStart(2, '0') }}
                </span>
              </div>
              <span class="ball-plus">+</span>
              <span class="ball blue">{{ String(prediction.blue_ball).padStart(2, '0') }}</span>
            </div>

            <div class="confidence-bar">
              <div class="confidence-header">
                <span>置信度</span>
                <span class="confidence-value">{{ (prediction.confidence * 100).toFixed(1) }}%</span>
              </div>
              <div class="confidence-track">
                <div class="confidence-fill" :style="{ width: prediction.confidence * 100 + '%' }"></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 预测历史 -->
      <div class="history-card">
        <div class="card-header">
          <h3>📋 预测历史</h3>
          <span class="badge">{{ predictions.length }} 条</span>
        </div>
        
        <div class="history-list">
          <div v-for="item in predictions" :key="item.period + item.created_at" class="history-item">
            <div class="item-header">
              <span class="item-period">第 {{ item.period }} 期</span>
              <span class="item-date">{{ item.predict_date }}</span>
            </div>
            <div class="item-balls">
              <span v-for="b in item.red_balls" :key="b" class="mini-ball red">{{ String(b).padStart(2, '0') }}</span>
              <span class="mini-ball blue">{{ String(item.blue_ball).padStart(2, '0') }}</span>
            </div>
            <div class="item-footer">
              <span class="item-confidence">置信度 {{ (item.confidence * 100).toFixed(0) }}%</span>
              <span class="item-time">{{ formatTime(item.created_at) }}</span>
            </div>
          </div>
          
          <div v-if="!predictions.length" class="empty-state">
            <p>暂无预测记录</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getPrediction, getPredictions } from '../api'
import { useToast } from '../composables/useToast'

const { showToast } = useToast()

const loading = ref(false)
const prediction = ref(null)
const predictions = ref([])

const handlePredict = async () => {
  loading.value = true
  try {
    const { data } = await getPrediction()
    prediction.value = data.prediction
    showToast('预测成功', 'success')
    loadPredictions()
  } catch (e) {
    showToast(e.response?.data?.detail || '预测失败，请先训练模型', 'error')
  } finally {
    loading.value = false
  }
}

const loadPredictions = async () => {
  try {
    const { data } = await getPredictions()
    predictions.value = data
  } catch (e) {
    console.error(e)
  }
}

const formatTime = (isoString) => {
  if (!isoString) return '-'
  const date = new Date(isoString)
  return date.toLocaleString('zh-CN', { 
    month: '2-digit', 
    day: '2-digit', 
    hour: '2-digit', 
    minute: '2-digit' 
  })
}

onMounted(loadPredictions)
</script>

<style scoped>
.predict-page {
  max-width: 1200px;
}

.page-header {
  margin-bottom: 32px;
}

.page-header h1 {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 4px;
}

.subtitle {
  color: var(--text-muted);
  font-size: 14px;
}

.predict-grid {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 24px;
}

/* 预测卡片 */
.predict-card {
  position: relative;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 40px;
  overflow: hidden;
}

.card-glow {
  position: absolute;
  top: -100px;
  right: -100px;
  width: 300px;
  height: 300px;
  background: radial-gradient(circle, rgba(99, 102, 241, 0.15) 0%, transparent 70%);
  pointer-events: none;
}

.card-content {
  position: relative;
  z-index: 1;
  text-align: center;
}

.card-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.card-content h2 {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 8px;
}

.card-desc {
  color: var(--text-muted);
  font-size: 14px;
  margin-bottom: 32px;
}

.predict-btn {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
  border: none;
  color: white;
  padding: 16px 40px;
  border-radius: 14px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.predict-btn:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow: 0 15px 35px rgba(99, 102, 241, 0.4);
}

.predict-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.result-box {
  margin-top: 40px;
  padding: 32px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border);
  border-radius: 16px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.result-label {
  font-size: 13px;
  color: var(--text-muted);
}

.result-period {
  font-size: 14px;
  font-weight: 600;
  color: var(--primary-light);
}

.result-date {
  text-align: center;
  margin-bottom: 20px;
  font-size: 14px;
  color: var(--primary-light);
}

.result-balls {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-bottom: 28px;
  flex-wrap: wrap;
}

.balls-group {
  display: flex;
  gap: 10px;
}

.ball-plus {
  color: var(--text-muted);
  font-size: 20px;
  padding: 0 4px;
}

.ball {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 700;
  color: white;
  animation: popIn 0.4s ease backwards;
}

.ball.red {
  background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
  box-shadow: 0 6px 20px rgba(239, 68, 68, 0.35);
}

.ball.blue {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.35);
}

@keyframes popIn {
  0% { transform: scale(0); opacity: 0; }
  60% { transform: scale(1.15); }
  100% { transform: scale(1); opacity: 1; }
}

.confidence-bar {
  max-width: 300px;
  margin: 0 auto;
}

.confidence-header {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  margin-bottom: 8px;
}

.confidence-header span:first-child {
  color: var(--text-muted);
}

.confidence-value {
  color: var(--primary-light);
  font-weight: 600;
}

.confidence-track {
  height: 8px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 4px;
  overflow: hidden;
}

.confidence-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--secondary));
  border-radius: 4px;
  transition: width 0.6s ease;
}

/* 历史卡片 */
.history-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.card-header {
  padding: 20px 24px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h3 {
  font-size: 16px;
  font-weight: 600;
}

.badge {
  background: rgba(99, 102, 241, 0.15);
  color: var(--primary-light);
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
}

.history-list {
  flex: 1;
  overflow-y: auto;
  max-height: 500px;
  padding: 12px;
}

.history-item {
  padding: 16px;
  border-radius: 12px;
  margin-bottom: 8px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid transparent;
  transition: border-color 0.2s;
}

.history-item:hover {
  border-color: var(--border);
}

.item-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
}

.item-period {
  font-size: 13px;
  font-weight: 600;
}

.item-confidence {
  font-size: 12px;
  color: var(--primary-light);
}

.item-date {
  font-size: 11px;
  color: var(--success);
}

.item-balls {
  display: flex;
  gap: 4px;
  margin-bottom: 8px;
}

.mini-ball {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 600;
  color: white;
}

.mini-ball.red {
  background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
}

.mini-ball.blue {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
}

.item-footer {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
}

.item-confidence {
  font-size: 11px;
  color: var(--primary-light);
}

.item-time {
  font-size: 11px;
  color: var(--text-muted);
}

.empty-state {
  padding: 40px 20px;
  text-align: center;
  color: var(--text-muted);
  font-size: 14px;
}

/* 响应式 */
@media (max-width: 900px) {
  .predict-grid {
    grid-template-columns: 1fr;
  }
  .history-card {
    max-height: none;
  }
  .history-list {
    max-height: 400px;
  }
}
</style>
