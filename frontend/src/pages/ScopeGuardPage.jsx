import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { scopeService } from '../services/briefService';
import { formatCurrency } from '../utils/formatters';

export default function ScopeGuardPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [approved, setApproved] = useState([]);
  const [changes, setChanges] = useState([]);
  const [scopeTitle, setScopeTitle] = useState('');
  const [changeForm, setChangeForm] = useState({
    change_title: '',
    description: '',
    impact_hours: '0',
    impact_cost: '0',
    impact_timeline_days: '0',
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const [appRes, chgRes] = await Promise.all([
        scopeService.listApproved(projectId),
        scopeService.listChanges(projectId),
      ]);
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

  const handleAddChange = async (e) => {
    e.preventDefault();
    if (changeForm.change_title.trim().length < 2) return;
    await scopeService.createChange(projectId, {
      ...changeForm,
      impact_hours: Number(changeForm.impact_hours) || 0,
      impact_cost: Number(changeForm.impact_cost) || 0,
      impact_timeline_days: Number(changeForm.impact_timeline_days) || 0,
    });
    addToast('Scope change logged.');
    setChangeForm({
      change_title: '',
      description: '',
      impact_hours: '0',
      impact_cost: '0',
      impact_timeline_days: '0',
    });
    load();
  };

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">ScopeGuard</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Protect baseline deliverables and quantify cost/timeline impact of incoming scope changes.
      </p>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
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

          <Card title="Scope Change Requests">
            <form onSubmit={handleAddChange} className="space-y-2.5 mb-4">
              <input
                required
                value={changeForm.change_title}
                onChange={(e) => setChangeForm({ ...changeForm, change_title: e.target.value })}
                placeholder="Change request title..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-3 gap-2">
                <input
                  type="number"
                  value={changeForm.impact_hours}
                  onChange={(e) => setChangeForm({ ...changeForm, impact_hours: e.target.value })}
                  placeholder="+Hours"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  value={changeForm.impact_cost}
                  onChange={(e) => setChangeForm({ ...changeForm, impact_cost: e.target.value })}
                  placeholder="+Cost ($)"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  value={changeForm.impact_timeline_days}
                  onChange={(e) =>
                    setChangeForm({ ...changeForm, impact_timeline_days: e.target.value })
                  }
                  placeholder="+Days"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <Button type="submit">Log Scope Change</Button>
            </form>
            <div className="space-y-2">
              {changes.map((chg) => (
                <div key={chg.id} className="rounded-lg bg-cream-50 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-navy-900 text-sm">{chg.change_title}</span>
                    <StatusBadge value={chg.status} />
                  </div>
                  <p className="text-navy-700/80">
                    Impact: +{chg.impact_hours}h | +{formatCurrency(chg.impact_cost)} | +
                    {chg.impact_timeline_days} days
                  </p>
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
