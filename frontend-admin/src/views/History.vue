<template>
  <div class="history-page">
    <div class="page-header">
      <div>
        <h1>历史数据</h1>
        <p class="subtitle">查看所有开奖记录</p>
      </div>
      <button class="btn btn-ghost" @click="loadHistory">
        <span>🔄</span> 刷新
      </button>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="header-left">
          <h3>📜 开奖记录</h3>
          <span class="badge">共 {{ historyData.length }} 期</span>
        </div>
      </div>
      
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>期号</th>
              <th>红球号码</th>
              <th>蓝球</th>
              <th>开奖日期</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in historyData" :key="item.period">
              <td>
                <span class="period-badge">{{ item.period }}</span>
              </td>
              <td>
                <div class="balls-row">
                  <span v-for="ball in item.red_balls" :key="ball" class="ball red">
                    {{ String(ball).padStart(2, '0') }}
                  </span>
                </div>
              </td>
              <td>
                <span class="ball blue">{{ String(item.blue_ball).padStart(2, '0') }}</span>
              </td>
              <td>
                <span class="date-text">{{ item.draw_date || '-' }}</span>
              </td>
            </tr>
          </tbody>
        </table>
        
        <div v-if="!historyData.length" class="empty-state">
          <div class="empty-icon">📭</div>
          <p>暂无历史数据</p>
          <p class="empty-hint">请先在数据概览页面生成或爬取数据</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getHistory } from '../api'

const historyData = ref([])

const loadHistory = async () => {
  try {
    const { data } = await getHistory(100)
    historyData.value = data
  } catch (e) {
    console.error(e)
  }
}

onMounted(loadHistory)
</script>

<style scoped>
.history-page {
  max-width: 1200px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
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

.card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  overflow: hidden;
}

.card-header {
  padding: 20px 24px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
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
  font-weight: 500;
}

.table-container {
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table th,
.data-table td {
  padding: 16px 24px;
  text-align: left;
}

.data-table th {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  background: rgba(255, 255, 255, 0.02);
}

.data-table tr {
  border-bottom: 1px solid var(--border);
  transition: background 0.2s;
}

.data-table tbody tr:hover {
  background: rgba(255, 255, 255, 0.02);
}

.period-badge {
  background: rgba(139, 92, 246, 0.15);
  color: #a78bfa;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
}

.balls-row {
  display: flex;
  gap: 8px;
}

.ball {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 700;
  color: white;
}

.ball.red {
  background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
}

.ball.blue {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
}

.date-text {
  color: var(--text-muted);
  font-size: 13px;
}

.empty-state {
  padding: 60px 20px;
  text-align: center;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-state p {
  color: var(--text-muted);
  font-size: 14px;
}

.empty-hint {
  margin-top: 8px;
  font-size: 13px !important;
}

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

.btn-ghost {
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-muted);
  border: 1px solid var(--border);
}

.btn-ghost:hover {
  background: rgba(255, 255, 255, 0.1);
  color: var(--text);
}
</style>
