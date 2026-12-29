import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { scopeApi } from '../api/endpoints';
import Layout from '../components/Layout';
import StatusBadge from '../components/ui/StatusBadge';
import { ErrorState, LoadingState } from '../components/ui/States';

export default function ScopeGuardPage() {
  const { projectId } = useParams();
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
        scopeApi.listApproved(projectId),
        scopeApi.listChanges(projectId),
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
    await scopeApi.createApproved(projectId, { scope_title: scopeTitle });
    setScopeTitle('');
    load();
  };

  const handleAddChange = async (e) => {
    e.preventDefault();
    await scopeApi.createChange(projectId, {
      ...changeForm,
      impact_hours: Number(changeForm.impact_hours) || 0,
      impact_cost: Number(changeForm.impact_cost) || 0,
      impact_timeline_days: Number(changeForm.impact_timeline_days) || 0,
    });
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
    <Layout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">ScopeGuard Dashboard</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Protect baseline deliverables and quantify cost/timeline impact of incoming scope changes.
      </p>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="rounded-2xl bg-white border border-slate-200 p-5 space-y-4">
            <h2 className="text-base font-bold text-navy-900">Approved Scope Baseline</h2>
            <form onSubmit={handleAddScope} className="flex gap-2">
              <input
                required
                value={scopeTitle}
                onChange={(e) => setScopeTitle(e.target.value)}
                placeholder="Add baseline deliverable..."
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-navy-900 text-white text-xs font-semibold"
              >
                Lock
              </button>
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
          </div>

          <div className="rounded-2xl bg-white border border-slate-200 p-5 space-y-4">
            <h2 className="text-base font-bold text-navy-900">Scope Change Requests</h2>
            <form onSubmit={handleAddChange} className="space-y-2.5">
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
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-teal-500 text-navy-950 text-xs font-bold"
              >
                Log Scope Change
              </button>
            </form>
            <div className="space-y-2">
              {changes.map((chg) => (
                <div key={chg.id} className="rounded-lg bg-cream-50 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-navy-900 text-sm">{chg.change_title}</span>
                    <StatusBadge value={chg.status} />
                  </div>
                  <p className="text-navy-700/80">
                    Impact: +{chg.impact_hours}h | +${chg.impact_cost} | +{chg.impact_timeline_days}{' '}
                    days
                  </p>
                </div>
              ))}
              {changes.length === 0 && (
                <p className="text-xs text-slate-400">No scope changes logged.</p>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
