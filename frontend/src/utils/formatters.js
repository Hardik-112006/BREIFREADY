const CURRENCY = import.meta.env.VITE_CURRENCY || 'INR';

export function formatCurrency(value) {
  if (value === null || value === undefined || value === '') return 'N/A';
  return new Intl.NumberFormat(CURRENCY === 'INR' ? 'en-IN' : 'en-US', {
    style: 'currency',
    currency: CURRENCY,
    maximumFractionDigits: 0,
  }).format(Number(value));
}

export function formatDate(value) {
  if (!value) return '—';
  return new Date(value).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}
