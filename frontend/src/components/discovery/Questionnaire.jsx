import React, { useEffect, useMemo, useState } from 'react';
import { Check, Pencil } from 'lucide-react';
import { errorMessage } from '../../services/analysisService';
import { ErrorState, LoadingState } from '../ui/States';
import QuestionCard from './QuestionCard';

function Progress({ progress }) {
  return (
    <div className="mb-5">
      <div className="flex flex-wrap justify-between gap-x-4 text-xs text-navy-700 mb-1.5">
        <span>
          <strong className="text-navy-900">{progress.answered}</strong> answered
        </span>
        <span>
          up to <strong className="text-navy-900">{progress.possible_remaining}</strong> left
        </span>
        <span>
          <strong className="text-navy-900">{progress.ruled_out}</strong> skipped because of your answers
        </span>
      </div>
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

/** The question sets as sections: finished, current, coming up, or not needed for this project. */
function Sections({ sections }) {
  const needed = sections.filter((s) => s.needed);
  const position = needed.findIndex((s) => s.current);
  const skipped = sections.filter((s) => !s.needed);
  return (
    <div className="mb-5">
      {position >= 0 && (
        <p className="text-base font-bold text-navy-900 mb-2">
          Section {position + 1} of {needed.length}: {needed[position].title}
        </p>
      )}
      <ol aria-label="Question sections" className="flex flex-wrap gap-1.5">
        {needed.map((s) => {
          const done = s.answered > 0 && s.remaining === 0;
          return (
            <li
              key={s.id}
              aria-current={s.current ? 'step' : undefined}
              className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold ${
                s.current
                  ? 'bg-navy-900 text-white'
                  : done
                    ? 'bg-teal-500/15 text-teal-800'
                    : 'bg-slate-100 text-navy-700'
              }`}
            >
              {done && <Check className="h-3.5 w-3.5" aria-label="Done" />}
              {s.title}
              {s.answered > 0 && !done && ` (${s.answered} answered)`}
            </li>
          );
        })}
      </ol>
      {skipped.length > 0 && (
        <p className="mt-2 text-xs text-navy-700">Not needed for this project: {skipped.map((s) => s.title).join(', ')}</p>
      )}
    </div>
  );
}

function AnswerList({ answered, onEdit, readOnly }) {
  const sets = useMemo(() => {
    const grouped = new Map();
    answered.forEach((q) => {
      if (!grouped.has(q.set_id)) grouped.set(q.set_id, { title: q.set_title, items: [] });
      grouped.get(q.set_id).items.push(q);
    });
    return [...grouped.entries()];
  }, [answered]);

  return (
    <div className="mt-6 space-y-2">
      <h2 className="text-sm font-bold text-navy-900">Answers so far</h2>
      {sets.map(([id, set]) => (
        <details key={id} className="rounded-xl bg-white border border-slate-200">
          <summary className="px-4 py-3 text-sm font-semibold text-navy-900 cursor-pointer">
            {set.title} <span className="font-normal text-navy-700">({set.items.length})</span>
          </summary>
          <ul className="border-t border-slate-100 divide-y divide-slate-100">
            {set.items.map((q) => (
              <li key={q.id} className="px-4 py-3 flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-xs text-navy-700">{q.text}</p>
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
          </ul>
        </details>
      ))}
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
      <Progress progress={state.progress} />
      {state.sections && <Sections sections={state.sections} />}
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
