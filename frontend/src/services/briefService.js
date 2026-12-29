import apiClient from './apiClient';

export const feasibilityService = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/feasibility`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/feasibility`, data),
};

export const scopeService = {
  listApproved: (projectId) => apiClient.get(`/projects/${projectId}/scope/approved`),
  createApproved: (projectId, data) =>
    apiClient.post(`/projects/${projectId}/scope/approved`, data),
  listChanges: (projectId) => apiClient.get(`/projects/${projectId}/scope/changes`),
  createChange: (projectId, data) => apiClient.post(`/projects/${projectId}/scope/changes`, data),
  updateChange: (projectId, changeId, data) =>
    apiClient.patch(`/projects/${projectId}/scope/changes/${changeId}`, data),
};

export const briefService = {
  list: (projectId) => apiClient.get(`/projects/${projectId}/briefs`),
  create: (projectId, data) => apiClient.post(`/projects/${projectId}/briefs`, data),
  update: (projectId, briefId, data) =>
    apiClient.patch(`/projects/${projectId}/briefs/${briefId}`, data),
};

export const approvalService = {
  listResponses: (projectId) => apiClient.get(`/projects/${projectId}/client-responses`),
  createResponse: (projectId, data) =>
    apiClient.post(`/projects/${projectId}/client-responses`, data),
  listApprovals: (projectId) => apiClient.get(`/projects/${projectId}/approvals`),
  createApproval: (projectId, data) => apiClient.post(`/projects/${projectId}/approvals`, data),
};
