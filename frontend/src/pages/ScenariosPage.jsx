import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { scenariosApi } from '../api/endpoints';
import Layout from '../components/Layout';
import StatusBadge from '../components/ui/StatusBadge';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';

export default function ScenariosPage() {
  const { projectId } = useParams();
  const [scenarios, setScenarios] = useState([]);
  const [form, setForm] = useState({
    title: '',
    scenario_prompt: '',
    edge_case_category: 'concurrency',
    risk_level: 'medium',
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    scenariosApi
      .list(projectId)
      .then((res) => setScenarios(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load scenarios.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleAdd = async (e) => {
    e.preventDefault();
    await scenariosApi.create(projectId, form);
    setForm({ title: '', scenario_prompt: '', edge_case_category: 'concurrency', risk_level: 'medium' });
    load();
  };

  return (
    <Layout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">Scenario Stress Questionnaire</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Surface edge-case operational decisions before implementation begins.
      </p>

      <form
        onSubmit={handleAdd}
        className="rounded-2xl bg-white border border-slate-200 p-5 mb-6 space-y-3"
      >
        <div className="grid md:grid-cols-3 gap-3">
          <input
            required
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            placeholder="Scenario title..."
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            value={form.edge_case_category}
            onChange={(e) => setForm({ ...form, edge_case_category: e.target.value })}
            placeholder="Category (e.g., billing, security)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={form.risk_level}
            onChange={(e) => setForm({ ...form, risk_level: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="low">Low Risk</option>
            <option value="medium">Medium Risk</option>
            <option value="high">High Risk</option>
            <option value="critical">Critical Risk</option>
          </select>
        </div>
        <textarea
          required
          rows={2}
          value={form.scenario_prompt}
          onChange={(e) => setForm({ ...form, scenario_prompt: e.target.value })}
          placeholder="Describe the edge case (e.g. What happens if payment webhook fails mid-checkout?)..."
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-teal-500 text-navy-950 font-bold text-xs"
        >
          Add Scenario
        </button>
      </form>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && scenarios.length === 0 && (
        <EmptyState title="No edge-case scenarios yet" />
      )}
      {!loading && !error && scenarios.length > 0 && (
        <div className="grid md:grid-cols-2 gap-4">
          {scenarios.map((sc) => (
            <div key={sc.id} className="rounded-xl bg-white border border-slate-200 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase text-teal-600">
                  {sc.edge_case_category}
                </span>
                <StatusBadge value={sc.risk_level} />
              </div>
              <h3 className="text-sm font-bold text-navy-900">{sc.title}</h3>
              <p className="text-xs text-navy-700/80">{sc.scenario_prompt}</p>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
