import React from 'react';
import { Link } from 'react-router-dom';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useAsyncData } from '../hooks/useAsyncData';
import AppLayout from '../layouts/AppLayout';
import { projectService } from '../services/projectService';

/** One entry per client. The email identifies a client; without one, the name does. */
export function groupByClient(projects) {
  const clients = new Map();
  projects
    .filter((p) => p.my_role === 'freelancer')
    .forEach((p) => {
      const key = (p.client_email || p.client_name).trim().toLowerCase();
      if (!clients.has(key)) {
        clients.set(key, { key, name: p.client_name, email: p.client_email, linked: false, projects: [] });
      }
      const client = clients.get(key);
      client.projects.push(p);
      client.linked = client.linked || p.client_linked;
    });
  return [...clients.values()];
}

export default function MyClientsPage() {
  const { data, loading, error, reload } = useAsyncData(() => projectService.list().then((res) => res.data), []);
  const clients = groupByClient(data || []);

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900">My clients</h1>
      <p className="text-sm text-navy-700 mb-6">Everyone you work with, and where each project stands.</p>
      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && clients.length === 0 && (
        <EmptyState title="No clients yet" description="Create a project or accept a shared brief." />
      )}
      <div className="grid md:grid-cols-2 gap-4">
        {clients.map((client) => (
          <Card
            key={client.key}
            title={client.name}
            subtitle={[client.email, client.linked ? 'Has an account' : 'Uses the private link'].filter(Boolean).join(', ')}
          >
            <ul className="divide-y divide-slate-100">
              {client.projects.map((p) => (
                <li key={p.id} className="py-2.5 flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <Link to={`/projects/${p.id}/discovery`} className="text-sm font-bold text-teal-700 hover:underline">
                      {p.title}
                    </Link>
                    <p className="text-xs text-navy-700">{p.next_step.text}</p>
                  </div>
                  <StatusBadge value={p.status} />
                </li>
              ))}
            </ul>
          </Card>
        ))}
      </div>
    </AppLayout>
  );
}
