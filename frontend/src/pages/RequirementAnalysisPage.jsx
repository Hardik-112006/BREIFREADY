import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { AlertTriangle, Gauge, ListChecks, Plus, Quote } from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import TraceabilityGraph from '../flow/TraceabilityGraph';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage, sourceMessage } from '../services/analysisService';
import { feasibilityService } from '../services/briefService';
import { projectService } from '../services/projectService';
import { evidenceService, requirementService } from '../services/requirementService';
import { formatCurrency } from '../utils/formatters';

const CATEGORIES = [
  { key: 'confirmed', title: 'Confirmed Requirements', accent: 'border-teal-500' },
  { key: 'unclear', title: 'Unclear Requirements', accent: 'border-amber-400' },
  { key: 'missing', title: 'Missing Requirements', accent: 'border-rose-400' },
];

const TABS = [
  { key: 'requirements', label: 'Requirements', icon: ListChecks },
  { key: 'evidence', label: 'Evidence Viewer', icon: Quote },
  { key: 'reality', label: 'RealityCheck', icon: Gauge },
];

export default function RequirementAnalysisPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [activeTab, setActiveTab] = useState('requirements');
  const [project, setProject] = useState(null);
  const [requirements, setRequirements] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [feasibility, setFeasibility] = useState([]);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');
  const [newReq, setNewReq] = useState({ title: '', category: 'confirmed', priority: 'medium' });
  const [newEv, setNewEv] = useState({ requirement_id: '', quote_text: '', vague_terms: '' });
  const [feasForm, setFeasForm] = useState({
    client_budget: '',
    estimated_budget: '',
    client_timeline_weeks: '',
    estimated_weeks: '',
    feasibility_score: '75',
    risk_summary: '',
  });

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [projRes, reqRes, evRes, feasRes] = await Promise.all([
        projectService.get(projectId),
        requirementService.list(projectId),
        evidenceService.list(projectId),
        feasibilityService.list(projectId),
      ]);
      setProject(projRes.data);
      setRequirements(reqRes.data);
      setEvidence(evRes.data);
      setFeasibility(feasRes.data);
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
    try {
      await requirementService.create(projectId, newReq);
      addToast('Requirement added.');
      setNewReq({ title: '', category: 'confirmed', priority: 'medium' });
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not add requirement.'), 'error');
    }
  };

  const handleAddEv = async (e) => {
    e.preventDefault();
    if (newEv.quote_text.trim().length < 2) return;
    try {
      await evidenceService.create(projectId, {
        requirement_id: newEv.requirement_id ? Number(newEv.requirement_id) : null,
        quote_text: newEv.quote_text,
        vague_terms: newEv.vague_terms || null,
      });
      addToast('Evidence added.');
      setNewEv({ requirement_id: '', quote_text: '', vague_terms: '' });
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not add evidence.'), 'error');
    }
  };

  const handleAddFeasibility = async (e) => {
    e.preventDefault();
    await feasibilityService.create(projectId, {
      client_budget: feasForm.client_budget ? Number(feasForm.client_budget) : null,
      estimated_budget: feasForm.estimated_budget ? Number(feasForm.estimated_budget) : null,
      client_timeline_weeks: feasForm.client_timeline_weeks
        ? Number(feasForm.client_timeline_weeks)
        : null,
      estimated_weeks: feasForm.estimated_weeks ? Number(feasForm.estimated_weeks) : null,
      feasibility_score: Number(feasForm.feasibility_score) || 0,
      risk_summary: feasForm.risk_summary || null,
    });
    addToast('RealityCheck assessment saved.');
    load();
  };

  const reqMap = Object.fromEntries(requirements.map((r) => [r.id, r]));

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">
            Stage 01 – Requirement Analysis
          </h1>
          <p className="text-sm text-navy-700/70">
            Confirmed, Unclear, and Missing requirements backed by Evidence Viewer and RealityCheck.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {TABS.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              type="button"
              onClick={() => setActiveTab(key)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold border transition ${
                activeTab === key
                  ? 'bg-navy-900 text-white border-navy-900'
                  : 'bg-white text-navy-900 border-slate-300 hover:border-teal-400'
              }`}
            >
              <Icon className="h-3.5 w-3.5" /> {label}
            </button>
          ))}
        </div>
      </div>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && project?.summary && (
        <Card
          className="mb-6"
          title="Received Client Brief (Read-only Source Evidence)"
          subtitle="Original project brief submitted by the client."
          action={
            <Button
              variant="accent"
              size="sm"
              disabled={analyzing}
              onClick={async () => {
                setAnalyzing(true);
                try {
                  const { data } = await analysisService.analyze(projectId);
                  addToast(sourceMessage(data), 'info');
                  load();
                } catch (err) {
                  addToast(errorMessage(err, 'Could not run requirement analysis.'), 'error');
                } finally {
                  setAnalyzing(false);
                }
              }}
            >
              {analyzing ? 'Analyzing...' : 'Analyze Brief'}
            </Button>
          }
        >
          <p className="text-sm text-navy-900 whitespace-pre-wrap">{project.summary}</p>
        </Card>
      )}
      {!loading && !error && activeTab === 'requirements' && (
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

      {!loading && !error && activeTab === 'evidence' && (
        <div className="space-y-6">
          <Card title="Attach Client Evidence Quote">
            <form onSubmit={handleAddEv} className="grid md:grid-cols-4 gap-3">
              <select
                value={newEv.requirement_id}
                onChange={(e) => setNewEv({ ...newEv, requirement_id: e.target.value })}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Link requirement (optional)</option>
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
                placeholder="Exact client quote..."
                className="md:col-span-2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <Button type="submit">
                <Quote className="h-3.5 w-3.5" /> Add Quote
              </Button>
            </form>
          </Card>

          {evidence.length === 0 ? (
            <Card>
              <p className="text-sm text-navy-700/70">No evidence quotations recorded yet.</p>
            </Card>
          ) : (
            <div className="space-y-3">
              {evidence.map((ev) => {
                const linkedReq = ev.requirement_id ? reqMap[ev.requirement_id] : null;
                return (
                  <Card key={ev.id}>
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <span className="text-xs font-semibold text-teal-700">
                        {ev.source_reference || 'Client Request'}
                      </span>
                      <div className="flex items-center gap-2">
                        {ev.has_contradiction && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold bg-rose-100 text-rose-800">
                            <AlertTriangle className="h-3 w-3" /> Contradiction
                          </span>
                        )}
                        <StatusBadge value={ev.status} />
                      </div>
                    </div>
                    <blockquote className="text-sm italic text-navy-900 bg-cream-50 border-l-4 border-teal-500 p-3 rounded-r-lg">
                      &ldquo;{ev.quote_text}&rdquo;
                    </blockquote>
                    <p className="mt-2 text-xs text-navy-700/80">
                      Linked Requirement: <strong>{linkedReq ? linkedReq.title : 'Unlinked'}</strong>
                    </p>
                  </Card>
                );
              })}
            </div>
          )}
        </div>
      )}

      {!loading && !error && activeTab === 'reality' && (
        <div className="space-y-6">
          <Card title="RealityCheck Feasibility Assessment">
            <form onSubmit={handleAddFeasibility} className="space-y-3">
              <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
                <input
                  type="number"
                  value={feasForm.client_budget}
                  onChange={(e) => setFeasForm({ ...feasForm, client_budget: e.target.value })}
                  placeholder="Client Budget ($)"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  value={feasForm.estimated_budget}
                  onChange={(e) => setFeasForm({ ...feasForm, estimated_budget: e.target.value })}
                  placeholder="Est. Budget ($)"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  value={feasForm.client_timeline_weeks}
                  onChange={(e) =>
                    setFeasForm({ ...feasForm, client_timeline_weeks: e.target.value })
                  }
                  placeholder="Client Weeks"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  value={feasForm.estimated_weeks}
                  onChange={(e) => setFeasForm({ ...feasForm, estimated_weeks: e.target.value })}
                  placeholder="Est. Weeks"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={feasForm.feasibility_score}
                  onChange={(e) => setFeasForm({ ...feasForm, feasibility_score: e.target.value })}
                  placeholder="Score (0-100)"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <textarea
                rows={2}
                value={feasForm.risk_summary}
                onChange={(e) => setFeasForm({ ...feasForm, risk_summary: e.target.value })}
                placeholder="Risk summary and advisory recommendations..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <Button type="submit">Save Assessment</Button>
            </form>
          </Card>

          {feasibility.map((item) => (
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
              {item.risk_summary && <p className="text-sm text-navy-800 mt-3">{item.risk_summary}</p>}
            </Card>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
