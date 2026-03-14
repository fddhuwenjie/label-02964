<template>
  <div class="dashboard">
    <div class="page-header">
      <div>
        <h1>数据概览</h1>
        <p class="subtitle">系统运行状态与数据统计</p>
      </div>
      <button class="btn btn-ghost" @click="loadStats">
        <span>🔄</span> 刷新
      </button>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon blue">📊</div>
        <div class="stat-info">
          <span class="stat-value">{{ stats.total_records || 0 }}</span>
          <span class="stat-label">总数据量</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon purple">📅</div>
        <div class="stat-info">
          <span class="stat-value">{{ stats.latest_period || '-' }}</span>
          <span class="stat-label">最新期号</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" :class="stats.is_trained ? 'green' : 'orange'">
          {{ stats.is_trained ? '✅' : '⏳' }}
        </div>
        <div class="stat-info">
          <span class="stat-value">{{ stats.is_trained ? '已就绪' : '未训练' }}</span>
          <span class="stat-label">模型状态</span>
        </div>
      </div>
    </div>

    <!-- 热门号码 -->
    <div class="cards-row">
      <div class="card">
        <div class="card-header"><h3>🔥 热门红球 TOP 10</h3></div>
        <div class="card-body">
          <div class="hot-balls">
            <div v-for="(count, ball) in stats.red_frequency" :key="ball" class="hot-ball-item">
              <span class="ball red">{{ String(ball).padStart(2, '0') }}</span>
              <span class="ball-count">{{ count }}次</span>
            </div>
            <div v-if="!Object.keys(stats.red_frequency || {}).length" class="empty-state">暂无数据</div>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="card-header"><h3>💙 热门蓝球 TOP 5</h3></div>
        <div class="card-body">
          <div class="hot-balls">
            <div v-for="(count, ball) in stats.blue_frequency" :key="ball" class="hot-ball-item">
              <span class="ball blue">{{ String(ball).padStart(2, '0') }}</span>
              <span class="ball-count">{{ count }}次</span>
            </div>
            <div v-if="!Object.keys(stats.blue_frequency || {}).length" class="empty-state">暂无数据</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 数据管理 -->
    <div class="card">
      <div class="card-header"><h3>⚙️ 数据管理</h3></div>
      <div class="card-body">
        
        <!-- 快速初始化 -->
        <div class="form-section highlight">
          <h4>🚀 快速初始化（推荐）</h4>
          <p class="form-hint">一键初始化700组数据并自动训练模型，符合题目要求</p>
          <div class="form-row">
            <button class="btn btn-primary btn-large" @click="handleInit700" :disabled="init700Loading">
              {{ init700Loading ? '初始化中...' : '📦 初始化700组数据' }}
            </button>
          </div>
        </div>

        <div class="divider"></div>

        <!-- 爬取数据 -->
        <div class="form-section">
          <h4>🌐 从网络爬取数据</h4>
          <p class="form-hint">支持爬取730期数据（n至n+730期），离线环境下自动使用本地生成数据</p>
          <div class="form-row">
            <div class="form-group">
              <label>起始期号</label>
              <input type="number" v-model="scrapeForm.start" class="input" />
            </div>
            <button class="btn btn-secondary" @click="handleScrape730" :disabled="scrape730Loading">
              {{ scrape730Loading ? '爬取中...' : '🔍 爬取730期' }}
            </button>
            <button class="btn btn-outline" @click="handleScrape" :disabled="scrapeLoading">
              {{ scrapeLoading ? '爬取中...' : '爬取指定范围' }}
            </button>
          </div>
        </div>

        <div class="divider"></div>

        <!-- 生成测试数据 -->
        <div class="form-section">
          <h4>🎲 生成测试数据</h4>
          <p class="form-hint">如果爬取失败，可生成随机数据进行测试</p>
          <div class="form-row">
            <div class="form-group">
              <label>数据量</label>
              <input type="number" v-model="sampleCount" class="input" min="50" max="1000" step="50" />
            </div>
            <button class="btn btn-warning" @click="handleGenerateSample" :disabled="generating">
              {{ generating ? '生成中...' : '生成数据' }}
            </button>
          </div>
        </div>

        <div class="divider"></div>

        <!-- 训练模型 -->
        <div class="form-section">
          <h4>🧠 训练预测模型</h4>
          <p class="form-hint">需要至少50期数据才能训练</p>
          <div class="form-row">
            <button class="btn btn-success" @click="handleTrain" :disabled="training || (stats.total_records || 0) < 50">
              {{ training ? '训练中...' : '训练模型' }}
            </button>
            <span v-if="(stats.total_records || 0) < 50" class="form-error">
              数据不足 ({{ stats.total_records || 0 }}/50)
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Toast -->
    <div v-if="message" class="toast" :class="messageType">{{ message }}</div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getStatistics, scrapeData, trainModel, generateSample, init700Data, scrape730Data } from '../api'

const stats = ref({})
const scrapeLoading = ref(false)
const scrape730Loading = ref(false)
const init700Loading = ref(false)
const training = ref(false)
const generating = ref(false)
const scrapeForm = ref({ start: 2024001 })
const sampleCount = ref(100)
const message = ref('')
const messageType = ref('success')

const showMessage = (msg, type = 'success') => {
  message.value = msg
  messageType.value = type
  setTimeout(() => { message.value = '' }, 4000)
}

const loadStats = async () => {
  try {
    const { data } = await getStatistics()
    stats.value = data
  } catch (e) {
    console.error(e)
  }
}

const handleInit700 = async () => {
  init700Loading.value = true
  try {
    const { data } = await init700Data()
    showMessage(data.message, 'success')
    loadStats()
  } catch (e) {
    showMessage(e.response?.data?.detail || '初始化失败', 'error')
  } finally {
    init700Loading.value = false
  }
}

const handleScrape730 = async () => {
  scrape730Loading.value = true
  try {
    const { data } = await scrape730Data(scrapeForm.value.start)
    const type = data.source && data.source.includes('本地') ? 'warning' : (data.status === 'success' ? 'success' : 'warning')
    showMessage(data.message, type)
    loadStats()
  } catch (e) {
    showMessage(e.response?.data?.detail || '爬取失败', 'error')
  } finally {
    scrape730Loading.value = false
  }
}

const handleScrape = async () => {
  scrapeLoading.value = true
  try {
    const { data } = await scrapeData(scrapeForm.value.start, scrapeForm.value.start + 99)
    const type = data.source && data.source.includes('本地') ? 'warning' : (data.status === 'success' ? 'success' : 'warning')
    showMessage(data.message, type)
    loadStats()
  } catch (e) {
    showMessage(e.response?.data?.detail || '爬取失败', 'error')
  } finally {
    scrapeLoading.value = false
  }
}

const handleTrain = async () => {
  training.value = true
  try {
    const { data } = await trainModel()
    showMessage(data.message, 'success')
    loadStats()
  } catch (e) {
    showMessage(e.response?.data?.detail || '训练失败', 'error')
  } finally {
    training.value = false
  }
}

const handleGenerateSample = async () => {
  generating.value = true
  try {
    const { data } = await generateSample(2024001, sampleCount.value)
    showMessage(data.message, 'success')
    loadStats()
  } catch (e) {
    showMessage(e.response?.data?.detail || '生成失败', 'error')
  } finally {
    generating.value = false
  }
}

onMounted(loadStats)
</script>

<style scoped>
.dashboard { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 32px;
}

.page-header h1 { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
.subtitle { color: var(--text-muted); font-size: 14px; }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 32px;
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  transition: transform 0.2s;
}

.stat-card:hover { transform: translateY(-2px); }

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.stat-icon.blue { background: rgba(59, 130, 246, 0.15); }
.stat-icon.purple { background: rgba(139, 92, 246, 0.15); }
.stat-icon.green { background: rgba(16, 185, 129, 0.15); }
.stat-icon.orange { background: rgba(245, 158, 11, 0.15); }

.stat-info { display: flex; flex-direction: column; }
.stat-value { font-size: 24px; font-weight: 700; }
.stat-label { font-size: 13px; color: var(--text-muted); }

.cards-row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 32px;
}

.card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  overflow: hidden;
}

.card-header {
  padding: 20px 24px;
  border-bottom: 1px solid var(--border);
}

.card-header h3 { font-size: 16px; font-weight: 600; }
.card-body { padding: 24px; }

.hot-balls { display: flex; flex-wrap: wrap; gap: 12px; }

.hot-ball-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.ball {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 700;
  color: white;
}

.ball.red { background: linear-gradient(135deg, #ef4444, #dc2626); }
.ball.blue { background: linear-gradient(135deg, #3b82f6, #2563eb); }
.ball-count { font-size: 11px; color: var(--text-muted); }
.empty-state { color: var(--text-muted); font-size: 14px; padding: 20px; width: 100%; text-align: center; }

.form-section { margin-bottom: 8px; }
.form-section.highlight {
  background: rgba(99, 102, 241, 0.05);
  border: 1px solid rgba(99, 102, 241, 0.2);
  border-radius: 12px;
  padding: 20px;
  margin: -8px;
  margin-bottom: 16px;
}

.form-section h4 { font-size: 15px; font-weight: 600; margin-bottom: 8px; }
.form-hint { font-size: 13px; color: var(--text-muted); margin-bottom: 16px; }

.form-row {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  flex-wrap: wrap;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-group label { font-size: 12px; color: var(--text-muted); font-weight: 500; }

.input {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px 16px;
  color: var(--text);
  font-size: 14px;
  width: 140px;
}

.input:focus { outline: none; border-color: var(--primary); }
.form-error { font-size: 12px; color: var(--danger); }
.divider { height: 1px; background: var(--border); margin: 24px 0; }

.btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 20px;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  border: none;
  transition: all 0.2s;
}

.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.btn-large { padding: 14px 28px; font-size: 15px; }

.btn-primary {
  background: linear-gradient(135deg, var(--primary), #4f46e5);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  box-shadow: 0 8px 20px rgba(99, 102, 241, 0.4);
  transform: translateY(-2px);
}

.btn-secondary {
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  color: white;
}

.btn-success {
  background: linear-gradient(135deg, var(--success), #059669);
  color: white;
}

.btn-warning {
  background: linear-gradient(135deg, var(--warning), #d97706);
  color: white;
}

.btn-outline {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text-muted);
}

.btn-outline:hover { background: rgba(255, 255, 255, 0.05); color: var(--text); }

.btn-ghost {
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-muted);
  border: 1px solid var(--border);
}

.btn-ghost:hover { background: rgba(255, 255, 255, 0.1); color: var(--text); }

.toast {
  position: fixed;
  bottom: 32px;
  right: 32px;
  padding: 16px 24px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 500;
  animation: slideIn 0.3s ease;
  z-index: 1000;
}

.toast.success { background: linear-gradient(135deg, var(--success), #059669); color: white; }
.toast.warning { background: linear-gradient(135deg, var(--warning), #d97706); color: white; }
.toast.error { background: linear-gradient(135deg, var(--danger), #dc2626); color: white; }

@keyframes slideIn {
  from { transform: translateX(100%); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}

@media (max-width: 768px) {
  .stats-grid { grid-template-columns: 1fr; }
  .cards-row { grid-template-columns: 1fr; }
  .form-row { flex-direction: column; align-items: stretch; }
  .input { width: 100%; }
}
</style>
