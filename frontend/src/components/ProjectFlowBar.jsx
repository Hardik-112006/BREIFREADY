import React, { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { projectService } from '../services/projectService';
import { pageForStep } from '../utils/flow';
import FlowSteps from './FlowSteps';

/** Shown on every workspace page, so each tool is visibly part of one flow. */
export default function ProjectFlowBar({ projectId }) {
  const [project, setProject] = useState(null);
  const { pathname } = useLocation();

  useEffect(() => {
    let active = true;
    const load = () =>
      projectService
        .get(projectId)
        .then((res) => active && setProject(res.data))
        .catch(() => {});
    load();
    // apiClient announces every saved change, so the bar never shows an old step.
    window.addEventListener('briefready:changed', load);
    return () => {
      active = false;
      window.removeEventListener('briefready:changed', load);
    };
  }, [projectId]);

  if (!project?.steps) return null;
  const link = (page) => `/projects/${projectId}/${page}`;
  const next = project.next_step;
  const target = link(next.page || pageForStep(next.step));

  return (
    <section aria-label="Project progress" className="mb-6 rounded-2xl bg-white border border-slate-200 p-4">
      <p className="text-sm font-bold text-navy-900 mb-3">
        {project.title} <span className="font-normal text-navy-700">for {project.client_name}</span>
      </p>
      <FlowSteps steps={project.steps} linkFor={link} />
      <div className="mt-3 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-sm">
        <p className="text-navy-900">
          <strong>{next.waiting_on === 'client' ? 'Waiting for the client:' : 'Next:'}</strong> {next.text}
        </p>
        {next.waiting_on !== null && pathname !== target && (
          <Link to={target} className="inline-flex items-center gap-1 font-bold text-teal-700 hover:underline">
            Go to this step <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </div>
    </section>
  );
}
