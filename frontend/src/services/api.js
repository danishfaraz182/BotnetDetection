import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

export const getHealth = () => api.get('/health');
export const getDashboardSummary = () => api.get('/dashboard/summary');
export const getDatasetStats = () => api.get('/dataset/statistics');
export const uploadDataset = (formData) => api.post('/dataset/upload', formData, {
  headers: { 'Content-Type': 'multipart/form-data' }
});
export const startTraining = (params) => api.post('/training/start', params);
export const getModels = () => api.get('/models');
export const predictFlow = (flowData) => api.post('/predict', flowData);
export const predictBatch = (formData) => api.post('/predict/batch', formData, {
  headers: { 'Content-Type': 'multipart/form-data' }
});
export const getEvaluation = () => api.get('/evaluation');
export const getAlerts = (limit = 50) => api.get(`/alerts?limit=${limit}`);
export const getHistory = (limit = 50) => api.get(`/history?limit=${limit}`);

export default api;
