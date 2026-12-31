import apiClient from './apiClient';

const base = (token) => `/public/portal/${encodeURIComponent(token)}`;

export const portalService = {
  get: (token) => apiClient.get(base(token)),
  answer: (token, kind, id, answer, extra = {}) => {
    const body = { answer };
    if (Array.isArray(extra?.selected_options) && extra.selected_options.length > 0) {
      body.selected_options = extra.selected_options;
    }
    if (extra?.comment) {
      body.comment = extra.comment;
    }
    return apiClient.put(`${base(token)}/followups/${kind}/${id}`, body);
  },
  submitFollowups: (token, comments) => apiClient.post(`${base(token)}/followups/submit`, { comments }),
  decide: (token, briefId, data) => apiClient.post(`${base(token)}/brief/${briefId}/decision`, data),
  requestChange: (token, description) => apiClient.post(`${base(token)}/changes`, { description }),
  decideChange: (token, change, decision) =>
    apiClient.post(`${base(token)}/changes/${change.id}/decision`, {
      decision,
      impact_hours: change.impact_hours,
      impact_cost: change.impact_cost,
      impact_timeline_days: change.impact_timeline_days,
    }),
  claim: (token) => apiClient.post(`${base(token)}/claim`),
  downloadBrief: (token, name) => download(`${base(token)}/brief/pdf`, name),
};

export const collaborationService = {
  sendFollowups: (projectId) => apiClient.post(`/projects/${projectId}/followups/send`),
  sendBrief: (briefId) => apiClient.post(`/brief/${briefId}/send`),
  lockBrief: (briefId) => apiClient.post(`/brief/${briefId}/lock`),
  unlockBrief: (briefId) => apiClient.post(`/brief/${briefId}/unlock`),
  downloadBrief: (briefId, name) => download(`/brief/${briefId}/pdf`, name),
  createInvite: (projectId) => apiClient.post(`/projects/${projectId}/freelancer-invite`),
  cancelInvite: (projectId) => apiClient.delete(`/projects/${projectId}/freelancer-invite`),
  getInvite: (token) => apiClient.get(`/invites/${encodeURIComponent(token)}`),
  acceptInvite: (token) => apiClient.post(`/invites/${encodeURIComponent(token)}/accept`),
  getPlan: (projectId) => apiClient.get(`/projects/${projectId}/plan`),
  setPhaseStatus: (projectId, key, status) => apiClient.patch(`/projects/${projectId}/plan/phases/${key}`, { status }),
  setTaskDone: (projectId, key, taskIndex, done) =>
    apiClient.patch(`/projects/${projectId}/plan/phases/${key}/tasks/${taskIndex}`, { done }),
  buildPlan: (projectId) => apiClient.post(`/projects/${projectId}/plan`),
  submitProject: (projectId, freelancerId = null) =>
    apiClient.post(`/projects/${projectId}/submit`, { freelancer_id: freelancerId }),
  markScenarioTested: (projectId) => apiClient.post(`/projects/${projectId}/scenarios/mark-tested`),
  verifyStep1: (projectId) => apiClient.post(`/projects/${projectId}/step1/verify`),
  completeBuild: (projectId) => apiClient.post(`/projects/${projectId}/build/complete`),
  deliverProject: (projectId, websiteUrl) =>
    apiClient.post(`/projects/${projectId}/delivery`, { website_url: websiteUrl }),
};

async function download(path, name) {
  const res = await apiClient.get(path, { responseType: 'blob' });
  const url = URL.createObjectURL(res.data);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${name.replace(/[\\/:*?"<>|]+/g, ' ').trim() || 'brief'}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
