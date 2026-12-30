/** The one path a project follows. Client and freelancer see the same five steps. */
export const STEPS = [
  { key: 'questions', label: 'Questions', page: 'discovery' },
  { key: 'analysis', label: 'AI check', page: 'requirements' },
  { key: 'followups', label: 'Follow-ups', page: 'questions' },
  { key: 'brief', label: 'Brief and approval', page: 'brief' },
  { key: 'build', label: 'Build', page: 'plan' },
];

/** Workspace page where the current step is done. The AI check starts on the questions page. */
export function pageForStep(key) {
  return key === 'analysis' ? 'discovery' : STEPS.find((s) => s.key === key)?.page || 'discovery';
}
