import React, { useState } from 'react';
import { errorMessage } from '../../services/analysisService';
import Button from '../ui/Button';
import Card from '../ui/Card';

function Followup({ item, readOnly, onSave }) {
  const [text, setText] = useState(item.answer || '');
  const [status, setStatus] = useState('');
  const id = `followup-${item.kind}-${item.id}`;
  const options = item.options || [];

  const save = async (value) => {
    setStatus('Saving...');
    try {
      await onSave(item, value);
      setStatus('Saved');
    } catch (err) {
      setStatus(errorMessage(err, 'Could not save. Try again.'));
    }
  };

  return (
    <li className="py-4 first:pt-0 last:pb-0">
      <p id={id} className="text-sm font-semibold text-navy-900">
        {item.question}
      </p>
      {item.why && <p className="text-xs text-navy-700 mt-0.5">Why we ask: {item.why}</p>}
      {options.length > 0 && (
        <div role="group" aria-labelledby={id} className="mt-2 space-y-1.5">
          {options.map((option) => (
            <button
              key={option}
              type="button"
              disabled={readOnly}
              aria-pressed={item.answer === option}
              onClick={() => {
                setText(option);
                save(option);
              }}
              className={`w-full text-left px-3 py-2.5 rounded-lg text-sm border ${
                item.answer === option
                  ? 'border-teal-500 bg-teal-500/10 font-semibold'
                  : 'border-slate-200 hover:border-teal-400'
              }`}
            >
              {option}
            </button>
          ))}
        </div>
      )}
      {readOnly ? (
        !options.includes(item.answer) && <p className="mt-2 text-sm text-navy-800">{item.answer || 'Not answered'}</p>
      ) : (
        <div className="mt-2 flex flex-col sm:flex-row gap-2">
          <textarea
            aria-labelledby={id}
            rows={options.length > 0 ? 1 : 2}
            maxLength={2000}
            value={text}
            placeholder={options.length > 0 ? 'Or write your own answer' : 'Your answer'}
            onChange={(e) => {
              setText(e.target.value);
              setStatus('');
            }}
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <Button variant="outline" disabled={text.trim() === (item.answer || '')} onClick={() => save(text)}>
            Save
          </Button>
        </div>
      )}
      <p role="status" className="text-xs text-navy-700 mt-1">
        {status}
      </p>
    </li>
  );
}

const GROUPS = [
  { kind: 'question', title: 'Details we still need' },
  { kind: 'scenario', title: 'What should happen if...' },
];

export default function FollowupList({ followups, scenarios, readOnly, lockAnswered, onSave }) {
  const items = [
    ...followups.map((q) => ({ ...q, kind: 'question' })),
    ...scenarios.map((s) => ({ ...s, kind: 'scenario' })),
  ];
  const open = items.filter((i) => !i.answer).length;
  return (
    <Card
      title="Follow-up questions"
      subtitle={open ? `${open} of ${items.length} still need an answer.` : 'All answered. Thank you.'}
    >
      {GROUPS.map(({ kind, title }) => {
        const group = items.filter((i) => i.kind === kind);
        return group.length === 0 ? null : (
          <section key={kind} className="mb-6 last:mb-0">
            <h3 className="text-sm font-bold text-teal-700 mb-3">
              {title} ({group.filter((i) => i.answer).length} of {group.length} answered)
            </h3>
            <ul className="divide-y divide-slate-100">
              {group.map((item) => (
                <Followup key={item.id} item={item} readOnly={readOnly || (lockAnswered && Boolean(item.answer))} onSave={onSave} />
              ))}
            </ul>
          </section>
        );
      })}
    </Card>
  );
}
