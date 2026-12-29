import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import MutualUnderstandingGauge from '../components/MutualUnderstandingGauge';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import FormField from '../components/ui/FormField';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { approvalService, briefService } from '../services/briefService';
import { validateRequired } from '../utils/validators';

// Clearly identified mock comparison data used until a dedicated expectation-diff endpoint is implemented.
const MOCK_EXPECTATION_DIFFS = [
  {
    topic: 'Authentication & SSO',
    clientExpectation: 'Simple email login for customers',
    developerUnderstanding: 'Email/password + JWT with optional Google OAuth2 in Phase 2',
    status: 'confirmed',
  },
  {
    topic: 'Launch Performance Target',
    clientExpectation: '"Very fast" page loads under heavy traffic',
    developerUnderstanding: 'Sub-300ms API P95 up to 500 concurrent users',
    status: 'unclear',
  },
  {
    topic: 'Data Export & Audit Logs',
    clientExpectation: 'Not mentioned in initial email',
    developerUnderstanding: 'CSV export + immutable approval audit trail included',
    status: 'missing',
  },
];

export default function MutualUnderstandingPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [responses, setResponses] = useState([]);
  const [score, setScore] = useState(0);
  const [form, setForm] = useState({
    responder_name: '',
    response_summary: '',
    alignment_notes: '',
    understanding_rating: '85',
  });
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [respRes, briefRes] = await Promise.all([
        approvalService.listResponses(projectId),
        briefService.list(projectId),
      ]);
      setResponses(respRes.data);
      const latestBriefScore = briefRes.data[0]?.mutual_understanding_score;
      const latestClientScore = respRes.data[0]?.understanding_rating;
      setScore(latestClientScore ?? latestBriefScore ?? 78);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load mutual understanding data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const nextErrors = {
      responder_name: validateRequired(form.responder_name, 'Responder name', 2),
      response_summary: validateRequired(form.response_summary, 'Response summary', 3),
    };
    if (nextErrors.responder_name || nextErrors.response_summary) {
      setErrors(nextErrors);
      return;
    }
    setErrors({});
    try {
      await approvalService.createResponse(projectId, {
        responder_name: form.responder_name,
        response_summary: form.response_summary,
        alignment_notes: form.alignment_notes || null,
        understanding_rating: Number(form.understanding_rating) || 0,
      });
      addToast('Client alignment response recorded.');
      setForm({ responder_name: '', response_summary: '', alignment_notes: '', understanding_rating: '85' });
      load();
    } catch (err) {
      addToast(err.response?.data?.detail || 'Failed to record response.', 'error');
    }
  };

  return (
    <AppLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-extrabold text-navy-900">Mutual Understanding</h1>
        <p className="text-sm text-navy-700/70">
          Compare client and developer expectations and track alignment before sign-off.
        </p>
      </div>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="space-y-6">
          <MutualUnderstandingGauge score={score} />

          <Card
            title="Expectation Comparison"
            subtitle="Preview comparison matrix (mock placeholder until diff endpoint is added)"
          >
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs uppercase text-navy-700/70">
                    <th className="py-2 pr-4">Topic</th>
                    <th className="py-2 pr-4">Client Expectation</th>
                    <th className="py-2 pr-4">Developer Understanding</th>
                    <th className="py-2">Alignment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {MOCK_EXPECTATION_DIFFS.map((row) => (
                    <tr key={row.topic}>
                      <td className="py-3 pr-4 font-semibold text-navy-900">{row.topic}</td>
                      <td className="py-3 pr-4 text-navy-700">{row.clientExpectation}</td>
                      <td className="py-3 pr-4 text-navy-700">{row.developerUnderstanding}</td>
                      <td className="py-3">
                        <StatusBadge value={row.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <div className="grid lg:grid-cols-2 gap-6">
            <Card title="Record Client Review Response">
              <form onSubmit={handleSubmit} className="space-y-3">
                <FormField label="Responder Name" htmlFor="mu-name" error={errors.responder_name}>
                  <input
                    id="mu-name"
                    value={form.responder_name}
                    onChange={(e) => setForm({ ...form, responder_name: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="Client Stakeholder"
                  />
                </FormField>
                <FormField label="Response Summary" htmlFor="mu-sum" error={errors.response_summary}>
                  <textarea
                    id="mu-sum"
                    rows={3}
                    value={form.response_summary}
                    onChange={(e) => setForm({ ...form, response_summary: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="Summary of client alignment feedback..."
                  />
                </FormField>
                <FormField label="Understanding Rating (0–100)" htmlFor="mu-rating">
                  <input
                    id="mu-rating"
                    type="number"
                    min="0"
                    max="100"
                    value={form.understanding_rating}
                    onChange={(e) => setForm({ ...form, understanding_rating: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </FormField>
                <Button type="submit">Save Client Response</Button>
              </form>
            </Card>

            <Card title="Recorded Client Responses">
              {responses.length === 0 ? (
                <p className="text-xs text-slate-400">No client responses submitted yet.</p>
              ) : (
                <div className="space-y-3">
                  {responses.map((resp) => (
                    <div key={resp.id} className="rounded-xl bg-cream-50 border border-slate-200 p-3">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-bold text-navy-900">{resp.responder_name}</span>
                        <span className="text-xs font-bold text-teal-700">
                          {resp.understanding_rating ?? '—'}%
                        </span>
                      </div>
                      <p className="text-xs text-navy-700">{resp.response_summary}</p>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
