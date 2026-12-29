import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { AlertTriangle, Link2, Sparkles } from 'lucide-react';
import Questionnaire from '../components/discovery/Questionnaire';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage, sourceMessage } from '../services/analysisService';
import { discoveryService } from '../services/discoveryService';

function ClientLink({ projectId, token, onChange }) {
  const { addToast } = useToast();
  const url = token ? `${window.location.origin}/client/${token}` : '';

  const act = async (action, message) => {
    try {
      const res = await action();
      onChange(res.data?.share_token || null);
      addToast(message);
    } catch (err) {
      addToast(errorMessage(err, 'Could not update the client link.'), 'error');
    }
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      addToast('Link copied.');
    } catch {
      addToast('Copy failed. Select the link and copy it yourself.', 'error');
    }
  };

  return (
    <Card title="Client link" subtitle="Your client can answer without an account.">
      {token ? (
        <div className="space-y-2">
          <input
            readOnly
            value={url}
            aria-label="Client link"
            onFocus={(e) => e.target.select()}
            className="w-full rounded-lg border border-slate-300 bg-cream-50 px-3 py-2 text-xs"
          />
          <div className="flex gap-2">
            <Button variant="secondary" onClick={copy}>
              Copy link
            </Button>
            <Button
              variant="outline"
              onClick={() => act(() => discoveryService.unshare(projectId), 'Client link turned off.')}
            >
              Turn off
            </Button>
          </div>
          <p className="text-xs text-navy-700">Anyone with this link can see and change the answers.</p>
        </div>
      ) : (
        <Button
          variant="outline"
          onClick={() => act(() => discoveryService.share(projectId), 'Client link created.')}
        >
          <Link2 className="h-4 w-4" /> Create link
        </Button>
      )}
    </Card>
  );
}

export default function DiscoveryPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { addToast } = useToast();
  const api = useMemo(() => discoveryService.forProject(projectId), [projectId]);
  const [state, setState] = useState(null);
  const [token, setToken] = useState(null);
  const [notes, setNotes] = useState([]);
  const [analyzing, setAnalyzing] = useState(false);
  const answeredCount = state?.answered.length || 0;
  const isComplete = state?.is_complete;

  useEffect(() => {
    if (!isComplete) {
      setNotes([]);
      return;
    }
    discoveryService
      .technicalNotes(projectId)
      .then((res) => setNotes(res.data.notes))
      .catch(() => setNotes([]));
  }, [projectId, isComplete, answeredCount]);

  const analyze = async (complete, status) => {
    if (status !== 'completed' && !(await complete())) return;
    setAnalyzing(true);
    try {
      const { data } = await analysisService.analyze(projectId);
      addToast(sourceMessage(data), data.source === 'gemini' ? 'success' : 'info');
      navigate(`/projects/${projectId}/requirements`);
    } catch (err) {
      addToast(errorMessage(err, 'The analysis failed. Try again.'), 'error');
      setAnalyzing(false);
    }
  };

  return (
    <AppLayout>
      <h1 className="text-2xl font-extrabold text-navy-900">Client discovery</h1>
      <p className="text-sm text-navy-700 mb-6">
        Each answer decides what is asked next. Only the questions that fit this project go to the AI.
      </p>

      <div className="grid lg:grid-cols-3 gap-6 items-start">
        <div className="lg:col-span-2">
          <Questionnaire
            api={api}
            onState={(data) => {
              setState(data);
              setToken(data.share_token);
            }}
            renderDone={({ state: s, complete, busy, error }) => (
              <Card title="All questions are answered">
                <p className="text-sm text-navy-800 mb-4">
                  {s.progress.answered} questions applied to this project and {s.progress.ruled_out} did
                  not. Review the answers below, then send them for analysis.
                </p>
                {error && (
                  <p role="alert" className="mb-3 text-sm font-medium text-rose-700">
                    {error}
                  </p>
                )}
                <Button disabled={busy || analyzing} onClick={() => analyze(complete, s.status)}>
                  <Sparkles className="h-4 w-4" />
                  {analyzing ? 'Analyzing, this can take a minute...' : 'Send to AI and analyze'}
                </Button>
              </Card>
            )}
          />
        </div>

        <aside className="space-y-4">
          <ClientLink projectId={projectId} token={token} onChange={setToken} />
          {state?.conflicts.length > 0 && (
            <Card title="Answers that conflict">
              <ul className="space-y-2">
                {state.conflicts.map((c) => (
                  <li key={c.message} className="flex gap-2 text-sm text-navy-900">
                    <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                    {c.message}
                  </li>
                ))}
              </ul>
            </Card>
          )}
          {state?.open_items.length > 0 && (
            <Card title={`Open items (${state.open_items.length})`} subtitle="Follow up on these with the client.">
              <ul className="space-y-2 max-h-72 overflow-y-auto">
                {state.open_items.map((item) => (
                  <li key={item.question_id} className="text-sm">
                    <span className="font-semibold text-navy-900">{item.topic}</span>
                    <span className="block text-xs text-navy-700">{item.open_reason}</span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
          {notes.length > 0 && (
            <Card title="Technical notes for you" subtitle="Starting points. Your client does not see these.">
              <ul className="space-y-3">
                {notes.map((n) => (
                  <li key={n.area} className="text-sm">
                    <span className="font-semibold text-navy-900">{n.area}:</span> {n.suggestion}
                    <span className="block text-xs text-navy-700">{n.why}</span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </aside>
      </div>
    </AppLayout>
  );
}
