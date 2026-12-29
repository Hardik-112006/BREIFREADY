import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage, sourceMessage } from '../services/analysisService';
import { feasibilityService } from '../services/briefService';
import { formatCurrency } from '../utils/formatters';

export default function RealityCheckPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [items, setItems] = useState([]);
  const [form, setForm] = useState({
    client_budget: '',
    estimated_budget: '',
    client_timeline_weeks: '',
    estimated_weeks: '',
    feasibility_score: '75',
    risk_summary: '',
  });
  const [generating, setGenerating] = useState(false);
  const [estimate, setEstimate] = useState(null);
  const [inputs, setInputs] = useState({ client_budget: '', client_timeline_weeks: '', hourly_rate: '' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    feasibilityService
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
    await feasibilityService.create(projectId, {
      client_budget: form.client_budget ? Number(form.client_budget) : null,
      estimated_budget: form.estimated_budget ? Number(form.estimated_budget) : null,
      client_timeline_weeks: form.client_timeline_weeks
        ? Number(form.client_timeline_weeks)
        : null,
      estimated_weeks: form.estimated_weeks ? Number(form.estimated_weeks) : null,
      feasibility_score: Number(form.feasibility_score) || 0,
      risk_summary: form.risk_summary || null,
    });
    addToast('Feasibility assessment saved.');
    load();
  };

  const handleEstimate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const values = Object.fromEntries(
        Object.entries(inputs).map(([key, value]) => [key, value === '' ? null : Number(value)])
      );
      const { data } = await analysisService.realityCheck(projectId, values);
      setEstimate(data);
      addToast(sourceMessage(data), 'info');
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not run the check. Try again.'), 'error');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">RealityCheck Feasibility</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Compare client budget and timeline expectations against realistic delivery estimates.
      </p>

      <Card
        className="mb-6"
        title="Run RealityCheck"
        subtitle="Leave a field empty to use the discovery answers and your default rate."
      >
        <form onSubmit={handleEstimate} className="grid sm:grid-cols-4 gap-3 items-end">
          {[
            ['client_budget', 'Client budget', 1],
            ['client_timeline_weeks', 'Weeks available', 0],
            ['hourly_rate', 'Your hourly rate', 1],
          ].map(([key, label, min]) => (
            <label key={key} className="text-xs font-semibold text-navy-900">
              {label}
              <input
                type="number"
                min={min}
                value={inputs[key]}
                onChange={(e) => setInputs({ ...inputs, [key]: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
              />
            </label>
          ))}
          <Button type="submit" disabled={generating}>
            {generating ? 'Checking...' : 'Check feasibility'}
          </Button>
        </form>
        {estimate && (
          <table className="mt-4 w-full max-w-md text-sm">
            <caption className="text-left text-xs text-navy-700 mb-1">
              Effort at {formatCurrency(estimate.hourly_rate)} per hour. Advisory, not a quote.
            </caption>
            <tbody className="divide-y divide-slate-100">
              {estimate.breakdown.map((row) => (
                <tr key={row.item}>
                  <td className="py-1.5 text-navy-800">{row.item}</td>
                  <td className="py-1.5 text-right tabular-nums">{row.hours} h</td>
                </tr>
              ))}
              <tr className="font-bold text-navy-900">
                <td className="py-1.5">Total</td>
                <td className="py-1.5 text-right tabular-nums">{estimate.estimated_hours} h</td>
              </tr>
            </tbody>
          </table>
        )}
      </Card>

      <Card className="mb-6" title="Record your own assessment">
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <input
              type="number"
              value={form.client_budget}
              onChange={(e) => setForm({ ...form, client_budget: e.target.value })}
              placeholder="Client budget"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="number"
              value={form.estimated_budget}
              onChange={(e) => setForm({ ...form, estimated_budget: e.target.value })}
              placeholder="Est. budget"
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
          <Button type="submit">Save Assessment</Button>
        </form>
      </Card>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && items.length === 0 && (
        <EmptyState title="No feasibility assessments yet" />
      )}
      {!loading && !error && items.length > 0 && (
        <div className="space-y-4">
          {items.map((item) => (
            <Card key={item.id}>
              <div className="flex items-center justify-between mb-3">
                <span className="text-lg font-extrabold text-navy-900">
                  Feasibility Score: {item.feasibility_score}%
                </span>
                <StatusBadge value={item.status} />
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs bg-cream-50 p-3 rounded-lg">
                <div>Client Budget: {formatCurrency(item.client_budget)}</div>
                <div>Estimated Budget: {formatCurrency(item.estimated_budget)}</div>
                <div>Client Timeline: {item.client_timeline_weeks ?? 'N/A'} wks</div>
                <div>Estimated Timeline: {item.estimated_weeks ?? 'N/A'} wks</div>
              </div>
              {item.risk_summary && (
                <p className="text-sm text-navy-800 mt-3">{item.risk_summary}</p>
              )}
              {item.recommendations && (
                <ul className="mt-2 list-disc pl-5 text-sm text-navy-800">
                  {item.recommendations.split('\n').map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
              )}
            </Card>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
