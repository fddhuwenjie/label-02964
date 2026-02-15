import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000
})

export const scrapeData = (startPeriod, endPeriod) => 
  api.post(`/scrape?start_period=${startPeriod}&end_period=${endPeriod}`)

export const trainModel = () => api.post('/train')

export const getPrediction = () => api.get('/predict')

export const getStatistics = () => api.get('/statistics')

export const getHistory = (limit = 50) => api.get(`/history?limit=${limit}`)

export const getPredictions = (limit = 20) => api.get(`/predictions?limit=${limit}`)

export const importData = (records) => api.post('/import', records)

export const clearData = () => api.delete('/data')

export const generateSample = (startPeriod = 2024001, count = 100) => 
  api.post(`/generate-sample?start_period=${startPeriod}&count=${count}`)

export const init700Data = () => api.post('/init-700')

export const scrape730Data = (startPeriod = 2024001) => 
  api.post(`/scrape-730?start_period=${startPeriod}`)

export const getMetrics = () => api.get('/metrics')

export const getAnalysis = () => api.get('/analysis')

export default api
