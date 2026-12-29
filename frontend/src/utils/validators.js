export function validateEmail(email) {
  if (!email || !email.trim()) return 'Email address is required.';
  const pattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!pattern.test(email.trim())) return 'Enter a valid email address.';
  return '';
}

export function validateRequired(value, label = 'This field', minLength = 1) {
  if (!value || !value.trim()) return `${label} is required.`;
  if (value.trim().length < minLength) {
    return `${label} must be at least ${minLength} characters.`;
  }
  return '';
}

export function validatePassword(password) {
  if (!password) return 'Password is required.';
  if (password.length < 8) return 'Password must be at least 8 characters.';
  return '';
}
