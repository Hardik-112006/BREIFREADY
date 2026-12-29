import apiClient from './apiClient';

export const requirementService = {
  list: (projectId, category) =>
    apiClient.get(`/projects/${projectId}/requirements`, {
      params: category ? { category } : {},
    }),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/requirements`, data),
  update: (projectId, reqId, data) =>
    apiClient.patch(`/projects/${projectId}/requirements/${reqId}`, data),
  remove: (projectId, reqId) =>
    apiClient.delete(`/projects/${projectId}/requirements/${reqId}`),
};

export const evidenceService = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/evidence`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/evidence`, data),
  update: (projectId, evId, data) =>
    apiClient.patch(`/projects/${projectId}/evidence/${evId}`, data),
};

export const questionService = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/questions`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/questions`, data),
  update: (projectId, qId, data) =>
    apiClient.patch(`/projects/${projectId}/questions/${qId}`, data),
};

export const scenarioService = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/scenarios`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/scenarios`, data),
  update: (projectId, sId, data) =>
    apiClient.patch(`/projects/${projectId}/scenarios/${sId}`, data),
};
