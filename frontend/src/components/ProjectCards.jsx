import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { STEPS } from '../utils/flow';
import { formatDate } from '../utils/formatters';
import StatusBadge from './ui/StatusBadge';

function StepDots({ steps }) {
  const index = steps.findIndex((s) => s.current);
  return (
    <div>
      <p className="text-xs font-semibold text-navy-900 mb-1">
        Step {index + 1} of {STEPS.length}: {STEPS[index]?.label}
      </p>
      <div className="flex gap-1" aria-hidden="true">
        {steps.map((s) => (
          <span
            key={s.key}
            className={`h-1.5 flex-1 rounded-full ${s.done ? 'bg-teal-500' : s.current ? 'bg-navy-900' : 'bg-slate-200'}`}
          />
        ))}
      </div>
    </div>
  );
}

/** Project cards for both dashboards. The next step is highlighted when it is this person's turn. */
export default function ProjectCards({ projects, linkFor, actionsFor }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      {projects.map((project) => {
        const mine = project.next_step && project.next_step.waiting_on === project.my_role;
        const other = project.my_role === 'client' ? project.freelancer_name : project.client_name;
        const actions = actionsFor?.(project) || [];
        return (
          <article
            key={project.id}
            className="min-w-0 rounded-2xl bg-white border border-slate-200 p-4 sm:p-5 flex flex-col justify-between"
          >
            <div className="min-w-0">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <h2 className="text-lg font-bold text-navy-900 break-words min-w-0">{project.title}</h2>
                <StatusBadge value={project.workflow_status || project.status} />
              </div>
              <p className="text-xs font-medium text-navy-700 mt-0.5">
                {project.my_role === 'client' ? 'Freelancer' : 'Client'}:{' '}
                {other || (project.pending_freelancer ? `waiting for ${project.pending_freelancer}` : 'not linked yet')}
              </p>
              {project.summary && <p className="text-sm text-navy-800 mt-3 line-clamp-2">{project.summary}</p>}
              {project.steps && (
                <div className="mt-4">
                  <StepDots steps={project.steps} />
                </div>
              )}
              {project.next_step && (
                <p
                  className={`mt-3 rounded-lg px-3 py-2 text-xs font-semibold ${
                    mine ? 'bg-lime-400/30 text-navy-900' : 'bg-cream-100 text-navy-700'
                  }`}
                >
                  {mine
                    ? 'Your turn: '
                    : project.next_step.waiting_on
                      ? `Waiting for the ${project.next_step.waiting_on}: `
                      : ''}
                  {project.next_step.text}
                </p>
              )}
              {project.delivery_status === 'sent' && project.delivery_url && (
                <div className="mt-3 rounded-lg bg-lime-400/25 border border-lime-500/40 px-3 py-2 text-xs text-navy-900">
                  <span className="font-bold">Delivered Website: </span>
                  <a
                    href={project.delivery_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-semibold text-teal-800 underline break-all"
                  >
                    {project.delivery_url}
                  </a>
                </div>
              )}
              {actions.length > 0 && (
                <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {actions.map(({ label, to, onClick, icon: Icon }) => {
                    const style =
                      'flex items-center gap-2 rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-semibold text-navy-900 hover:border-teal-400';
                    const content = (
                      <>
                        <Icon className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" /> {label}
                      </>
                    );
                    return to ? (
                      <Link key={label} to={to} className={style}>
                        {content}
                      </Link>
                    ) : (
                      <button key={label} type="button" onClick={onClick} className={style}>
                        {content}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
              <Link
                to={linkFor(project)}
                aria-label={`Open ${project.title}`}
                className="inline-flex items-center gap-1.5 text-sm font-bold text-teal-700 hover:underline"
              >
                Open <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <span className="text-xs text-navy-700">{formatDate(project.updated_at)}</span>
            </div>
          </article>
        );
      })}
    </div>
  );
}
