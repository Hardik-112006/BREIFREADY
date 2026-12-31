import React from 'react';
import ProjectCards from '../components/ProjectCards';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import { useAsyncData } from '../hooks/useAsyncData';
import AppLayout from '../layouts/AppLayout';
import { projectService } from '../services/projectService';

export default function ReceivedBriefsPage() {
  const { data, loading, error, reload } = useAsyncData(() => projectService.list().then((res) => res.data), []);
  const received = (data || []).filter((p) => p.my_role === 'freelancer' && !p.is_owner);

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900">Received briefs</h1>
      <p className="text-sm text-navy-700 mb-6">Projects that clients prepared and shared with you.</p>
      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && received.length === 0 && (
        <EmptyState
          title="No briefs received yet"
          description="When a client sends you a link, open it and accept. The project then appears here."
        />
      )}
      {received.length > 0 && <ProjectCards projects={received} linkFor={(p) => `/projects/${p.id}/requirements`} />}
    </AppLayout>
  );
}
