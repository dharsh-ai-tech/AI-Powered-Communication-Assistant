import axios from 'axios';
import { Email, DashboardStats } from './types';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    throw error;
  }
);

export const api = {
  // Email endpoints
  getEmails: async (): Promise<Email[]> => {
    const response = await apiClient.get('/api/emails');
    return response.data;
  },

  getDashboardStats: async (): Promise<DashboardStats> => {
    const response = await apiClient.get('/api/dashboard/stats');
    return response.data;
  },

  sendResponse: async (emailId: string, responseText: string, recipient: string) => {
    const response = await apiClient.post(`/api/emails/${emailId}/respond`, {
      response_text: responseText,
      recipient: recipient
    });
    return response.data;
  },

  processEmails: async () => {
    const response = await apiClient.post('/api/emails/process');
    return response.data;
  },

  getProcessingStatus: async () => {
    const response = await apiClient.get('/api/processing-status');
    return response.data;
  },

  // Knowledge base endpoints
  addKnowledgeBaseContent: async (content: string, metadata?: any) => {
    const response = await apiClient.post('/api/knowledge-base/add', {
      content,
      metadata
    });
    return response.data;
  },

  searchKnowledgeBase: async (query: string, k: number = 5) => {
    const response = await apiClient.get('/api/knowledge-base/search', {
      params: { query, k }
    });
    return response.data;
  },

  // Health check
  healthCheck: async () => {
    const response = await apiClient.get('/health');
    return response.data;
  }
};

export default apiClient;