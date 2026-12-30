import React, { useState } from 'react';
import { Download } from 'lucide-react';
import { errorMessage } from '../../services/analysisService';
import { formatDate } from '../../utils/formatters';
import BriefView from '../BriefView';
import Button from '../ui/Button';
import Card from '../ui/Card';
import StatusBadge from '../ui/StatusBadge';

const LABELS = { approved: 'Approved', changes_requested: 'Changes requested', rejected: 'Rejected' };

export default function BriefDecision({ brief, defaultName, nameLocked, canDecide, onDecide, onDownload }) {
  const [name, setName] = useState(defaultName);
  const [comments, setComments] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const decide = async (decision) => {
    if (name.trim().length < 2) {
      setError('Enter your name first.');
      return;
    }
    if (decision === 'changes_requested' && !comments.trim()) {
      setError('Write what should change.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      await onDecide({ approver_name: name.trim(), decision, comments: comments.trim() || null });
      setComments('');
    } catch (err) {
      setError(errorMessage(err, 'Could not send your decision. Try again.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card
      title={`Project brief, version ${brief.version_number}`}
      subtitle="This is what will be built. Read it before you approve."
      action={<StatusBadge value={brief.status} />}
    >
      <div className="max-h-[32rem] overflow-y-auto rounded-xl border border-slate-200 p-4" tabIndex={0} role="region" aria-label="Brief text">
        <BriefView markdown={brief.content_markdown} />
      </div>
      <Button variant="outline" className="mt-3" onClick={onDownload}>
        <Download className="h-4 w-4" /> Download PDF
      </Button>

      {brief.decisions.length > 0 && (
        <ul className="mt-4 space-y-1 text-sm text-navy-800">
          {brief.decisions.map((d) => (
            <li key={`${d.at}-${d.decision}`}>
              <strong>{LABELS[d.decision]}</strong> by {d.name}, {formatDate(d.at)}
              {d.source === 'recorded_by_freelancer' && ' (recorded by the freelancer)'}
              {d.comments && <span className="block text-xs text-navy-700">{d.comments}</span>}
            </li>
          ))}
        </ul>
      )}

      {canDecide && brief.status !== 'approved' && (
        <div className="mt-5 pt-5 border-t border-slate-100 space-y-3">
          {!nameLocked && (
            <div>
              <label htmlFor="decision-name" className="block text-xs font-semibold text-navy-900 mb-1">
                Your name
              </label>
              <input
                id="decision-name"
                value={name}
                maxLength={150}
                onChange={(e) => setName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          )}
          <div>
            <label htmlFor="decision-comments" className="block text-xs font-semibold text-navy-900 mb-1">
              Comments (needed if you ask for changes)
            </label>
            <textarea
              id="decision-comments"
              rows={3}
              maxLength={4000}
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          {error && (
            <p role="alert" className="text-sm font-medium text-rose-700">
              {error}
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => decide('approved')}>
              Approve brief
            </Button>
            <Button variant="outline" disabled={busy} onClick={() => decide('changes_requested')}>
              Ask for changes
            </Button>
          </div>
          <p className="text-xs text-navy-700">
            Approving locks this scope. Anything new after that is a change with its own estimate.
          </p>
        </div>
      )}
    </Card>
  );
}
