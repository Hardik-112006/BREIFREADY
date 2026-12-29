import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Plus, Quote } from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import TraceabilityGraph from '../flow/TraceabilityGraph';
import AppLayout from '../layouts/AppLayout';
import { projectService } from '../services/projectService';
import { evidenceService, requirementService } from '../services/requirementService';

const CATEGORIES = [
  { key: 'confirmed', title: 'Confirmed Requirements', accent: 'border-teal-500' },
  { key: 'unclear', title: 'Unclear Requirements', accent: 'border-amber-400' },
  { key: 'missing', title: 'Missing Requirements', accent: 'border-rose-400' },
];

export default function RequirementAnalysisPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [project, setProject] = useState(null);
  const [requirements, setRequirements] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [newReq, setNewReq] = useState({ title: '', category: 'confirmed', priority: 'medium' });

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [projRes, reqRes, evRes] = await Promise.all([
        projectService.get(projectId),
        requirementService.list(projectId),
        evidenceService.list(projectId),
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
    if (newReq.title.trim().length < 2) return;
    await requirementService.create(projectId, newReq);
    addToast('Requirement added.');
    setNewReq({ title: '', category: 'confirmed', priority: 'medium' });
    load();
  };

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Requirement Analysis</h1>
          <p className="text-sm text-navy-700/70">
            Confirmed, Unclear, and Missing requirements with React Flow traceability.
          </p>
        </div>
        <Link
          to={`/projects/${projectId}/evidence`}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-300 bg-white text-xs font-bold text-navy-900 hover:bg-cream-50"
        >
          <Quote className="h-3.5 w-3.5 text-teal-600" /> Open Evidence Viewer
        </Link>
      </div>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="space-y-6">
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

          <Card title="Add Requirement">
            <form onSubmit={handleAddReq} className="grid md:grid-cols-4 gap-3">
              <input
                required
                value={newReq.title}
                onChange={(e) => setNewReq({ ...newReq, title: e.target.value })}
                placeholder="Requirement title..."
                className="md:col-span-2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                value={newReq.category}
                onChange={(e) => setNewReq({ ...newReq, category: e.target.value })}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="confirmed">Confirmed</option>
                <option value="unclear">Unclear</option>
                <option value="missing">Missing</option>
              </select>
              <Button type="submit">
                <Plus className="h-3.5 w-3.5" /> Add
              </Button>
            </form>
          </Card>
        </div>
      )}
    </AppLayout>
  );
}
