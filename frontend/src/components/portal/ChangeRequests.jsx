import React, { useState } from 'react';
import { errorMessage } from '../../services/analysisService';
import { formatCurrency, formatDate } from '../../utils/formatters';
import Button from '../ui/Button';
import Card from '../ui/Card';
import StatusBadge from '../ui/StatusBadge';

const STATUS_TEXT = {
  requested: 'Sent. The freelancer will reply with the extra cost and time.',
  pending: 'The freelancer sent an estimate. Approve it only if you agree.',
  approved: 'Approved. This is now part of the project.',
  rejected: 'Not going ahead.',
};

/** The client asks for changes after approval, and decides once the freelancer has estimated them. */
export default function ChangeRequests({ changes, canAct, onRequest, onDecide }) {
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const run = async (action) => {
    setBusy(true);
    setError('');
    try {
      await action();
      return true;
    } catch (err) {
      setError(errorMessage(err, 'Could not save. Try again.'));
      return false;
    } finally {
      setBusy(false);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    if (await run(() => onRequest(text.trim()))) setText('');
  };

  return (
    <Card title="Changes to the project" subtitle="Anything new after approval gets its own cost and time first.">
      {canAct && (
        <form onSubmit={submit} className="space-y-2">
          <label htmlFor="change-text" className="block text-xs font-semibold text-navy-900">
            What do you want to add or change?
          </label>
          <textarea
            id="change-text"
            rows={3}
            maxLength={2000}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <Button type="submit" disabled={busy || text.trim().length < 3}>
            Request change
          </Button>
        </form>
      )}
      {error && (
        <p role="alert" className="mt-3 text-sm font-medium text-rose-700">
          {error}
        </p>
      )}
      {changes.length > 0 && (
        <ul className="mt-4 divide-y divide-slate-100">
          {changes.map((c) => (
            <li key={c.id} className="py-3">
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-semibold text-navy-900 break-words min-w-0">{c.title}</p>
                <StatusBadge value={c.status} />
              </div>
              <p className="text-xs text-navy-700 mt-0.5">
                {c.requested_by ? `${c.requested_by}, ` : ''}
                {formatDate(c.at)}. {STATUS_TEXT[c.status]}
              </p>
              {['pending', 'approved'].includes(c.status) && (
                <p className="mt-1 text-sm text-navy-900">
                  Extra cost <strong>{formatCurrency(c.impact_cost)}</strong>, extra time{' '}
                  <strong>{c.impact_timeline_days} days</strong> ({c.impact_hours} hours)
                </p>
              )}
              {canAct && c.status === 'pending' && (
                <div className="mt-2 flex flex-wrap gap-2">
                  <Button disabled={busy} onClick={() => run(() => onDecide(c, 'approved'))}>
                    Approve change
                  </Button>
                  <Button variant="outline" disabled={busy} onClick={() => run(() => onDecide(c, 'rejected'))}>
                    Decline
                  </Button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
