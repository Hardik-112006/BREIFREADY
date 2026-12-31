import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { errorMessage } from '../services/analysisService';
import { matchService } from '../services/matchService';
import { formatDate } from '../utils/formatters';

/** The client sees the three best matches and asks one of them. */
export default function FindFreelancerPage() {
  const { id } = useParams();
  const { addToast } = useToast();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const load = (silent = false) =>
    matchService
      .forProject(id)
      .then((res) => {
        setData(res.data);
        setError('');
      })
      .catch((err) => {
        if (!silent) setError(errorMessage(err, 'Could not load the matches. Try again.'));
      });

  // The freelancer can answer while this page is open.
  useEffect(() => {
    load();
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') load(true);
    }, 10000);
    return () => clearInterval(timer);
  }, [id]);

  const act = async (action, success) => {
    setBusy(true);
    try {
      setData((await action()).data);
      setMessage('');
      addToast(success);
    } catch (err) {
      addToast(errorMessage(err, 'That did not work. Try again.'), 'error');
      load(true);
    } finally {
      setBusy(false);
    }
  };

  const waiting = data?.requests.find((r) => r.status === 'pending');
  const earlier = data?.requests.filter((r) => r.status !== 'pending') || [];

  return (
    <AppLayout>
      <div className="max-w-3xl">
        <h1 className="text-2xl font-extrabold text-navy-900">Find a freelancer</h1>
        {data && (
          <p className="text-sm text-navy-700 mt-1 mb-6">
            For {data.project_title}.{' '}
            {data.client_token && (
              <Link to={`/client/${data.client_token}`} className="font-bold text-teal-700 underline">
                Open project
              </Link>
            )}
          </p>
        )}
        {!data && !error && <LoadingState message="Finding matches..." />}
        {error && <ErrorState message={error} onRetry={() => load()} />}

        {data?.freelancer_name && (
          <Card title={`${data.freelancer_name} accepted your project`}>
            <p className="text-sm text-navy-800">You are connected. The next steps appear on the project page.</p>
          </Card>
        )}

        {data && !data.freelancer_name && (
          <div className="space-y-6">
            <Card title="What your project needs">
              <p className="text-sm text-navy-900">
                {data.needs.length ? data.needs.join(', ') : 'Your project does not say enough yet to compare skills.'}
              </p>
              {!data.answers_used && (
                <p className="mt-2 text-sm text-navy-700">
                  This comes from your description. Answer the project questions for a more exact match.
                </p>
              )}
            </Card>

            {waiting && (
              <Card title={`Waiting for ${waiting.freelancer_name}`} subtitle={`Asked on ${formatDate(waiting.at)}`}>
                <p className="text-sm text-navy-800 mb-3">
                  They can accept or decline. You can ask someone else after that, or if you cancel.
                </p>
                <Button
                  variant="outline"
                  disabled={busy}
                  onClick={() => act(() => matchService.cancel(id, waiting.id), 'Request cancelled.')}
                >
                  Cancel request
                </Button>
              </Card>
            )}

            {!waiting && data.matches.length === 0 && (
              <EmptyState
                title="No freelancer is available right now"
                description="Try again later, or share your project with a link once the brief is ready."
              />
            )}
            {!waiting && data.matches.length > 0 && (
              <section>
                <label htmlFor="match-message" className="block text-sm font-semibold text-navy-900 mb-1">
                  Message to the freelancer (optional)
                </label>
                <textarea
                  id="match-message"
                  rows={2}
                  maxLength={1000}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm mb-4"
                />
                <ol className="space-y-4">
                  {data.matches.map((m) => (
                    <li key={m.freelancer_id} className="rounded-2xl bg-white border border-slate-200 p-4 sm:p-5">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0">
                          <h2 className="font-bold text-navy-900 break-words">{m.name}</h2>
                          {m.organization && <p className="text-xs text-navy-700">{m.organization}</p>}
                        </div>
                        <span className="text-sm font-bold text-teal-700">{m.score}% match</span>
                      </div>
                      <ul className="mt-3 list-disc pl-5 space-y-1 text-sm text-navy-800">
                        {m.reasons.map((reason) => (
                          <li key={reason}>{reason}</li>
                        ))}
                      </ul>
                      <Button
                        className="mt-4"
                        disabled={busy}
                        onClick={() =>
                          act(() => matchService.send(id, m.freelancer_id, message.trim()), `Request sent to ${m.name}.`)
                        }
                      >
                        Ask {m.name}
                      </Button>
                    </li>
                  ))}
                </ol>
                <p className="mt-3 text-xs text-navy-700">
                  The score adds skills (60), budget (20) and current workload (20).
                </p>
              </section>
            )}

            {earlier.length > 0 && (
              <Card title="Earlier requests">
                <ul className="space-y-3 text-sm">
                  {earlier.map((r) => (
                    <li key={r.id} className="flex flex-wrap items-start justify-between gap-2">
                      <span className="min-w-0 text-navy-900 break-words">
                        {r.freelancer_name}
                        {r.decline_reason && <span className="block text-navy-700">{r.decline_reason}</span>}
                      </span>
                      <StatusBadge value={r.status} />
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
