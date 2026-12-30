import React from 'react';
import { Check } from 'lucide-react';

const TEXT = { todo: 'Not started', in_progress: 'In progress', done: 'Finished' };

/** The phases of the work with what is finished, in progress, or still to come. */
export default function ProgressSteps({ phases }) {
  const done = phases.filter((p) => p.status === 'done').length;
  const percent = Math.round((100 * done) / phases.length);
  return (
    <div>
      <p className="text-sm font-bold text-navy-900 mb-1.5">
        {done} of {phases.length} parts finished
      </p>
      <div
        role="progressbar"
        aria-label="Work progress"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        className="h-2 rounded-full bg-slate-200 overflow-hidden"
      >
        <div className="h-full bg-teal-500" style={{ width: `${percent}%` }} />
      </div>
      <ol className="mt-4 space-y-3">
        {phases.map((p, i) => (
          <li key={p.key} className="flex gap-3">
            <span
              className={`h-6 w-6 shrink-0 rounded-full flex items-center justify-center text-xs font-bold ${
                p.status === 'done'
                  ? 'bg-teal-500 text-navy-950'
                  : p.status === 'in_progress'
                    ? 'bg-navy-900 text-white'
                    : 'bg-slate-200 text-navy-700'
              }`}
            >
              {p.status === 'done' ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : i + 1}
            </span>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-navy-900">
                {p.title} <span className="font-normal text-navy-700">({TEXT[p.status]})</span>
              </p>
              <p className="text-xs text-navy-700">Finished when: {p.done_when}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
