import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { approvalsApi, briefsApi } from '../api/endpoints';
import Layout from '../components/Layout';
import StatusBadge from '../components/ui/StatusBadge';
import { ErrorState, LoadingState } from '../components/ui/States';

export default function ApprovalHistoryPage() {
  const { projectId } = useParams();
  const [briefs, setBriefs] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [form, setForm] = useState({
    brief_version_id: '',
    approver_name: '',
    approver_role: 'client',
    decision: 'approved',
    comments: '',
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const [bRes, aRes] = await Promise.all([
        briefsApi.list(projectId),
        approvalsApi.listApprovals(projectId),
      ]);
      setBriefs(bRes.data);
      setApprovals(aRes.data);
      if (bRes.data.length > 0 && !form.brief_version_id) {
        setForm((prev) => ({ ...prev, brief_version_id: String(bRes.data[0].id) }));
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load approval history.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.brief_version_id) return;
    await approvalsApi.createApproval(projectId, {
      ...form,
      brief_version_id: Number(form.brief_version_id),
    });
    setForm((prev) => ({ ...prev, approver_name: '', comments: '' }));
    load();
  };

  return (
    <Layout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">
        Approval & Version History
      </h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Record formal client sign-off and inspect immutable brief approval history.
      </p>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="space-y-6">
          <form
            onSubmit={handleSubmit}
            className="rounded-2xl bg-white border border-slate-200 p-5 space-y-3"
          >
            <h2 className="text-sm font-bold text-navy-900">Record Approval Decision</h2>
            <div className="grid md:grid-cols-4 gap-3">
              <select
                required
                value={form.brief_version_id}
                onChange={(e) => setForm({ ...form, brief_version_id: e.target.value })}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Select Brief Version</option>
                {briefs.map((b) => (
                  <option key={b.id} value={b.id}>
                    v{b.version_number} — {b.title}
                  </option>
                ))}
              </select>
              <input
                required
                value={form.approver_name}
                onChange={(e) => setForm({ ...form, approver_name: e.target.value })}
                placeholder="Approver Name"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                value={form.approver_role}
                onChange={(e) => setForm({ ...form, approver_role: e.target.value })}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="client">Client</option>
                <option value="developer">Developer</option>
                <option value="agency">Agency</option>
              </select>
              <select
                value={form.decision}
                onChange={(e) => setForm({ ...form, decision: e.target.value })}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="approved">Approved</option>
                <option value="changes_requested">Changes Requested</option>
                <option value="rejected">Rejected</option>
              </select>
            </div>
            <input
              value={form.comments}
              onChange={(e) => setForm({ ...form, comments: e.target.value })}
              placeholder="Approval comments or sign-off notes..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={briefs.length === 0}
              className="px-4 py-2 rounded-lg bg-lime-400 text-navy-950 font-bold text-xs disabled:opacity-50"
            >
              Record Decision
            </button>
          </form>

          <div className="rounded-2xl bg-white border border-slate-200 p-5">
            <h2 className="text-sm font-bold text-navy-900 mb-3">Approval Audit Log</h2>
            {approvals.length === 0 ? (
              <p className="text-xs text-slate-400">No approval records yet.</p>
            ) : (
              <div className="space-y-2.5">
                {approvals.map((rec) => (
                  <div
                    key={rec.id}
                    className="rounded-xl bg-cream-50 border border-slate-200 p-3 flex items-center justify-between"
                  >
                    <div>
                      <p className="text-sm font-bold text-navy-900">
                        {rec.approver_name} ({rec.approver_role})
                      </p>
                      {rec.comments && (
                        <p className="text-xs text-navy-700/80 mt-0.5">{rec.comments}</p>
                      )}
                    </div>
                    <StatusBadge value={rec.decision} />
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
