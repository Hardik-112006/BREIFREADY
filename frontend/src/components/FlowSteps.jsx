import React from 'react';
import { Link } from 'react-router-dom';
import { Check } from 'lucide-react';
import { STEPS } from '../utils/flow';

/** Numbered progress for the whole project. With `linkFor`, each step opens its page. */
export default function FlowSteps({ steps, linkFor }) {
  if (!steps?.length) return null;
  const state = Object.fromEntries(steps.map((s) => [s.key, s]));
  return (
    <ol aria-label="Project steps" className="grid grid-cols-5 gap-1 sm:gap-2">
      {STEPS.map(({ key, label, page }, index) => {
        const { done, current } = state[key] || {};
        const content = (
          <>
            <span
              className={`mx-auto sm:mx-0 h-7 w-7 shrink-0 rounded-full flex items-center justify-center text-xs font-bold ${
                current
                  ? 'bg-navy-900 text-white'
                  : done
                    ? 'bg-teal-500 text-navy-950'
                    : 'bg-slate-200 text-navy-700'
              }`}
            >
              {done ? <Check className="h-4 w-4" aria-hidden="true" /> : index + 1}
            </span>
            <span className={`text-[11px] sm:text-sm leading-tight ${current ? 'font-bold text-navy-900' : 'text-navy-700'}`}>
              {label}
              <span className="sr-only">{done ? ' (done)' : current ? ' (current step)' : ' (not started)'}</span>
            </span>
          </>
        );
        const style = 'flex flex-col sm:flex-row sm:items-center gap-1.5 sm:gap-2 text-center sm:text-left rounded-lg p-1';
        return (
          <li key={key} aria-current={current ? 'step' : undefined}>
            {linkFor ? (
              <Link to={linkFor(page)} className={`${style} hover:bg-slate-100`}>
                {content}
              </Link>
            ) : (
              <div className={style}>{content}</div>
            )}
          </li>
        );
      })}
    </ol>
  );
}
