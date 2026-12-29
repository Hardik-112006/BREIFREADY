import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Play, Plus } from 'lucide-react';
import { projectsApi } from '../api/endpoints';
import Layout from '../components/Layout';
import StatusBadge from '../components/ui/StatusBadge';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';

export default function RequestEditorPage() {
  const { projectId } = useParams();
  const [requests, setRequests] = useState([]);
  const [rawContent, setRawContent] = useState('');
  const [sourceType, setSourceType] = useState('email');
  const [workflowMsg, setWorkflowMsg] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    projectsApi
      .listRequests(projectId)
      .then((res) => setRequests(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load requests.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleAdd = async (e) => {
    e.preventDefault();
    if (rawContent.trim().length < 5) return;
    await projectsApi.createRequest(projectId, {
      source_type: sourceType,
      raw_content: rawContent,
    });
    setRawContent('');
    load();
  };

  const handleRunWorkflow = async () => {
    const res = await projectsApi.runWorkflow(projectId);
    setWorkflowMsg(
      `Orchestrator status: ${res.data.status} (Gemini configured: ${res.data.gemini.configured})`
    );
  };

  return (
    <Layout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Project Request Input Editor</h1>
          <p className="text-sm text-navy-700/70">
            Capture raw client messages and trigger the Orchestrator pipeline.
          </p>
        </div>
        <button
          type="button"
          onClick={handleRunWorkflow}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-lime-400 text-navy-950 font-bold text-sm hover:bg-lime-500"
        >
          <Play className="h-4 w-4" /> Run Orchestrator
        </button>
      </div>

      {workflowMsg && (
        <div className="mb-4 rounded-xl bg-teal-500/10 border border-teal-500/30 px-4 py-3 text-xs font-semibold text-navy-900">
          {workflowMsg}
        </div>
      )}

      <form
        onSubmit={handleAdd}
        className="rounded-2xl bg-white border border-slate-200 p-5 mb-6 space-y-3"
      >
        <div className="flex items-center justify-between">
          <label className="text-xs font-bold uppercase tracking-wider text-navy-700">
            Add Client Message / Email
          </label>
          <select
            value={sourceType}
            onChange={(e) => setSourceType(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-1 text-xs"
          >
            <option value="email">Email</option>
            <option value="chat">Chat / Slack</option>
            <option value="meeting_notes">Meeting Notes</option>
            <option value="document">Document</option>
          </select>
        </div>
        <textarea
          rows={4}
          required
          value={rawContent}
          onChange={(e) => setRawContent(e.target.value)}
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          placeholder="Paste client request text here..."
        />
        <button
          type="submit"
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-navy-900 text-white text-xs font-semibold hover:bg-navy-800"
        >
          <Plus className="h-3.5 w-3.5" /> Save Request
        </button>
      </form>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && requests.length === 0 && (
        <EmptyState title="No client requests saved" description="Paste a client email above." />
      )}
      {!loading && !error && requests.length > 0 && (
        <div className="space-y-3">
          {requests.map((req) => (
            <div key={req.id} className="rounded-xl bg-white border border-slate-200 p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold uppercase text-teal-600">{req.source_type}</span>
                <StatusBadge value={req.status} />
              </div>
              <p className="text-sm text-navy-900 whitespace-pre-wrap">{req.raw_content}</p>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
