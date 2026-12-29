import apiClient from './client';

export const authApi = {
  register: (data) => apiClient.post('/auth/register', data),
  login: (data) => apiClient.post('/auth/login', data),
  me: () => apiClient.get('/auth/me'),
  updateMe: (data) => apiClient.patch('/auth/me', data),
};

export const projectsApi = {
  list: () => apiClient.get('/projects'),
  get: (id) => apiClient.get(`/projects/${id}`),
  create: (data) => apiClient.post('/projects', data),
  update: (id, data) => apiClient.patch(`/projects/${id}`, data),
  remove: (id) => apiClient.delete(`/projects/${id}`),
  listRequests: (id) => apiClient.get(`/projects/${id}/requests`),
  createRequest: (id, data) => apiClient.post(`/projects/${id}/requests`, data),
  runWorkflow: (id) => apiClient.post(`/projects/${id}/workflow/run`),
};

export const requirementsApi = {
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

export const evidenceApi = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/evidence`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/evidence`, data),
};

export const questionsApi = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/questions`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/questions`, data),
  update: (projectId, qId, data) =>
    apiClient.patch(`/projects/${projectId}/questions/${qId}`, data),
};

export const scenariosApi = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/scenarios`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/scenarios`, data),
  update: (projectId, sId, data) =>
    apiClient.patch(`/projects/${projectId}/scenarios/${sId}`, data),
};

export const feasibilityApi = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/feasibility`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/feasibility`, data),
};

export const scopeApi = {
  listApproved: (projectId) => apiClient.get(`/projects/${projectId}/scope/approved`),
  createApproved: (projectId, data) =>
    apiClient.post(`/projects/${projectId}/scope/approved`, data),
  listChanges: (projectId) => apiClient.get(`/projects/${projectId}/scope/changes`),
  createChange: (projectId, data) => apiClient.post(`/projects/${projectId}/scope/changes`, data),
  updateChange: (projectId, changeId, data) =>
    apiClient.patch(`/projects/${projectId}/scope/changes/${changeId}`, data),
};

export const briefsApi = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/briefs`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/briefs`, data),
  update: (projectId, briefId, data) =>
    apiClient.patch(`/projects/${projectId}/briefs/${briefId}`, data),
};

export const approvalsApi = {
  listResponses: (projectId) => apiClient.get(`/projects/${projectId}/client-responses`),
  createResponse: (projectId, data) =>
    apiClient.post(`/projects/${projectId}/client-responses`, data),
  listApprovals: (projectId) => apiClient.get(`/projects/${projectId}/approvals`),
  createApproval: (projectId, data) => apiClient.post(`/projects/${projectId}/approvals`, data),
};
