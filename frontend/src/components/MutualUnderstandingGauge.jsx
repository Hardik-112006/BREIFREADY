import React from 'react';

export default function MutualUnderstandingGauge({ score = 0 }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const barColor =
    clamped >= 80 ? 'bg-lime-500' : clamped >= 50 ? 'bg-teal-500' : 'bg-amber-500';
  const label =
    clamped >= 80 ? 'High Alignment' : clamped >= 50 ? 'Moderate Alignment' : 'Needs Clarification';

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5">
      <div className="flex items-center justify-between mb-2">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-navy-700/70">
            Mutual Understanding Score
          </p>
          <p className="text-sm font-medium text-navy-900">{label}</p>
        </div>
        <span className="text-3xl font-extrabold text-navy-900">{clamped.toFixed(0)}%</span>
      </div>
      <div className="w-full h-3 rounded-full bg-slate-100 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
