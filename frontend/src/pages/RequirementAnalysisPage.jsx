import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Plus, Quote } from 'lucide-react';
import { evidenceApi, projectsApi, requirementsApi } from '../api/endpoints';
import Layout from '../components/Layout';
import TraceabilityGraph from '../components/TraceabilityGraph';
import StatusBadge from '../components/ui/StatusBadge';
import { ErrorState, LoadingState } from '../components/ui/States';

const CATEGORIES = [
  { key: 'confirmed', title: 'Confirmed Requirements', accent: 'border-teal-500' },
  { key: 'unclear', title: 'Unclear Requirements', accent: 'border-amber-400' },
  { key: 'missing', title: 'Missing Requirements', accent: 'border-rose-400' },
];

export default function RequirementAnalysisPage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [requirements, setRequirements] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [newReq, setNewReq] = useState({ title: '', category: 'confirmed', priority: 'medium' });
  const [newEv, setNewEv] = useState({ requirement_id: '', quote_text: '', vague_terms: '' });

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [projRes, reqRes, evRes] = await Promise.all([
        projectsApi.get(projectId),
        requirementsApi.list(projectId),
        evidenceApi.list(projectId),
      ]);
      setProject(projRes.data);
      setRequirements(reqRes.data);
      setEvidence(evRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load requirement analysis.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleAddReq = async (e) => {
    e.preventDefault();
    await requirementsApi.create(projectId, newReq);
    setNewReq({ title: '', category: 'confirmed', priority: 'medium' });
    load();
  };

  const handleAddEv = async (e) => {
    e.preventDefault();
    await evidenceApi.create(projectId, {
      requirement_id: newEv.requirement_id ? Number(newEv.requirement_id) : null,
      quote_text: newEv.quote_text,
      vague_terms: newEv.vague_terms || null,
    });
    setNewEv({ requirement_id: '', quote_text: '', vague_terms: '' });
    load();
  };

  return (
    <Layout>
      <div className="mb-6">
        <h1 className="text-2xl font-extrabold text-navy-900">
          Requirement Analysis & Evidence Traceability
        </h1>
        <p className="text-sm text-navy-700/70">
          Confirmed, Unclear, and Missing requirements backed by exact client quotations.
        </p>
      </div>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="space-y-8">
          <TraceabilityGraph
            projectTitle={project?.title}
            requirements={requirements}
            evidence={evidence}
          />

          <div className="grid lg:grid-cols-3 gap-5">
            {CATEGORIES.map((cat) => {
              const items = requirements.filter((r) => r.category === cat.key);
              return (
                <div
                  key={cat.key}
                  className={`rounded-2xl bg-white border border-slate-200 border-t-4 ${cat.accent} p-4`}
                >
                  <div className="flex items-center justify-between mb-3">
                    <h2 className="text-sm font-bold text-navy-900">{cat.title}</h2>
                    <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-slate-100">
                      {items.length}
                    </span>
                  </div>
                  <div className="space-y-2.5">
                    {items.length === 0 ? (
                      <p className="text-xs text-slate-400 py-4 text-center">No items yet</p>
                    ) : (
                      items.map((req) => (
                        <div
                          key={req.id}
                          className="rounded-xl bg-cream-50 border border-slate-200 p-3"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-sm font-semibold text-navy-900">{req.title}</p>
                            <StatusBadge value={req.priority} />
                          </div>
                          {req.description && (
                            <p className="text-xs text-navy-700/70 mt-1">{req.description}</p>
                          )}
                        </div>
                      ))
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <form
              onSubmit={handleAddReq}
              className="rounded-2xl bg-white border border-slate-200 p-5 space-y-3"
            >
              <h3 className="text-sm font-bold text-navy-900">Add Requirement</h3>
              <input
                required
                value={newReq.title}
                onChange={(e) => setNewReq({ ...newReq, title: e.target.value })}
                placeholder="Requirement title..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-2 gap-3">
                <select
                  value={newReq.category}
                  onChange={(e) => setNewReq({ ...newReq, category: e.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="confirmed">Confirmed</option>
                  <option value="unclear">Unclear</option>
                  <option value="missing">Missing</option>
                </select>
                <select
                  value={newReq.priority}
                  onChange={(e) => setNewReq({ ...newReq, priority: e.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-teal-500 text-navy-950 font-bold text-xs"
              >
                <Plus className="h-3.5 w-3.5" /> Add Requirement
              </button>
            </form>

            <form
              onSubmit={handleAddEv}
              className="rounded-2xl bg-white border border-slate-200 p-5 space-y-3"
            >
              <h3 className="text-sm font-bold text-navy-900">Attach Evidence Quotation</h3>
              <select
                value={newEv.requirement_id}
                onChange={(e) => setNewEv({ ...newEv, requirement_id: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Link to requirement (optional)</option>
                {requirements.map((r) => (
                  <option key={r.id} value={r.id}>
                    #{r.id} — {r.title}
                  </option>
                ))}
              </select>
              <input
                required
                value={newEv.quote_text}
                onChange={(e) => setNewEv({ ...newEv, quote_text: e.target.value })}
                placeholder="Exact client quotation..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                value={newEv.vague_terms}
                onChange={(e) => setNewEv({ ...newEv, vague_terms: e.target.value })}
                placeholder="Flagged vague words (optional)"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-navy-900 text-white font-semibold text-xs"
              >
                <Quote className="h-3.5 w-3.5" /> Save Evidence
              </button>
            </form>
          </div>

          <div className="rounded-2xl bg-white border border-slate-200 p-5">
            <h3 className="text-sm font-bold text-navy-900 mb-3">Evidence & Quotations</h3>
            {evidence.length === 0 ? (
              <p className="text-xs text-slate-400">No evidence quotations recorded yet.</p>
            ) : (
              <div className="space-y-2.5">
                {evidence.map((ev) => (
                  <div
                    key={ev.id}
                    className="rounded-xl bg-cream-50 border border-slate-200 p-3 flex flex-col gap-1"
                  >
                    <p className="text-sm italic text-navy-900">&ldquo;{ev.quote_text}&rdquo;</p>
                    <div className="flex flex-wrap gap-3 text-xs text-navy-700/70">
                      {ev.requirement_id && <span>Req #{ev.requirement_id}</span>}
                      {ev.vague_terms && <span>Vague terms: {ev.vague_terms}</span>}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
