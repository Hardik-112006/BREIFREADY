import React from 'react';

const STATUS_STYLES = {
  confirmed: 'bg-teal-500/15 text-teal-700 border-teal-500/30',
  approved: 'bg-lime-500/20 text-navy-900 border-lime-500/40',
  declined: 'bg-rose-100 text-rose-800 border-rose-300',
  'project submitted': 'bg-slate-100 text-slate-700 border-slate-300',
  'under analysis': 'bg-teal-500/15 text-teal-800 border-teal-500/30',
  'questions pending': 'bg-amber-100 text-amber-800 border-amber-300',
  'client responded': 'bg-teal-500/15 text-teal-800 border-teal-500/30',
  'under review': 'bg-indigo-100 text-indigo-800 border-indigo-300',
  'changes requested': 'bg-amber-100 text-amber-900 border-amber-400',
  'mutual review': 'bg-teal-500/20 text-navy-900 border-teal-500/40',
  active: 'bg-teal-500/15 text-teal-700 border-teal-500/30',
  unclear: 'bg-amber-100 text-amber-800 border-amber-300',
  sent: 'bg-amber-100 text-amber-800 border-amber-300',
  changes_requested: 'bg-amber-100 text-amber-800 border-amber-300',
  requested: 'bg-amber-100 text-amber-800 border-amber-300',
  pending: 'bg-amber-100 text-amber-800 border-amber-300',
  draft: 'bg-slate-100 text-slate-700 border-slate-300',
  missing: 'bg-rose-100 text-rose-800 border-rose-300',
  rejected: 'bg-rose-100 text-rose-800 border-rose-300',
  high: 'bg-rose-100 text-rose-800 border-rose-300',
  critical: 'bg-rose-200 text-rose-900 border-rose-400',
  medium: 'bg-amber-100 text-amber-800 border-amber-300',
  low: 'bg-slate-100 text-slate-700 border-slate-300',
};

export default function StatusBadge({ value }) {
  const key = (value || 'draft').toLowerCase();
  const style = STATUS_STYLES[key] || STATUS_STYLES.draft;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize ${style}`}
    >
      {(value || 'draft').replace(/_/g, ' ')}
    </span>
  );
}
