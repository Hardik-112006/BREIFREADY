import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { feasibilityApi } from '../api/endpoints';
import Layout from '../components/Layout';
import StatusBadge from '../components/ui/StatusBadge';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';

export default function RealityCheckPage() {
  const { projectId } = useParams();
  const [items, setItems] = useState([]);
  const [form, setForm] = useState({
    client_budget: '',
    estimated_budget: '',
    client_timeline_weeks: '',
    estimated_weeks: '',
    feasibility_score: '75',
    risk_summary: '',
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    feasibilityApi
      .list(projectId)
      .then((res) => setItems(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load feasibility data.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleCreate = async (e) => {
    e.preventDefault();
    await feasibilityApi.create(projectId, {
      client_budget: form.client_budget ? Number(form.client_budget) : null,
      estimated_budget: form.estimated_budget ? Number(form.estimated_budget) : null,
      client_timeline_weeks: form.client_timeline_weeks
        ? Number(form.client_timeline_weeks)
        : null,
      estimated_weeks: form.estimated_weeks ? Number(form.estimated_weeks) : null,
      feasibility_score: Number(form.feasibility_score) || 0,
      risk_summary: form.risk_summary || null,
    });
    load();
  };

  return (
    <Layout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">RealityCheck Feasibility</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Compare client budget and timeline expectations against realistic delivery estimates.
      </p>

      <form
        onSubmit={handleCreate}
        className="rounded-2xl bg-white border border-slate-200 p-5 mb-6 space-y-3"
      >
        <div className="grid md:grid-cols-5 gap-3">
          <input
            type="number"
            value={form.client_budget}
            onChange={(e) => setForm({ ...form, client_budget: e.target.value })}
            placeholder="Client Budget ($)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            value={form.estimated_budget}
            onChange={(e) => setForm({ ...form, estimated_budget: e.target.value })}
            placeholder="Est. Budget ($)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            value={form.client_timeline_weeks}
            onChange={(e) => setForm({ ...form, client_timeline_weeks: e.target.value })}
            placeholder="Client Weeks"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            value={form.estimated_weeks}
            onChange={(e) => setForm({ ...form, estimated_weeks: e.target.value })}
            placeholder="Est. Weeks"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            min="0"
            max="100"
            value={form.feasibility_score}
            onChange={(e) => setForm({ ...form, feasibility_score: e.target.value })}
            placeholder="Score (0-100)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <textarea
          rows={2}
          value={form.risk_summary}
          onChange={(e) => setForm({ ...form, risk_summary: e.target.value })}
          placeholder="Risk summary and MVP trade-off recommendations..."
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-teal-500 text-navy-950 font-bold text-xs"
        >
          Save Assessment
        </button>
      </form>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && items.length === 0 && (
        <EmptyState title="No feasibility assessments yet" />
      )}
      {!loading && !error && items.length > 0 && (
        <div className="space-y-4">
          {items.map((item) => (
            <div key={item.id} className="rounded-xl bg-white border border-slate-200 p-5">
              <div className="flex items-center justify-between mb-3">
                <span className="text-lg font-extrabold text-navy-900">
                  Feasibility Score: {item.feasibility_score}%
                </span>
                <StatusBadge value={item.status} />
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs bg-cream-50 p-3 rounded-lg">
                <div>Client Budget: ${item.client_budget ?? 'N/A'}</div>
                <div>Estimated Budget: ${item.estimated_budget ?? 'N/A'}</div>
                <div>Client Timeline: {item.client_timeline_weeks ?? 'N/A'} wks</div>
                <div>Estimated Timeline: {item.estimated_weeks ?? 'N/A'} wks</div>
              </div>
              {item.risk_summary && (
                <p className="text-sm text-navy-800 mt-3">{item.risk_summary}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
