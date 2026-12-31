import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Eye, Mail, UserCheck, X } from 'lucide-react';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useAsyncData } from '../hooks/useAsyncData';
import AppLayout from '../layouts/AppLayout';
import { projectService } from '../services/projectService';
import { formatDate } from '../utils/formatters';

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
  const [selectedKey, setSelectedKey] = useState(null);
  const selectedClient = clients.find((c) => c.key === selectedKey) || null;

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900">My Clients</h1>
      <p className="text-sm text-navy-700 mb-6">
        View-only directory of clients associated with your projects.
      </p>
      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && clients.length === 0 && (
        <EmptyState title="No clients yet" description="Clients appear here once a project is shared with you." />
      )}
      {selectedClient && (
        <Card
          className="mb-6 border-teal-500/50"
          title={`Client Profile: ${selectedClient.name}`}
          subtitle={selectedClient.linked ? 'Registered BriefReady client account' : 'Private link client'}
          action={
            <button
              type="button"
              onClick={() => setSelectedKey(null)}
              aria-label="Close client profile"
              className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100"
            >
              <X className="h-4 w-4" />
            </button>
          }
        >
          <div className="grid sm:grid-cols-2 gap-3 text-xs bg-cream-50 rounded-xl p-4 mb-4">
            <div className="flex items-center gap-2 text-navy-800">
              <Mail className="h-4 w-4 text-teal-600" />
              <span>Email: {selectedClient.email || 'Not provided'}</span>
            </div>
            <div className="flex items-center gap-2 text-navy-800">
              <UserCheck className="h-4 w-4 text-teal-600" />
              <span>Associated Projects: {selectedClient.projects.length}</span>
            </div>
          </div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-navy-700 mb-2">
            Projects for {selectedClient.name}
          </h3>
          <ul className="divide-y divide-slate-100">
            {selectedClient.projects.map((p) => (
              <li key={p.id} className="py-2.5 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <Link to={`/projects/${p.id}/request`} className="text-sm font-bold text-teal-700 hover:underline">
                    {p.title}
                  </Link>
                  {p.summary && <p className="text-xs text-navy-700/80">{p.summary}</p>}
                  <p className="text-[11px] text-slate-500">Created {formatDate(p.created_at)}</p>
                </div>
                <StatusBadge value={p.workflow_status || p.status} />
              </li>
            ))}
          </ul>
        </Card>
      )}
      <div className="grid md:grid-cols-2 gap-4">
        {clients.map((client) => (
          <Card
            key={client.key}
            title={client.name}
            subtitle={[client.email, client.linked ? 'Has an account' : 'Uses the private link'].filter(Boolean).join(', ')}
            action={
              <button
                type="button"
                onClick={() => setSelectedKey(client.key)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-navy-900 hover:border-teal-500"
              >
                <Eye className="h-3.5 w-3.5 text-teal-600" /> Open Profile
              </button>
            }
          >
            <ul className="divide-y divide-slate-100">
              {client.projects.map((p) => (
                <li key={p.id} className="py-2.5 flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <Link to={`/projects/${p.id}/request`} className="text-sm font-bold text-teal-700 hover:underline">
                      {p.title}
                    </Link>
                    <p className="text-xs text-navy-700">{p.next_step.text}</p>
                  </div>
                  <StatusBadge value={p.workflow_status || p.status} />
                </li>
              ))}
            </ul>
          </Card>
        ))}
      </div>
    </AppLayout>
  );
}
