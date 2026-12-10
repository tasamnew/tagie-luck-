import axios from 'axios';

export const API_BASE_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

const api = axios.create({
  baseURL: `${API_BASE_URL}/api`,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Basic refresh-on-401 (simple)
let refreshing = null;
api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry && localStorage.getItem('refresh')) {
      original._retry = true;
      refreshing = refreshing || axios.post(`${API_BASE_URL}/api/auth/token/refresh/`, { refresh: localStorage.getItem('refresh') })
        .then((res) => {
          localStorage.setItem('access', res.data.access);
          if (res.data.refresh) localStorage.setItem('refresh', res.data.refresh);
          return res.data.access;
        })
        .catch(() => {
          localStorage.removeItem('access');
          localStorage.removeItem('refresh');
          return null;
        })
        .finally(() => { refreshing = null; });
      const newToken = await refreshing;
      if (newToken) {
        original.headers.Authorization = `Bearer ${newToken}`;
        return api(original);
      }
    }
    return Promise.reject(error);
  }
);

export default api;
