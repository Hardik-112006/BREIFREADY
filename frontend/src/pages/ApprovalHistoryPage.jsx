import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { approvalService, briefService } from '../services/briefService';
import { errorMessage } from '../services/analysisService';
import { formatDate } from '../utils/formatters';

const SOURCES = {
  client_account: 'Decided by the client, signed in',
  client_link: 'Decided through the private client link',
  recorded_by_freelancer: 'Recorded by the freelancer',
};

export default function ApprovalHistoryPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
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
        briefService.list(projectId),
        approvalService.listApprovals(projectId),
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
    try {
      await approvalService.createApproval(projectId, {
        ...form,
        brief_version_id: Number(form.brief_version_id),
      });
    } catch (err) {
      addToast(errorMessage(err, 'Could not record the decision. Try again.'), 'error');
      return;
    }
    addToast('Approval decision recorded.');
    setForm((prev) => ({ ...prev, approver_name: '', comments: '' }));
    load();
  };

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">Approval History</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Record formal client sign-off and inspect brief version approval history.
      </p>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="space-y-6">
          <Card title="Record a decision made elsewhere"
            subtitle="Use this for a call or email. Clients normally decide on their own page.">
            <form onSubmit={handleSubmit} className="space-y-3">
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
              <Button type="submit" variant="accent" disabled={briefs.length === 0}>
                Record Decision
              </Button>
            </form>
          </Card>

          <Card title="Approval Audit Log">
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
                      <p className="text-[11px] text-slate-400 mt-1">{formatDate(rec.created_at)} · {SOURCES[rec.source] || SOURCES.recorded_by_freelancer}</p>
                    </div>
                    <StatusBadge value={rec.decision} />
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </AppLayout>
  );
}
