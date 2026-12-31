/** The one path a project follows. Client and freelancer see the same five steps. */
export const STEPS = [
  { key: 'questions', label: 'Questions', page: 'questions' },
  { key: 'analysis', label: 'AI check', page: 'requirements' },
  { key: 'followups', label: 'Follow-ups', page: 'questions' },
  { key: 'brief', label: 'Brief and approval', page: 'brief' },
  { key: 'build', label: 'Build', page: 'plan' },
];

/** Workspace page where the current step is done. */
export function pageForStep(key) {
  return key === 'analysis' ? 'requirements' : STEPS.find((s) => s.key === key)?.page || 'requirements';
}
