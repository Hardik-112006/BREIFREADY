import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, ArrowRight, CheckCircle2, PlusCircle } from 'lucide-react';
import ProjectCards from '../components/ProjectCards';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import { useAuth } from '../context/AuthContext';
import AppLayout from '../layouts/AppLayout';
import { projectService } from '../services/projectService';
import { formatDate } from '../utils/formatters';

const FILTERS = {
  all: { label: 'Total Projects', color: 'text-navy-900', match: () => true },
  mine: {
    label: 'Waiting For You',
    color: 'text-teal-600',
    match: (p) => p.next_step && p.next_step.waiting_on === p.my_role,
  },
  approved: { label: 'Approved Briefs', color: 'text-lime-500', match: (p) => p.status === 'approved' },
};

export default function DashboardPage() {
  const navigate = useNavigate();
  const [filter, setFilter] = useState('all');
  const { user } = useAuth();
  const isClient = user?.role === 'client';
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadProjects = () => {
    setLoading(true);
    setError('');
    projectService
      .list()
      .then((res) => setProjects(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load projects.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const linkFor = (p) => (isClient ? `/client/${p.client_token}` : `/projects/${p.id}/discovery`);
  const shown = projects.filter(FILTERS[filter].match);

  // One match opens directly. Several are listed below.
  const openCard = (key) => {
    const found = projects.filter(FILTERS[key].match);
    if (key !== 'all' && found.length === 1) {
      const [p] = found;
      const briefPage = isClient ? `/client/${p.client_token}#brief` : `/projects/${p.id}/brief`;
      navigate(key === 'approved' ? briefPage : linkFor(p));
      return;
    }
    setFilter(key);
    document.getElementById('project-list')?.scrollIntoView?.({ behavior: 'smooth' });
  };

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">{isClient ? 'My Projects' : 'Project Dashboard'}</h1>
          <p className="text-sm text-navy-700/70">
            {isClient
              ? 'Answer questions, approve briefs, and share them with a freelancer.'
              : 'Manage client requests, requirement intelligence, and brief approvals.'}
          </p>
        </div>
        <Link
          to="/projects/new"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-teal-500 text-navy-950 font-bold text-sm hover:bg-teal-400 transition"
        >
          <PlusCircle className="h-4 w-4" /> Create Project
        </Link>
      </div>

      <div className="grid sm:grid-cols-3 gap-4 mb-6">
        {Object.entries(FILTERS).map(([key, { label, color, match }]) => (
          <button
            key={key}
            type="button"
            onClick={() => openCard(key)}
            className="flex items-center justify-between rounded-2xl bg-white border border-slate-200 p-5 shadow-sm text-left transition hover:border-teal-400"
          >
            <span>
              <span className="block text-xs font-semibold uppercase text-navy-700/70">{label}</span>
              <span className={`block text-3xl font-extrabold mt-1 ${color}`}>{projects.filter(match).length}</span>
            </span>
            <ArrowRight className="h-4 w-4 text-navy-700" aria-hidden="true" />
          </button>
        ))}
      </div>

      {loading && <LoadingState message="Loading your projects..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadProjects} />}
      {!loading && !error && projects.length === 0 && (
        <EmptyState
          title="No projects yet"
          description={
            isClient
              ? 'Describe your idea and answer a few questions. BriefReady turns them into a brief a freelancer can price.'
              : 'Create your first project to capture a client request and run BriefReady analysis.'
          }
          action={
            <Link
              to="/projects/new"
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold"
            >
              Create First Project
            </Link>
          }
        />
      )}

      {!loading && !error && projects.length > 0 && (
        <div className="grid lg:grid-cols-3 gap-6">
          <div id="project-list" className="lg:col-span-2">
            {filter !== 'all' && (
              <p className="mb-3 text-sm font-semibold text-navy-900">
                {FILTERS[filter].label}: {shown.length || 'none right now'}{' '}
                <button type="button" onClick={() => setFilter('all')} className="ml-2 font-bold text-teal-700 underline">
                  Show all projects
                </button>
              </p>
            )}
            <ProjectCards
              projects={shown}
              linkFor={linkFor}
            />
          </div>

          <Card
            title="Recent Activity"
            subtitle="Latest project updates"
            action={<Activity className="h-4 w-4 text-teal-600" />}
          >
            <div className="space-y-3">
              {projects.slice(0, 5).map((p) => (
                <div key={p.id} className="flex items-start gap-2.5 text-xs">
                  <CheckCircle2 className="h-4 w-4 text-teal-500 shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold text-navy-900">{p.title}</p>
                    <p className="text-navy-700/70">
                      Status: {p.status} · {formatDate(p.updated_at)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </AppLayout>
  );
}
