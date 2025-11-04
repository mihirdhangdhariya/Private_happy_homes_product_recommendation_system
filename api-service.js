// API Service for Happy Homes Frontend
import axios from 'axios';
import toast from 'react-hot-toast';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:5000/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    const { response } = error;
    
    if (response?.status === 401) {
      // Unauthorized - redirect to login
      localStorage.removeItem('authToken');
      localStorage.removeItem('user');
      window.location.href = '/login';
      toast.error('Session expired. Please login again.');
    } else if (response?.status === 403) {
      toast.error('Access denied');
    } else if (response?.status === 404) {
      toast.error('Resource not found');
    } else if (response?.status === 500) {
      toast.error('Server error. Please try again later.');
    } else if (error.code === 'ECONNABORTED') {
      toast.error('Request timeout. Please check your connection.');
    } else if (!response) {
      toast.error('Network error. Please check your connection.');
    }
    
    return Promise.reject(error);
  }
);

// API endpoints
export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  logout: () => api.post('/auth/logout'),
  refreshToken: () => api.post('/auth/refresh'),
  getProfile: () => api.get('/auth/profile'),
};

export const productsAPI = {
  getProducts: (params = {}) => api.get('/products', { params }),
  getProduct: (id) => api.get(`/products/${id}`),
  createProduct: (data) => api.post('/products', data),
  updateProduct: (id, data) => api.put(`/products/${id}`, data),
  deleteProduct: (id) => api.delete(`/products/${id}`),
  updateStock: (id, data) => api.post(`/products/${id}/update-stock`, data),
  updateSocialMetrics: (id, data) => api.post(`/products/${id}/social-metrics`, data),
  getRecommendations: (params = {}) => api.get('/products/recommendations', { params }),
  getUnderperformers: (params = {}) => api.get('/products/underperformers', { params }),
  getCategories: () => api.get('/products/categories'),
};

export const inventoryAPI = {
  getInventory: (params = {}) => api.get('/inventory', { params }),
  getStockAlerts: () => api.get('/inventory/alerts'),
  updateStock: (productId, data) => api.post(`/inventory/${productId}/update`, data),
  getReorderSuggestions: () => api.get('/inventory/reorder-suggestions'),
  bulkUpdateStock: (data) => api.post('/inventory/bulk-update', data),
};

export const analyticsAPI = {
  getDashboard: (params = {}) => api.get('/analytics/dashboard', { params }),
  getDailyInsights: () => api.get('/analytics/daily-insights'),
  getSalesData: (params = {}) => api.get('/analytics/sales', { params }),
  getTrendData: (params = {}) => api.get('/analytics/trends', { params }),
  getPerformanceMetrics: (params = {}) => api.get('/analytics/performance', { params }),
  getCategoryPerformance: () => api.get('/analytics/categories'),
  getStoreComparison: () => api.get('/analytics/stores'),
};

// Utility functions
export const uploadFile = async (file, type = 'product') => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('type', type);
  
  return api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
};

export const downloadReport = async (reportType, params = {}) => {
  return api.get(`/analytics/reports/${reportType}`, {
    params,
    responseType: 'blob',
  });
};

// Export the main api instance
export { api };

// Helper function to handle API errors consistently
export const handleAPIError = (error, defaultMessage = 'An error occurred') => {
  const message = error.response?.data?.message || error.message || defaultMessage;
  toast.error(message);
  return message;
};

// Helper function for optimistic updates
export const optimisticUpdate = (queryClient, queryKey, updateFn) => {
  return {
    onMutate: async (newData) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries(queryKey);
      
      // Snapshot the previous value
      const previousData = queryClient.getQueryData(queryKey);
      
      // Optimistically update to the new value
      queryClient.setQueryData(queryKey, (old) => updateFn(old, newData));
      
      // Return a context object with the snapshotted value
      return { previousData };
    },
    onError: (err, newData, context) => {
      // If the mutation fails, use the context returned from onMutate to roll back
      queryClient.setQueryData(queryKey, context.previousData);
      handleAPIError(err);
    },
    onSettled: () => {
      // Always refetch after error or success
      queryClient.invalidateQueries(queryKey);
    },
  };
};

// Custom hooks for common API patterns
export const useAPIQuery = (queryKey, queryFn, options = {}) => {
  return useQuery(queryKey, queryFn, {
    retry: 2,
    staleTime: 5 * 60 * 1000, // 5 minutes
    cacheTime: 10 * 60 * 1000, // 10 minutes
    onError: (error) => handleAPIError(error),
    ...options,
  });
};

export const useAPIMutation = (mutationFn, options = {}) => {
  return useMutation(mutationFn, {
    onError: (error) => handleAPIError(error),
    ...options,
  });
};

export default api;