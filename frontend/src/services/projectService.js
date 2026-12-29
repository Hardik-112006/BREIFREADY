import apiClient from './apiClient';

export const projectService = {
  list: () => apiClient.get('/projects'),
  get: (id) => apiClient.get(`/projects/${id}`),
  create: (data) => apiClient.post('/projects', data),
  update: (id, data) => apiClient.patch(`/projects/${id}`, data),
  remove: (id) => apiClient.delete(`/projects/${id}`),
  listRequests: (id) => apiClient.get(`/projects/${id}/requests`),
  createRequest: (id, data) => apiClient.post(`/projects/${id}/requests`, data),
  runWorkflow: (id) => apiClient.post(`/projects/${id}/workflow/run`),
};
