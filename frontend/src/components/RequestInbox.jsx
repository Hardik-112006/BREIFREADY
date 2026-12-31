import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { errorMessage } from '../services/analysisService';
import { matchService } from '../services/matchService';
import { formatCurrency, formatDate } from '../utils/formatters';
import Button from './ui/Button';

/** New client requests for a freelancer, with Accept and Decline. Shows nothing when there are none. */
export default function RequestInbox() {
  const navigate = useNavigate();
  const { addToast } = useToast();
  const [requests, setRequests] = useState([]);
  const [declining, setDeclining] = useState(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);

  const load = () =>
    matchService
      .inbox()
      .then((res) => setRequests(Array.isArray(res.data) ? res.data : []))
      .catch(() => {});

  useEffect(() => {
    load();
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') load();
    }, 10000);
    return () => clearInterval(timer);
  }, []);

  const answer = async (action, done, failed) => {
    setBusy(true);
    try {
      done((await action()).data);
    } catch (err) {
      addToast(errorMessage(err, failed), 'error');
      load();
    } finally {
      setBusy(false);
    }
  };

  const accept = (request) =>
    answer(
      () => matchService.accept(request.id),
      ({ project_id: id }) => {
        addToast(`You are now working with ${request.client_name}.`);
        navigate(`/projects/${id}/requirements`);
      },
      'Could not accept this request. Try again.'
    );

  const decline = (request) =>
    answer(
      () => matchService.decline(request.id, reason.trim()),
      () => {
        addToast('Request declined. The client can ask someone else.');
        setDeclining(null);
        setReason('');
        load();
      },
      'Could not decline this request. Try again.'
    );

  if (requests.length === 0) return null;

  return (
    <section aria-label="New client requests" className="mb-6">
      <h2 className="text-lg font-bold text-navy-900 mb-3">New client requests ({requests.length})</h2>
      <div className="space-y-4">
        {requests.map((r) => (
          <article key={r.id} className="rounded-2xl bg-white border border-teal-500 p-4 sm:p-5">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="min-w-0">
                <h3 className="font-bold text-navy-900 break-words">{r.project_title}</h3>
                <p className="text-xs text-navy-700">
                  From {r.client_name} · {formatDate(r.at)}
                </p>
              </div>
              <span className="text-sm font-bold text-teal-700">{r.score}% match</span>
            </div>
            {r.summary && <p className="mt-3 text-sm text-navy-800 break-words">{r.summary}</p>}
            {r.message && (
              <p className="mt-3 rounded-lg bg-cream-100 px-3 py-2 text-sm text-navy-900 break-words">{r.message}</p>
            )}
            <dl className="mt-3 grid sm:grid-cols-3 gap-2 text-sm text-navy-900">
              <div>
                <dt className="text-xs text-navy-700">Needs</dt>
                <dd>{r.needs.length ? r.needs.join(', ') : 'Not clear yet'}</dd>
              </div>
              <div>
                <dt className="text-xs text-navy-700">Budget</dt>
                <dd>{r.budget ? formatCurrency(r.budget) : 'Not stated'}</dd>
              </div>
              <div>
                <dt className="text-xs text-navy-700">Deadline</dt>
                <dd>{r.deadline ? formatDate(r.deadline) : 'Not stated'}</dd>
              </div>
            </dl>
            {declining === r.id ? (
              <div className="mt-4 space-y-2">
                <label htmlFor={`reason-${r.id}`} className="block text-xs font-semibold text-navy-900">
                  Reason for the client (optional)
                </label>
                <input
                  id={`reason-${r.id}`}
                  value={reason}
                  maxLength={500}
                  onChange={(e) => setReason(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <div className="flex flex-wrap gap-2">
                  <Button variant="danger" disabled={busy} onClick={() => decline(r)}>
                    Decline request
                  </Button>
                  <Button variant="outline" disabled={busy} onClick={() => setDeclining(null)}>
                    Go back
                  </Button>
                </div>
              </div>
            ) : (
              <div className="mt-4 flex flex-wrap gap-2">
                <Button disabled={busy} onClick={() => accept(r)}>
                  Accept
                </Button>
                <Button
                  variant="outline"
                  disabled={busy}
                  onClick={() => {
                    setReason('');
                    setDeclining(r.id);
                  }}
                >
                  Decline
                </Button>
              </div>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}
