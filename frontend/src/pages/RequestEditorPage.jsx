import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Play, Plus } from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { errorMessage, sourceMessage } from '../services/analysisService';
import { projectService } from '../services/projectService';
import { validateRequired } from '../utils/validators';

export default function RequestEditorPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [requests, setRequests] = useState([]);
  const [rawContent, setRawContent] = useState('');
  const [sourceType, setSourceType] = useState('email');
  const [formError, setFormError] = useState('');
  const [workflowResult, setWorkflowResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    projectService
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
    const err = validateRequired(rawContent, 'Client message', 5);
    if (err) {
      setFormError(err);
      return;
    }
    setFormError('');
    await projectService.createRequest(projectId, {
      source_type: sourceType,
      raw_content: rawContent,
    });
    addToast('Client request saved.');
    setRawContent('');
    load();
  };

  const handleRunWorkflow = async () => {
    setRunning(true);
    try {
      const res = await projectService.runWorkflow(projectId);
      setWorkflowResult(res.data);
      addToast('Analysis finished and a brief was created.');
      load();
    } catch (err) {
      addToast(errorMessage(err, 'The analysis failed. Try again.'), 'error');
    } finally {
      setRunning(false);
    }
  };

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Request Editor</h1>
          <p className="text-sm text-navy-700/70">
            Paste client messages or emails. They are analyzed together with the discovery answers.
          </p>
        </div>
        <Button variant="accent" onClick={handleRunWorkflow} disabled={running}>
          <Play className="h-4 w-4" /> {running ? 'Analyzing...' : 'Analyze and create brief'}
        </Button>
      </div>

      {workflowResult && (
        <div className="mb-4 rounded-xl bg-teal-500/10 border border-teal-500/30 p-4 text-xs text-navy-900 space-y-2">
          <p className="font-bold">
            {workflowResult.summary.counts.confirmed} confirmed, {workflowResult.summary.counts.unclear}{' '}
            unclear, {workflowResult.summary.counts.missing} missing requirements
          </p>
          <p className="text-navy-700">{sourceMessage(workflowResult.summary)}</p>
          <p className="flex gap-4 font-semibold text-teal-700">
            <Link to={`/projects/${projectId}/requirements`}>View requirements</Link>
            <Link to={`/projects/${projectId}/brief`}>Open the brief</Link>
          </p>
        </div>
      )}

      <Card className="mb-6">
        <form onSubmit={handleAdd} className="space-y-3" noValidate>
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
            value={rawContent}
            onChange={(e) => setRawContent(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            placeholder="Paste client request text here..."
          />
          {formError && <p className="text-xs font-medium text-rose-600">{formError}</p>}
          <Button type="submit" variant="secondary">
            <Plus className="h-3.5 w-3.5" /> Save Request
          </Button>
        </form>
      </Card>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && requests.length === 0 && (
        <EmptyState title="No client requests saved" description="Paste a client email above." />
      )}
      {!loading && !error && requests.length > 0 && (
        <div className="space-y-3">
          {requests.map((req) => (
            <Card key={req.id}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold uppercase text-teal-600">{req.source_type}</span>
                <StatusBadge value={req.status} />
              </div>
              <p className="text-sm text-navy-900 whitespace-pre-wrap">{req.raw_content}</p>
            </Card>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
