import apiClient from './apiClient';

const post = (path, projectId, data = {}) =>
  apiClient.post(path, { project_id: Number(projectId), ...data });

export const analysisService = {
  analyze: (projectId) => post('/requirements/analyze', projectId),
  generateQuestions: (projectId) => post('/questions/generate', projectId),
  generateScenarios: (projectId) => post('/scenarios/analyze', projectId),
  realityCheck: (projectId, data) => post('/reality-check', projectId, data),
  analyzeScope: (projectId, data) => post('/scope/analyze', projectId, data),
  understanding: (projectId) => post('/understanding-score', projectId),
  generateBrief: (projectId) => post('/brief/generate', projectId),
};

export function errorMessage(err, fallback) {
  if (!err?.response) {
    return 'Cannot reach the BriefReady server. Please verify the backend is running.';
  }
  const detail = err.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) return detail;
  const firstErr = err.response?.data?.errors?.[0]?.msg;
  if (typeof firstErr === 'string' && firstErr.trim()) return firstErr;
  return fallback;
}

export function sourceMessage(result) {
  if (result.source === 'gemini') return 'Written by Gemini and checked against the client\'s words.';
  const failed = result.ai_error || Object.values(result.ai_errors || {})[0];
  if (failed) return `${failed} Built-in rules were used for the parts Gemini could not do.`;
  if (result.source === 'mixed') return 'Partly written by Gemini, partly by built-in rules.';
  return 'Created with built-in rules. Add a Gemini API key for AI analysis.';
}
