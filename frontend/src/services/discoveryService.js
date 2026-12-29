import apiClient from './apiClient';

const owner = (projectId) => `/projects/${projectId}/discovery`;
const client = (token) => `/public/discovery/${encodeURIComponent(token)}`;

const questionnaire = (base) => ({
  get: () => apiClient.get(base),
  answer: (questionId, data) => apiClient.put(`${base}/answers/${questionId}`, data),
  complete: () => apiClient.post(`${base}/complete`),
});

export const discoveryService = {
  forProject: (projectId) => questionnaire(owner(projectId)),
  forToken: (token) => questionnaire(client(token)),
  technicalNotes: (projectId) => apiClient.get(`${owner(projectId)}/technical-notes`),
  share: (projectId) => apiClient.post(`${owner(projectId)}/share`),
  unshare: (projectId) => apiClient.delete(`${owner(projectId)}/share`),
};
