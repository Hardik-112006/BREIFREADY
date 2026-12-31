import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Lock } from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage } from '../services/analysisService';
import { scopeService } from '../services/briefService';
import { projectService } from '../services/projectService';
import { formatCurrency } from '../utils/formatters';

const EMPTY_CHANGE = {
  change_title: '',
  description: '',
  impact_hours: '0',
  impact_cost: '0',
  impact_timeline_days: '0',
};
const IMPACT_FIELDS = [
  ['impact_hours', 'Extra hours'],
  ['impact_cost', 'Extra cost'],
  ['impact_timeline_days', 'Extra days'],
];

export default function ScopeGuardPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [project, setProject] = useState(null);
  const [requestId, setRequestId] = useState(null); // the client's request that is being estimated
  const [approved, setApproved] = useState([]);
  const [changes, setChanges] = useState([]);
  const [scopeTitle, setScopeTitle] = useState('');
  const [changeForm, setChangeForm] = useState(EMPTY_CHANGE);
  const [analyzing, setAnalyzing] = useState(false);
  const [verdict, setVerdict] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const [appRes, chgRes, projectRes] = await Promise.all([
        scopeService.listApproved(projectId),
        scopeService.listChanges(projectId),
        projectService.get(projectId),
      ]);
      setProject(projectRes.data);
      setApproved(appRes.data);
      setChanges(chgRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load ScopeGuard data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleAddScope = async (e) => {
    e.preventDefault();
    if (scopeTitle.trim().length < 2) return;
    await scopeService.createApproved(projectId, { scope_title: scopeTitle });
    addToast('Baseline scope item locked.');
    setScopeTitle('');
    load();
  };

  const resetForm = () => {
    setVerdict(null);
    setRequestId(null);
    setChangeForm(EMPTY_CHANGE);
  };

  const handleAddChange = async (e) => {
    e.preventDefault();
    if (changeForm.change_title.trim().length < 2) return;
    const impact = {
      impact_hours: Number(changeForm.impact_hours) || 0,
      impact_cost: Number(changeForm.impact_cost) || 0,
      impact_timeline_days: Math.round(Number(changeForm.impact_timeline_days) || 0),
    };
    try {
      if (requestId) await scopeService.updateChange(projectId, requestId, { ...impact, status: 'pending' });
      else await scopeService.createChange(projectId, { ...changeForm, ...impact });
      addToast('Estimate sent. Your client can approve or decline it on their page.');
      resetForm();
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not send the estimate. Try again.'), 'error');
    }
  };

  const startEstimate = (change) => {
    setVerdict(null);
    setRequestId(change.id);
    setChangeForm({ ...EMPTY_CHANGE, change_title: change.change_title, description: change.description || '' });
  };

  const handleAnalyze = async () => {
    setAnalyzing(true);
    try {
      const { data } = await analysisService.analyzeScope(projectId, {
        change_description: (requestId && changeForm.description) || changeForm.change_title,
      });
      setVerdict(data);
      setChangeForm((prev) => ({
        ...prev,
        description: requestId ? prev.description : data.impact_notes,
        impact_hours: String(data.impact_hours),
        impact_cost: String(data.impact_cost),
        impact_timeline_days: String(data.impact_timeline_days),
      }));
    } catch (err) {
      addToast(errorMessage(err, 'Could not analyze the change. Try again.'), 'error');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDecision = async (changeId, status) => {
    try {
      await scopeService.updateChange(projectId, changeId, { status });
      addToast(`Change ${status}.`);
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not save the decision.'), 'error');
    }
  };

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">ScopeGuard</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Protect baseline deliverables and quantify cost/timeline impact of incoming scope changes.
      </p>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && project && !project.build_unlocked && (
        <Card className="border-amber-300 bg-amber-50">
          <div className="flex items-start gap-3">
            <Lock className="h-5 w-5 text-amber-700 shrink-0 mt-0.5" />
            <div>
              <h2 className="text-base font-bold text-navy-900">Stage 04 – ScopeGuard is Locked</h2>
              <p className="text-sm text-navy-800 mt-1">
                ScopeGuard unlocks only after the client explicitly approves the final brief.
              </p>
            </div>
          </div>
        </Card>
      )}
      {!loading && !error && project?.build_unlocked && (
        <div className="grid lg:grid-cols-2 gap-6">
          <Card title="Approved Scope Baseline">
            <form onSubmit={handleAddScope} className="flex gap-2 mb-4">
              <input
                required
                value={scopeTitle}
                onChange={(e) => setScopeTitle(e.target.value)}
                placeholder="Add baseline deliverable..."
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <Button type="submit" variant="secondary">
                Lock
              </Button>
            </form>
            <div className="space-y-2">
              {approved.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between rounded-lg bg-cream-50 px-3 py-2 text-sm"
                >
                  <span className="font-medium text-navy-900">{item.scope_title}</span>
                  <StatusBadge value={item.status} />
                </div>
              ))}
              {approved.length === 0 && (
                <p className="text-xs text-slate-400">No baseline scope items locked yet.</p>
              )}
            </div>
          </Card>

          <Card title="Scope Change Requests" subtitle="Your client asks on their page. You send the estimate, and they decide.">
            <form onSubmit={handleAddChange} className="space-y-2.5 mb-4">
              <input
                required
                readOnly={Boolean(requestId)}
                aria-label="Change"
                maxLength={250}
                value={changeForm.change_title}
                onChange={(e) => setChangeForm({ ...changeForm, change_title: e.target.value })}
                placeholder="Describe the change the client wants..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-3 gap-2">
                {IMPACT_FIELDS.map(([name, label]) => (
                  <label key={name} className="block text-xs font-semibold text-navy-900">
                    {label}
                    <input
                      type="number"
                      min={0}
                      step={name === 'impact_timeline_days' ? 1 : 'any'}
                      value={changeForm[name]}
                      onChange={(e) => setChangeForm({ ...changeForm, [name]: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
                    />
                  </label>
                ))}
              </div>
              {verdict && (
                <p className="text-xs text-navy-800 bg-cream-100 rounded-lg px-3 py-2">
                  <strong>{verdict.is_out_of_scope ? 'New work.' : 'Already covered.'}</strong>{' '}
                  {verdict.impact_notes}
                </p>
              )}
              <div className="flex flex-wrap gap-2">
                <Button
                  variant="outline"
                  onClick={handleAnalyze}
                  disabled={analyzing || changeForm.change_title.trim().length < 3}
                >
                  {analyzing ? 'Checking...' : 'Check impact'}
                </Button>
                <Button type="submit" disabled={changeForm.change_title.trim().length < 2}>
                  Send estimate to client
                </Button>
                {requestId && (
                  <Button variant="outline" onClick={resetForm}>
                    Cancel
                  </Button>
                )}
              </div>
            </form>
            <div className="space-y-2">
              {changes.map((chg) => (
                <div key={chg.id} className="rounded-lg bg-cream-50 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-navy-900 text-sm">{chg.change_title}</span>
                    <StatusBadge value={chg.status} />
                  </div>
                  {chg.requested_by && <p className="text-navy-700">Asked by {chg.requested_by}</p>}
                  {chg.status === 'requested' ? (
                    <>
                      {chg.description && chg.description !== chg.change_title && (
                        <p className="text-navy-800 whitespace-pre-wrap break-words">{chg.description}</p>
                      )}
                      <div className="flex gap-3 pt-1 font-semibold">
                        <button type="button" className="text-teal-700" onClick={() => startEstimate(chg)}>
                          Estimate this
                        </button>
                        <button type="button" className="text-rose-700" onClick={() => handleDecision(chg.id, 'rejected')}>
                          Decline
                        </button>
                      </div>
                    </>
                  ) : (
                    <p className="text-navy-700">
                      Impact: +{chg.impact_hours}h | +{formatCurrency(chg.impact_cost)} | +
                      {chg.impact_timeline_days} days
                    </p>
                  )}
                  {chg.status === 'pending' && (
                    <p className="text-navy-800">
                      Waiting for the client.{' '}
                      {!project?.client_linked && (
                        <button type="button" className="font-semibold text-teal-700" onClick={() => handleDecision(chg.id, 'approved')}>
                          Record their approval
                        </button>
                      )}{' '}
                      <button type="button" className="font-semibold text-rose-700" onClick={() => handleDecision(chg.id, 'rejected')}>
                        Withdraw
                      </button>
                    </p>
                  )}
                </div>
              ))}
              {changes.length === 0 && (
                <p className="text-xs text-slate-400">No scope changes logged.</p>
              )}
            </div>
          </Card>
        </div>
      )}
    </AppLayout>
  );
}
