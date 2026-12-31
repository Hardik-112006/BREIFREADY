import apiClient from './apiClient';

export const matchService = {
  skills: () => apiClient.get('/match/skills'),
  forProject: (projectId) => apiClient.get(`/projects/${projectId}/matches`),
  send: (projectId, freelancerId, message) =>
    apiClient.post(`/projects/${projectId}/match-requests`, { freelancer_id: freelancerId, message: message || null }),
  cancel: (projectId, requestId) => apiClient.delete(`/projects/${projectId}/match-requests/${requestId}`),
  inbox: () => apiClient.get('/match-requests'),
  accept: (requestId) => apiClient.post(`/match-requests/${requestId}/accept`),
  decline: (requestId, reason) => apiClient.post(`/match-requests/${requestId}/decline`, { reason: reason || null }),
};
