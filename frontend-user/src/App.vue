<template>
  <div class="app">
    <div class="container">
      <!-- 头部 -->
      <header>
        <h1>🎱 彩票预测</h1>
        <p>智能分析 · 数据驱动</p>
      </header>

      <!-- 导航标签 -->
      <nav class="tabs">
        <button 
          v-for="tab in tabs" 
          :key="tab.id" 
          :class="['tab', { active: activeTab === tab.id }]"
          @click="switchTab(tab.id)"
        >
          <span class="tab-icon">{{ tab.icon }}</span>
          <span class="tab-label">{{ tab.name }}</span>
        </button>
      </nav>

      <!-- 系统状态 -->
      <transition name="fade">
        <div v-if="!systemReady && activeTab === 'predict'" class="status-card">
          <p>{{ statusText }}</p>
          <button v-if="!initializing" @click="initSystem" class="btn-init">
            {{ stats.total_records ? '训练模型' : '初始化系统' }}
          </button>
          <LoadingSpinner v-else text="初始化中..." size="small" />
        </div>
      </transition>

      <!-- 预测页面 -->
      <transition name="slide-fade" mode="out-in">
        <div v-if="activeTab === 'predict'" key="predict" class="tab-content">
          <div class="main-card">
            <div class="card-header">
              <span>预测号码</span>
              <transition name="pop">
                <span v-if="prediction" class="period-tag">第 {{ prediction.next_period }} 期</span>
              </transition>
            </div>
            
            <div class="card-body">
              <transition name="scale" mode="out-in">
                <div v-if="prediction" key="result" class="result">
                  <BallDisplay 
                    :red-balls="prediction.red_balls" 
                    :blue-ball="prediction.blue_ball"
                    :animated="true"
                  />
                  <div class="meta">
                    <span>📅 {{ prediction.predict_date || '-' }}</span>
                    <span>🎯 {{ (prediction.confidence * 100).toFixed(1) }}%</span>
                  </div>
                  <div class="confidence-bar">
                    <div class="confidence-fill" :style="{ width: (prediction.confidence * 100) + '%' }"></div>
                  </div>
                </div>
                <div v-else key="empty" class="empty">
                  <div class="empty-icon">🎯</div>
                  <p>点击下方按钮获取预测号码</p>
                </div>
              </transition>
            </div>
            
            <button class="btn-predict" @click="getPrediction" :disabled="loading || !systemReady">
              <LoadingSpinner v-if="loading" size="small" />
              <span v-else>{{ loading ? '分析中...' : '获取预测' }}</span>
            </button>
          </div>

          <!-- 预测历史 -->
          <transition name="slide-up">
            <div class="section-card" v-if="predictions.length">
              <h3>📋 预测历史</h3>
              <div class="prediction-list">
                <transition-group name="list">
                  <div v-for="item in predictions.slice(0, 5)" :key="item.period + '-' + item.created_at" class="prediction-item">
                    <div class="pred-header">
                      <span class="pred-period">第 {{ item.period }} 期</span>
                      <span class="pred-confidence">{{ (item.confidence * 100).toFixed(0) }}%</span>
                    </div>
                    <BallDisplay 
                      :red-balls="item.red_balls" 
                      :blue-ball="item.blue_ball"
                      size="mini"
                      :show-divider="false"
                    />
                    <div class="pred-time">{{ formatTime(item.created_at) }}</div>
                  </div>
                </transition-group>
              </div>
            </div>
          </transition>
        </div>

        <!-- 历史数据页面 -->
        <div v-else-if="activeTab === 'history'" key="history" class="tab-content">
          <div class="section-card">
            <div class="section-header">
              <h3>📜 开奖历史</h3>
              <div class="search-box">
                <input 
                  type="text" 
                  v-model="searchPeriod" 
                  placeholder="搜索期号..."
                  @input="filterHistory"
                />
              </div>
            </div>
            
            <transition-group name="list" tag="div" class="history-list" v-if="filteredHistory.length">
              <div v-for="item in filteredHistory" :key="item.period" class="history-item">
                <div class="history-header">
                  <span class="period">{{ item.period }}期</span>
                  <span class="date">{{ item.draw_date }}</span>
                </div>
                <BallDisplay 
                  :red-balls="item.red_balls" 
                  :blue-ball="item.blue_ball"
                  size="small"
                  :show-divider="false"
                />
              </div>
            </transition-group>
            <div v-else class="empty-state">
              <div class="empty-icon">📭</div>
              <p>{{ searchPeriod ? '未找到匹配的期号' : '暂无历史数据' }}</p>
            </div>
            
            <div class="pagination" v-if="totalPages > 1">
              <button @click="prevPage" :disabled="currentPage === 1">
                <span>‹</span> 上一页
              </button>
              <span class="page-info">{{ currentPage }} / {{ totalPages }}</span>
              <button @click="nextPage" :disabled="currentPage === totalPages">
                下一页 <span>›</span>
              </button>
            </div>
          </div>
        </div>

        <!-- 统计分析页面 -->
        <div v-else-if="activeTab === 'stats'" key="stats" class="tab-content">
          <!-- 数据统计卡片 -->
          <div class="stats-cards" v-if="stats.total_records">
            <StatCard 
              icon="📊" 
              :value="stats.total_records" 
              label="历史数据" 
              color="blue"
            />
            <StatCard 
              icon="📅" 
              :value="stats.latest_period || '-'" 
              label="最新期号" 
              format="text"
              color="purple"
            />
            <StatCard 
              icon="🎯" 
              :value="stats.is_trained ? '已就绪' : '未训练'" 
              label="模型状态" 
              format="text"
              :color="stats.is_trained ? 'green' : 'orange'"
            />
          </div>

          <!-- 模型指标 -->
          <div class="metrics-section" v-if="stats.model_metrics">
            <h3>🎯 模型评估指标</h3>
            <div class="metrics-grid">
              <StatCard 
                icon="✓" 
                :value="stats.model_metrics.accuracy" 
                label="准确率" 
                format="percent"
                color="green"
              />
              <StatCard 
                icon="◎" 
                :value="stats.model_metrics.precision" 
                label="精确率" 
                format="percent"
                color="blue"
              />
              <StatCard 
                icon="↺" 
                :value="stats.model_metrics.recall" 
                label="召回率" 
                format="percent"
                color="purple"
              />
              <StatCard 
                icon="F1" 
                :value="stats.model_metrics.f1_score" 
                label="F1分数" 
                format="percent"
                color="orange"
              />
              <StatCard 
                icon="🔴" 
                :value="stats.model_metrics.red_ball_accuracy || 0" 
                label="红球命中率" 
                format="percent"
                color="red"
              />
              <StatCard 
                icon="🔵" 
                :value="stats.model_metrics.blue_ball_accuracy || 0" 
                label="蓝球命中率" 
                format="percent"
                color="blue"
              />
            </div>
          </div>

          <!-- 热门号码图表 -->
          <div class="chart-section" v-if="redFrequencyData.length">
            <ChartBar 
              :data="redFrequencyData" 
              title="🔥 热门红球 TOP 10"
              type="red"
              :height="120"
            />
          </div>

          <div class="chart-section" v-if="blueFrequencyData.length">
            <ChartBar 
              :data="blueFrequencyData" 
              title="💙 热门蓝球 TOP 5"
              type="blue"
              :height="100"
            />
          </div>

          <!-- 遗漏值分析 -->
          <div class="missing-section" v-if="Object.keys(stats.red_missing_top5 || {}).length">
            <h3>⏰ 遗漏值分析</h3>
            <div class="missing-grid">
              <div class="missing-group">
                <h4>红球遗漏 TOP 5</h4>
                <div class="missing-list">
                  <div v-for="(count, ball) in stats.red_missing_top5" :key="ball" class="missing-item">
                    <span class="mini-ball red">{{ String(ball).padStart(2, '0') }}</span>
                    <div class="missing-bar">
                      <div class="missing-fill" :style="{ width: Math.min(count * 5, 100) + '%' }"></div>
                    </div>
                    <span class="missing-count">{{ count }}期</span>
                  </div>
                </div>
              </div>
              <div class="missing-group">
                <h4>蓝球遗漏 TOP 3</h4>
                <div class="missing-list">
                  <div v-for="(count, ball) in stats.blue_missing_top3" :key="ball" class="missing-item">
                    <span class="mini-ball blue">{{ String(ball).padStart(2, '0') }}</span>
                    <div class="missing-bar">
                      <div class="missing-fill blue" :style="{ width: Math.min(count * 5, 100) + '%' }"></div>
                    </div>
                    <span class="missing-count">{{ count }}期</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 分析报告页面 -->
        <div v-else-if="activeTab === 'analysis'" key="analysis" class="tab-content">
          <div class="analysis-section" v-if="analysis">
            <h3>📈 数据分析报告</h3>
            <div class="analysis-grid">
              <div class="analysis-item">
                <span class="analysis-label">平均奇数个数</span>
                <span class="analysis-value">{{ analysis.avg_odd_count }}</span>
                <div class="analysis-bar">
                  <div class="analysis-fill" :style="{ width: (analysis.avg_odd_count / 6 * 100) + '%' }"></div>
                </div>
                <span class="analysis-hint">理论值: 3.0</span>
              </div>
              <div class="analysis-item">
                <span class="analysis-label">平均大号个数</span>
                <span class="analysis-value">{{ analysis.avg_big_count }}</span>
                <div class="analysis-bar">
                  <div class="analysis-fill" :style="{ width: (analysis.avg_big_count / 6 * 100) + '%' }"></div>
                </div>
                <span class="analysis-hint">大号: 17-33</span>
              </div>
              <div class="analysis-item full-width">
                <span class="analysis-label">平均和值</span>
                <span class="analysis-value">{{ analysis.avg_sum_value }}</span>
                <div class="analysis-bar">
                  <div class="analysis-fill" :style="{ width: (analysis.avg_sum_value / 183 * 100) + '%' }"></div>
                </div>
                <span class="analysis-hint">范围: {{ analysis.sum_range?.[0] }} - {{ analysis.sum_range?.[1] }} (理论: 21-183)</span>
              </div>
            </div>
            
            <!-- 热门配对 -->
            <div class="pairs-section" v-if="analysis.top_pairs?.length">
              <h4>🔗 热门号码配对</h4>
              <div class="pairs-list">
                <transition-group name="list">
                  <div v-for="(pair, idx) in analysis.top_pairs.slice(0, 5)" :key="idx" class="pair-item">
                    <span class="pair-rank">#{{ idx + 1 }}</span>
                    <div class="pair-balls">
                      <span class="mini-ball red">{{ String(pair.pair[0]).padStart(2, '0') }}</span>
                      <span class="pair-plus">+</span>
                      <span class="mini-ball red">{{ String(pair.pair[1]).padStart(2, '0') }}</span>
                    </div>
                    <div class="pair-bar">
                      <div class="pair-fill" :style="{ width: (pair.count / analysis.top_pairs[0].count * 100) + '%' }"></div>
                    </div>
                    <span class="pair-count">{{ pair.count }}次</span>
                  </div>
                </transition-group>
              </div>
            </div>
            
            <!-- 近期趋势 -->
            <div class="trend-section" v-if="analysis.recent_trend">
              <h4>📊 近期趋势</h4>
              <div class="trend-row">
                <span class="trend-label">热门红球:</span>
                <div class="trend-balls">
                  <transition-group name="pop">
                    <span v-for="b in analysis.recent_trend.hot_reds" :key="b" class="mini-ball red">
                      {{ String(b).padStart(2, '0') }}
                    </span>
                  </transition-group>
                </div>
              </div>
              <div class="trend-row">
                <span class="trend-label">热门蓝球:</span>
                <div class="trend-balls">
                  <transition-group name="pop">
                    <span v-for="b in analysis.recent_trend.hot_blues" :key="b" class="mini-ball blue">
                      {{ String(b).padStart(2, '0') }}
                    </span>
                  </transition-group>
                </div>
              </div>
            </div>

            <!-- 策略权重 -->
            <div class="strategy-section" v-if="analysis.strategy_weights">
              <h4>⚙️ 预测策略权重</h4>
              <div class="strategy-list">
                <div class="strategy-item" v-for="(value, key) in strategyLabels" :key="key">
                  <span class="strategy-name">{{ value }}</span>
                  <div class="strategy-bar">
                    <div class="strategy-fill" :style="{ width: (analysis.strategy_weights[key] * 100) + '%' }"></div>
                  </div>
                  <span class="strategy-value">{{ (analysis.strategy_weights[key] * 100).toFixed(0) }}%</span>
                </div>
              </div>
            </div>
          </div>
          
          <div v-else class="empty-state">
            <LoadingSpinner v-if="loadingAnalysis" text="加载分析数据..." />
            <template v-else>
              <div class="empty-icon">📈</div>
              <p>暂无分析数据</p>
            </template>
          </div>
        </div>
      </transition>

      <!-- 底部 -->
      <footer>
        <p>⚠️ 仅供娱乐，请理性购彩</p>
        <p class="version">v2.2.0</p>
      </footer>
    </div>

    <!-- Toast -->
    <Toast v-model="showToast" :message="toastMessage" :type="toastType" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import axios from 'axios'
import BallDisplay from './components/BallDisplay.vue'
import StatCard from './components/StatCard.vue'
import ChartBar from './components/ChartBar.vue'
import Toast from './components/Toast.vue'
import LoadingSpinner from './components/LoadingSpinner.vue'

const api = axios.create({ baseURL: '/api', timeout: 60000 })

// 状态
const loading = ref(false)
const initializing = ref(false)
const loadingAnalysis = ref(false)
const prediction = ref(null)
const predictions = ref([])
const history = ref([])
const stats = ref({})
const analysis = ref(null)
const activeTab = ref('predict')

// Toast
const showToast = ref(false)
const toastMessage = ref('')
const toastType = ref('info')

// 分页
const currentPage = ref(1)
const pageSize = 15
const searchPeriod = ref('')

// 标签配置
const tabs = [
  { id: 'predict', name: '预测', icon: '🎯' },
  { id: 'history', name: '历史', icon: '📜' },
  { id: 'stats', name: '统计', icon: '📊' },
  { id: 'analysis', name: '分析', icon: '📈' }
]

const strategyLabels = {
  frequency: '频率分析',
  hot_cold: '冷热分析',
  missing: '遗漏分析',
  combination: '组合分析'
}

// 计算属性
const systemReady = computed(() => stats.value.total_records >= 50 && stats.value.is_trained)
const statusText = computed(() => {
  if (!stats.value.total_records) return '系统需要初始化数据'
  if (!stats.value.is_trained) return '模型需要训练'
  return '系统就绪'
})

const redFrequencyData = computed(() => {
  if (!stats.value.red_frequency) return []
  return Object.entries(stats.value.red_frequency).map(([label, value]) => ({ label: Number(label), value }))
})

const blueFrequencyData = computed(() => {
  if (!stats.value.blue_frequency) return []
  return Object.entries(stats.value.blue_frequency).map(([label, value]) => ({ label: Number(label), value }))
})

const filteredHistory = computed(() => {
  let data = history.value
  if (searchPeriod.value) {
    data = data.filter(item => String(item.period).includes(searchPeriod.value))
  }
  const start = (currentPage.value - 1) * pageSize
  return data.slice(start, start + pageSize)
})

const totalPages = computed(() => {
  const data = searchPeriod.value 
    ? history.value.filter(item => String(item.period).includes(searchPeriod.value))
    : history.value
  return Math.ceil(data.length / pageSize) || 1
})

// 方法
const showMessage = (message, type = 'info') => {
  toastMessage.value = message
  toastType.value = type
  showToast.value = true
}

const formatTime = (isoString) => {
  if (!isoString) return '-'
  const date = new Date(isoString)
  return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const filterHistory = () => {
  currentPage.value = 1
}

const prevPage = () => {
  if (currentPage.value > 1) currentPage.value--
}

const nextPage = () => {
  if (currentPage.value < totalPages.value) currentPage.value++
}

const switchTab = (tabId) => {
  activeTab.value = tabId
}

// API调用
const loadStats = async () => {
  try {
    const { data } = await api.get('/statistics')
    stats.value = data
  } catch (e) { 
    console.error(e) 
  }
}

const loadHistory = async () => {
  try {
    const { data } = await api.get('/history?limit=200')
    history.value = data
  } catch (e) { 
    console.error(e) 
  }
}

const loadPredictions = async () => {
  try {
    const { data } = await api.get('/predictions?limit=10')
    predictions.value = data
  } catch (e) { 
    console.error(e) 
  }
}

const loadAnalysis = async () => {
  loadingAnalysis.value = true
  try {
    const { data } = await api.get('/analysis')
    if (data.status === 'success') {
      analysis.value = data.analysis
    }
  } catch (e) { 
    console.error(e) 
  } finally {
    loadingAnalysis.value = false
  }
}

const initSystem = async () => {
  initializing.value = true
  try {
    if (!stats.value.total_records || stats.value.total_records < 50) {
      await api.post('/init-700')
      showMessage('已初始化700组数据', 'success')
    } else if (!stats.value.is_trained) {
      await api.post('/train')
      showMessage('模型训练完成', 'success')
    }
    await loadStats()
    await loadHistory()
    await loadAnalysis()
    await loadPredictions()
  } catch (e) {
    showMessage('初始化失败: ' + (e.response?.data?.detail || e.message), 'error')
  } finally {
    initializing.value = false
  }
}

const getPrediction = async () => {
  loading.value = true
  try {
    const { data } = await api.get('/predict')
    prediction.value = data.prediction
    await loadPredictions()
    showMessage('预测成功', 'success')
  } catch (e) {
    showMessage(e.response?.data?.detail || '获取预测失败', 'error')
  } finally {
    loading.value = false
  }
}

// 监听标签切换
watch(activeTab, async (newTab) => {
  if (newTab === 'history' && !history.value.length) {
    await loadHistory()
  }
  if (newTab === 'analysis' && !analysis.value) {
    await loadAnalysis()
  }
  if (newTab === 'stats') {
    await loadStats()
  }
})

// 初始化
onMounted(async () => {
  await loadStats()
  await loadPredictions()
  if (stats.value.total_records > 0) {
    await loadHistory()
    await loadAnalysis()
  }
  if (!systemReady.value && stats.value.total_records === 0) {
    // 自动初始化
    await initSystem()
  }
})
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }

:root {
  --primary: #238636;
  --primary-light: #2ea043;
  --danger: #da3633;
  --blue: #1f6feb;
  --text: #e6edf3;
  --text-muted: #8b949e;
  --bg: #0d1117;
  --bg-card: #161b22;
  --border: #30363d;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  min-height: 100vh;
  -webkit-font-smoothing: antialiased;
}

.app {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  padding: 16px;
}

.container {
  width: 100%;
  max-width: 600px;
}

/* Header */
header {
  text-align: center;
  padding: 20px 0 16px;
}

header h1 { 
  font-size: 22px; 
  font-weight: 700; 
  margin-bottom: 4px;
  background: linear-gradient(135deg, #fff 0%, rgba(255,255,255,0.8) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

header p { font-size: 12px; color: var(--text-muted); }

/* Tabs */
.tabs {
  display: flex;
  gap: 6px;
  margin-bottom: 16px;
  padding: 4px;
  background: var(--bg-card);
  border-radius: 12px;
  border: 1px solid var(--border);
}

.tab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 10px 8px;
  border: none;
  background: transparent;
  color: var(--text-muted);
  font-size: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.tab:hover { color: var(--text); background: rgba(255,255,255,0.05); }
.tab.active { 
  background: var(--primary); 
  color: #fff;
  box-shadow: 0 4px 12px rgba(35, 134, 54, 0.3);
}
.tab-icon { font-size: 14px; }
.tab-label { display: none; }

@media (min-width: 400px) {
  .tab-label { display: inline; }
}

/* Status Card */
.status-card {
  background: rgba(245, 158, 11, 0.1);
  border: 1px solid rgba(245, 158, 11, 0.3);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
  text-align: center;
}

.status-card p { font-size: 13px; color: #f59e0b; margin-bottom: 12px; }

.btn-init {
  background: linear-gradient(135deg, #f59e0b, #d97706);
  color: #000;
  border: none;
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
}

.btn-init:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(245, 158, 11, 0.4);
}

/* Cards */
.main-card, .section-card, .stats-cards, .metrics-section, .chart-section, .analysis-section, .missing-section {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  overflow: hidden;
  margin-bottom: 16px;
}

.card-header, .section-header {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  font-weight: 600;
}

.period-tag {
  background: var(--primary);
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 500;
}

.card-body { padding: 24px 16px; }

/* Result */
.result {
  text-align: center;
}

.meta {
  display: flex;
  justify-content: center;
  gap: 20px;
  margin-top: 16px;
  font-size: 13px;
  color: var(--text-muted);
}

.confidence-bar {
  max-width: 200px;
  height: 6px;
  background: rgba(255,255,255,0.1);
  border-radius: 3px;
  margin: 12px auto 0;
  overflow: hidden;
}

.confidence-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--primary-light));
  border-radius: 3px;
  transition: width 0.5s ease;
}

.empty, .empty-state { 
  text-align: center; 
  padding: 32px 16px; 
  color: var(--text-muted); 
}

.empty-icon {
  font-size: 40px;
  margin-bottom: 12px;
  opacity: 0.5;
}

.empty p, .empty-state p { font-size: 13px; }

/* Predict Button */
.btn-predict {
  width: 100%;
  background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%);
  border: none;
  color: #fff;
  padding: 14px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.btn-predict:hover:not(:disabled) { 
  box-shadow: 0 8px 24px rgba(35, 134, 54, 0.4);
}

.btn-predict:disabled { opacity: 0.5; cursor: not-allowed; }

/* Stats Cards */
.stats-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  padding: 16px;
  background: transparent;
  border: none;
}

/* Metrics */
.metrics-section, .chart-section, .analysis-section, .missing-section { 
  padding: 16px; 
}

.metrics-section h3, .chart-section h3, .analysis-section h3, .missing-section h3, .section-card h3 {
  font-size: 14px;
  margin-bottom: 16px;
  color: var(--text);
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

/* Chart */
.chart-section {
  padding: 16px;
}

/* Analysis */
.analysis-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.analysis-item {
  padding: 14px;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 10px;
  border: 1px solid var(--border);
}

.analysis-item.full-width {
  grid-column: span 2;
}

.analysis-label { 
  display: block; 
  font-size: 11px; 
  color: var(--text-muted); 
  margin-bottom: 4px; 
}

.analysis-value { 
  display: block; 
  font-size: 20px; 
  font-weight: 700; 
  color: #58a6ff; 
}

.analysis-bar {
  height: 4px;
  background: rgba(255,255,255,0.1);
  border-radius: 2px;
  margin: 8px 0;
  overflow: hidden;
}

.analysis-fill {
  height: 100%;
  background: linear-gradient(90deg, #58a6ff, #1f6feb);
  border-radius: 2px;
  transition: width 0.5s ease;
}

.analysis-hint { 
  display: block; 
  font-size: 10px; 
  color: #6e7681; 
}

/* Missing */
.missing-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.missing-group h4 { 
  font-size: 12px; 
  color: var(--text-muted); 
  margin-bottom: 12px; 
}

.missing-list { 
  display: flex; 
  flex-direction: column; 
  gap: 10px; 
}

.missing-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.missing-bar {
  flex: 1;
  height: 6px;
  background: rgba(255,255,255,0.1);
  border-radius: 3px;
  overflow: hidden;
}

.missing-fill {
  height: 100%;
  background: linear-gradient(90deg, #f59e0b, #d97706);
  border-radius: 3px;
  transition: width 0.5s ease;
}

.missing-fill.blue {
  background: linear-gradient(90deg, #3b82f6, #1d4ed8);
}

.missing-count { 
  font-size: 11px; 
  color: #f59e0b; 
  min-width: 36px;
  text-align: right;
}

/* Pairs */
.pairs-section, .trend-section, .strategy-section { 
  margin-top: 20px; 
  padding-top: 20px;
  border-top: 1px solid var(--border);
}

.pairs-section h4, .trend-section h4, .strategy-section h4 { 
  font-size: 13px; 
  color: var(--text-muted); 
  margin-bottom: 12px; 
}

.pairs-list { 
  display: flex; 
  flex-direction: column; 
  gap: 10px; 
}

.pair-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 10px;
  transition: all 0.2s ease;
}

.pair-item:hover {
  background: rgba(255, 255, 255, 0.04);
}

.pair-rank { 
  font-size: 12px; 
  color: #f59e0b; 
  font-weight: 700; 
  min-width: 24px; 
}

.pair-balls { 
  display: flex; 
  align-items: center; 
  gap: 4px; 
}

.pair-plus { 
  color: var(--text-muted); 
  font-size: 12px; 
}

.pair-bar {
  flex: 1;
  height: 6px;
  background: rgba(255,255,255,0.1);
  border-radius: 3px;
  overflow: hidden;
}

.pair-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--danger), #b91c1c);
  border-radius: 3px;
  transition: width 0.5s ease;
}

.pair-count { 
  font-size: 11px; 
  color: var(--text-muted); 
  min-width: 40px;
  text-align: right;
}

/* Trend */
.trend-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}

.trend-label { 
  font-size: 12px; 
  color: var(--text-muted); 
  min-width: 70px; 
}

.trend-balls { 
  display: flex; 
  gap: 6px;
  flex-wrap: wrap;
}

/* Strategy */
.strategy-list { 
  display: flex; 
  flex-direction: column; 
  gap: 12px; 
}

.strategy-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.strategy-name { 
  font-size: 12px; 
  color: var(--text-muted); 
  min-width: 70px; 
}

.strategy-bar {
  flex: 1;
  height: 8px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 4px;
  overflow: hidden;
}

.strategy-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--primary-light));
  border-radius: 4px;
  transition: width 0.5s ease;
}

.strategy-value { 
  font-size: 12px; 
  color: #58a6ff; 
  min-width: 36px; 
  text-align: right;
  font-weight: 600;
}

/* Mini Ball */
.mini-ball {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-weight: 600;
  color: #fff;
  flex-shrink: 0;
}

.mini-ball.red { background: var(--danger); }
.mini-ball.blue { background: var(--blue); }

/* History */
.section-card { padding: 16px; }
.section-card h3 { padding: 0; margin-bottom: 16px; }

.search-box input {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 8px 12px;
  color: var(--text);
  font-size: 12px;
  width: 120px;
  transition: all 0.2s ease;
}

.search-box input:focus { 
  outline: none; 
  border-color: #58a6ff;
  box-shadow: 0 0 0 3px rgba(88, 166, 255, 0.1);
}

.history-list { 
  display: flex; 
  flex-direction: column; 
  gap: 10px; 
}

.history-item {
  padding: 12px;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 10px;
  border: 1px solid transparent;
  transition: all 0.2s ease;
}

.history-item:hover {
  border-color: var(--border);
  background: rgba(255, 255, 255, 0.04);
}

.history-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
}

.history-item .period { 
  font-size: 13px; 
  font-weight: 600; 
  color: #58a6ff; 
}

.history-item .date { 
  font-size: 11px; 
  color: #6e7681; 
}

/* Predictions */
.prediction-list { 
  padding: 0 16px 16px; 
  display: flex; 
  flex-direction: column; 
  gap: 10px; 
}

.prediction-item {
  padding: 12px;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 10px;
  transition: all 0.2s ease;
}

.prediction-item:hover {
  background: rgba(255, 255, 255, 0.04);
}

.pred-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.pred-period { 
  font-size: 12px; 
  font-weight: 600; 
  color: #58a6ff; 
}

.pred-confidence { 
  font-size: 11px; 
  color: var(--primary); 
  font-weight: 600;
}

.pred-time { 
  font-size: 10px; 
  color: #6e7681; 
  margin-top: 8px;
}

/* Pagination */
.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.pagination button {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid var(--border);
  color: var(--text-muted);
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  transition: all 0.2s ease;
}

.pagination button:hover:not(:disabled) { 
  background: rgba(255, 255, 255, 0.1); 
  color: var(--text);
  border-color: #58a6ff;
}

.pagination button:disabled { 
  opacity: 0.4; 
  cursor: not-allowed; 
}

.page-info { 
  font-size: 12px; 
  color: var(--text-muted);
  min-width: 60px;
  text-align: center;
}

/* Footer */
footer { 
  text-align: center; 
  padding: 24px 0; 
}

footer p { 
  font-size: 11px; 
  color: #6e7681; 
}

footer .version { 
  margin-top: 4px; 
  font-size: 10px; 
}

/* Animations */
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}

.slide-fade-enter-active {
  transition: all 0.3s ease;
}
.slide-fade-leave-active {
  transition: all 0.2s ease;
}
.slide-fade-enter-from {
  opacity: 0;
  transform: translateX(20px);
}
.slide-fade-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}

.slide-up-enter-active, .slide-up-leave-active {
  transition: all 0.4s ease;
}
.slide-up-enter-from {
  opacity: 0;
  transform: translateY(20px);
}
.slide-up-leave-to {
  opacity: 0;
  transform: translateY(-20px);
}

.scale-enter-active, .scale-leave-active {
  transition: all 0.3s ease;
}
.scale-enter-from, .scale-leave-to {
  opacity: 0;
  transform: scale(0.9);
}

.pop-enter-active {
  animation: popIn 0.4s ease;
}
@keyframes popIn {
  0% { transform: scale(0); opacity: 0; }
  60% { transform: scale(1.1); }
  100% { transform: scale(1); opacity: 1; }
}

.list-enter-active, .list-leave-active {
  transition: all 0.3s ease;
}
.list-enter-from {
  opacity: 0;
  transform: translateX(-20px);
}
.list-leave-to {
  opacity: 0;
  transform: translateX(20px);
}
.list-move {
  transition: transform 0.3s ease;
}

/* Responsive */
@media (max-width: 480px) {
  .container { padding: 0 8px; }
  
  .stats-cards {
    grid-template-columns: 1fr;
    gap: 8px;
  }
  
  .metrics-grid {
    grid-template-columns: 1fr;
  }
  
  .analysis-grid {
    grid-template-columns: 1fr;
  }
  
  .analysis-item.full-width {
    grid-column: span 1;
  }
  
  .missing-grid {
    grid-template-columns: 1fr;
  }
  
  .search-box input {
    width: 100px;
  }
}

@media (min-width: 600px) {
  .container {
    max-width: 640px;
  }
  
  header h1 {
    font-size: 26px;
  }
  
  .tab {
    padding: 12px;
    font-size: 13px;
  }
}
</style>
