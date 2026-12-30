/** Page to open after signing in. Only paths inside this app are accepted. */
export function nextPath(params) {
  const next = params.get('next') || '';
  return /^\/(?![/\\])/.test(next) ? next : '/dashboard';
}

export const clientUrl = (token) => `${window.location.origin}/client/${token}`;
export const inviteUrl = (token) => `${window.location.origin}/invite/${token}`;
