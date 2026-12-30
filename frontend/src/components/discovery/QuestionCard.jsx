import React, { useEffect, useRef, useState } from 'react';
import Button from '../ui/Button';

const INPUT_TYPES = { amount: 'number', date: 'date' };

export default function QuestionCard({ question, onSubmit, saving, onCancel, error }) {
  const [selected, setSelected] = useState(question.answer?.options || []);
  const [detail, setDetail] = useState(question.answer?.detail || '');
  const headingRef = useRef(null);

  useEffect(() => {
    setSelected(question.answer?.options || []);
    setDetail(question.answer?.detail || '');
    headingRef.current?.focus();
  }, [question.id]);

  const toggle = (option) => {
    if (!question.multi) {
      setSelected([option.key]);
      return;
    }
    if (selected.includes(option.key)) {
      setSelected(selected.filter((k) => k !== option.key));
      return;
    }
    const exclusive = question.options.filter((o) => o.exclusive).map((o) => o.key);
    setSelected(
      option.exclusive ? [option.key] : [...selected.filter((k) => !exclusive.includes(k)), option.key]
    );
  };

  const isOther = selected.includes('other');
  const spec =
    question.detail && selected.some((k) => question.detail.options.includes(k)) ? question.detail : null;
  const inputType = !isOther && spec ? INPUT_TYPES[spec.type] : null;
  const label = isOther ? 'Please describe' : spec?.prompt || 'Anything to add? (optional)';
  const canSubmit = selected.length > 0 && (!isOther || detail.trim()) && !saving;

  const submit = (e) => {
    e.preventDefault();
    if (canSubmit) onSubmit({ options: selected, detail: detail.trim() || null });
  };

  // Tapping a plain option moves on at once. Keyboard clicks have detail 0: arrow keys only move the choice.
  const pick = (e, option) => {
    const needsMore = option.key === 'other' || question.detail?.options.includes(option.key);
    if (e.detail === 0 || question.multi || onCancel || needsMore || saving) return;
    e.preventDefault();
    setSelected([option.key]);
    onSubmit({ options: [option.key], detail: null });
  };

  const inputProps = {
    id: `detail-${question.id}`,
    value: detail,
    onChange: (e) => setDetail(e.target.value),
    className: 'w-full rounded-lg border border-slate-300 px-3 py-2 text-sm',
  };

  return (
    <form
      onSubmit={submit}
      className="rounded-2xl bg-white border border-slate-200 p-5 sm:p-6 shadow-sm"
    >
      <p className="text-xs font-semibold text-teal-700">{question.set_title}</p>
      <h2
        ref={headingRef}
        tabIndex={-1}
        className="mt-1 text-lg font-bold text-navy-900 focus:outline-none"
      >
        {question.text}
      </h2>
      {question.multi && <p className="text-xs text-navy-700 mt-1">Choose all that apply.</p>}

      <fieldset className="mt-4 space-y-2">
        <legend className="sr-only">{question.text}</legend>
        {question.options.map((option) => {
          const checked = selected.includes(option.key);
          return (
            <label
              key={option.key}
              onClick={(e) => pick(e, option)}
              className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-sm cursor-pointer transition focus-within:ring-2 focus-within:ring-teal-500 ${
                checked
                  ? 'border-teal-500 bg-teal-500/10 font-semibold text-navy-900'
                  : 'border-slate-200 text-navy-800 hover:border-teal-400'
              }`}
            >
              <input
                type={question.multi ? 'checkbox' : 'radio'}
                name={question.id}
                checked={checked}
                onChange={() => toggle(option)}
                className="h-4 w-4 accent-teal-600"
              />
              {option.label}
            </label>
          );
        })}
      </fieldset>

      {selected.length > 0 && (
        <div className="mt-4">
          <label htmlFor={inputProps.id} className="block text-xs font-semibold text-navy-900 mb-1">
            {label}
          </label>
          {inputType ? (
            <input {...inputProps} type={inputType} min={inputType === 'number' ? 1 : undefined} step="any" />
          ) : (
            <textarea {...inputProps} rows={2} maxLength={2000} />
          )}
          {spec && !isOther && !detail && (
            <p className="mt-1 text-xs text-navy-700">
              You can leave this empty. It will be listed as an open item.
            </p>
          )}
        </div>
      )}

      {question.guidance && (
        <p className="mt-4 text-xs text-navy-700 bg-cream-100 rounded-lg px-3 py-2">
          Note for you: {question.guidance}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-3 text-sm font-medium text-rose-700">
          {error}
        </p>
      )}

      <div className="mt-5 flex gap-2">
        <Button type="submit" disabled={!canSubmit}>
          {saving ? 'Saving...' : onCancel ? 'Save answer' : 'Next'}
        </Button>
        {onCancel && (
          <Button variant="outline" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}
