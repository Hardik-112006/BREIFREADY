import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, ArrowRight, CheckCircle2, FolderKanban, PlusCircle } from 'lucide-react';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import AppLayout from '../layouts/AppLayout';
import { projectService } from '../services/projectService';
import { formatDate } from '../utils/formatters';

export default function DashboardPage() {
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

  const approvedCount = projects.filter((p) => p.status === 'approved').length;
  const draftCount = projects.filter((p) => p.status !== 'approved').length;

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Project Dashboard</h1>
          <p className="text-sm text-navy-700/70">
            Manage client requests, requirement intelligence, and brief approvals.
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
        <Card>
          <p className="text-xs font-semibold uppercase text-navy-700/70">Total Projects</p>
          <p className="text-3xl font-extrabold text-navy-900 mt-1">{projects.length}</p>
        </Card>
        <Card>
          <p className="text-xs font-semibold uppercase text-navy-700/70">Draft / In Review</p>
          <p className="text-3xl font-extrabold text-teal-600 mt-1">{draftCount}</p>
        </Card>
        <Card>
          <p className="text-xs font-semibold uppercase text-navy-700/70">Approved Briefs</p>
          <p className="text-3xl font-extrabold text-lime-500 mt-1">{approvedCount}</p>
        </Card>
      </div>

      {loading && <LoadingState message="Loading your projects..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadProjects} />}
      {!loading && !error && projects.length === 0 && (
        <EmptyState
          title="No projects yet"
          description="Create your first project to capture a client request and run BriefReady analysis."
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
          <div className="lg:col-span-2 grid sm:grid-cols-2 gap-4">
            {projects.map((project) => (
              <div
                key={project.id}
                className="rounded-2xl bg-white border border-slate-200 p-5 flex flex-col justify-between hover:border-teal-500/50 transition"
              >
                <div>
                  <div className="flex items-start justify-between gap-2 mb-3">
                    <FolderKanban className="h-5 w-5 text-teal-600 shrink-0 mt-0.5" />
                    <StatusBadge value={project.status} />
                  </div>
                  <h2 className="text-lg font-bold text-navy-900">{project.title}</h2>
                  <p className="text-xs font-medium text-navy-700/70 mt-0.5">
                    Client: {project.client_name}
                  </p>
                  {project.summary && (
                    <p className="text-sm text-navy-700/80 mt-3 line-clamp-2">{project.summary}</p>
                  )}
                </div>
                <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between">
                  <Link
                    to={`/projects/${project.id}/discovery`}
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-600 hover:text-teal-700"
                  >
                    Open Workspace <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <span className="text-[11px] text-slate-400">{formatDate(project.updated_at)}</span>
                </div>
              </div>
            ))}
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
