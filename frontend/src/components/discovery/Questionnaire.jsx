import React, { useEffect, useState } from 'react';
import { Pencil } from 'lucide-react';
import { errorMessage } from '../../services/analysisService';
import { ErrorState, LoadingState } from '../ui/States';
import QuestionCard from './QuestionCard';

function Progress({ progress, current }) {
  return (
    <div className="mb-5">
      <p className="mb-1.5 text-sm font-bold text-navy-900">
        {current ? `Question ${progress.answered + 1} of ${progress.total}` : `${progress.answered} of ${progress.total} answered`}
      </p>
      <div
        role="progressbar"
        aria-label="Questionnaire progress"
        aria-valuenow={progress.percent}
        aria-valuemin={0}
        aria-valuemax={100}
        className="h-2 rounded-full bg-slate-200 overflow-hidden"
      >
        <div className="h-full bg-teal-500 transition-all" style={{ width: `${progress.percent}%` }} />
      </div>
    </div>
  );
}

function AnswerList({ answered, onEdit, readOnly }) {
  return (
    <div className="mt-6">
      <h2 className="text-sm font-bold text-navy-900">Answers so far</h2>
      {!readOnly && (
        <p className="text-xs text-navy-700">If you change an answer, the questions after it can change too.</p>
      )}
      <ol className="mt-2 rounded-xl bg-white border border-slate-200 divide-y divide-slate-100">
        {answered.map((q, index) => (
          <li key={q.id} className="px-4 py-3 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-xs text-navy-700">{index + 1}. {q.text}</p>
              <p className="text-sm font-semibold text-navy-900 break-words">{q.answer_text}</p>
              {q.open_reason && <p className="text-xs text-amber-800 mt-0.5">{q.open_reason}</p>}
            </div>
            {!readOnly && (
              <button
                type="button"
                onClick={() => onEdit(q)}
                aria-label={`Change answer: ${q.text}`}
                className="p-2 rounded-lg text-navy-700 hover:bg-slate-100"
              >
                <Pencil className="h-4 w-4" />
              </button>
            )}
          </li>
        ))}
      </ol>
    </div>
  );
}

/**
 * Narrowing questionnaire used by the freelancer and by the client link.
 * `api` is one of discoveryService.forProject(id) or discoveryService.forToken(token).
 */
export default function Questionnaire({ api, onState, readOnlyWhenComplete = false, renderDone }) {
  const [state, setState] = useState(null);
  const [editing, setEditing] = useState(null);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [saveError, setSaveError] = useState('');

  const apply = (data) => {
    setState(data);
    onState?.(data);
  };

  const load = () => {
    setLoadError('');
    api
      .get()
      .then((res) => apply(res.data))
      .catch((err) => setLoadError(errorMessage(err, 'Could not load the questionnaire.')));
  };

  useEffect(load, [api]);

  const run = async (action) => {
    setSaving(true);
    setSaveError('');
    try {
      const res = await action();
      apply(res.data);
      setEditing(null);
      return true;
    } catch (err) {
      setSaveError(errorMessage(err, 'Could not save. Check your connection and try again.'));
      return false;
    } finally {
      setSaving(false);
    }
  };

  if (loadError) return <ErrorState message={loadError} onRetry={load} />;
  if (!state) return <LoadingState message="Loading questions..." />;

  const question = editing || state.next_question;
  const locked = readOnlyWhenComplete && state.status === 'completed';

  return (
    <div>
      <Progress progress={state.progress} current={Boolean(question) && !editing && !locked} />
      {question && !locked && (
        <QuestionCard
          key={question.id}
          question={question}
          saving={saving}
          error={saveError}
          onCancel={
            editing
              ? () => {
                  setEditing(null);
                  setSaveError('');
                }
              : undefined
          }
          onSubmit={(answer) => run(() => api.answer(question.id, answer))}
        />
      )}
      {(!question || locked) &&
        renderDone({ state, busy: saving, error: saveError, complete: () => run(() => api.complete()) })}
      {state.answered.length > 0 && !editing && (
        <AnswerList
          answered={state.answered}
          readOnly={locked}
          onEdit={(q) => {
            setSaveError('');
            setEditing(q);
          }}
        />
      )}
    </div>
  );
}
