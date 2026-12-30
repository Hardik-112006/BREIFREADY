import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('briefready_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => {
    if (response.config?.method !== 'get') window.dispatchEvent(new Event('briefready:changed'));
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('briefready_token');
    }
    return Promise.reject(error);
  }
);

export default apiClient;
