import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, CheckCircle2, PlusCircle } from 'lucide-react';
import ProjectCards from '../components/ProjectCards';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import { useAuth } from '../context/AuthContext';
import AppLayout from '../layouts/AppLayout';
import { projectService } from '../services/projectService';
import { formatDate } from '../utils/formatters';

export default function DashboardPage() {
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

  const approvedCount = projects.filter((p) => p.status === 'approved').length;
  const myTurnCount = projects.filter((p) => p.next_step && p.next_step.waiting_on === p.my_role).length;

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
        <Card>
          <p className="text-xs font-semibold uppercase text-navy-700/70">Total Projects</p>
          <p className="text-3xl font-extrabold text-navy-900 mt-1">{projects.length}</p>
        </Card>
        <Card>
          <p className="text-xs font-semibold uppercase text-navy-700/70">Waiting For You</p>
          <p className="text-3xl font-extrabold text-teal-600 mt-1">{myTurnCount}</p>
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
          <div className="lg:col-span-2">
            <ProjectCards
              projects={projects}
              linkFor={(p) => (isClient ? `/client/${p.client_token}` : `/projects/${p.id}/discovery`)}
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
