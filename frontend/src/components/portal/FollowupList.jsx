import React, { useEffect, useState } from 'react';
import { ArrowLeft, ArrowRight, CheckCircle2 } from 'lucide-react';
import { errorMessage } from '../../services/analysisService';
import Button from '../ui/Button';
import Card from '../ui/Card';

function normalizeOption(opt, idx) {
  if (opt && typeof opt === 'object') {
    return {
      key: String(opt.key ?? opt.value ?? opt.label ?? idx),
      label: String(opt.label ?? opt.value ?? opt.key ?? ''),
    };
  }
  const text = String(opt ?? '');
  return { key: text, label: text };
}

function deriveSelectedKeys(item, normalizedOptions) {
  if (Array.isArray(item.selected_options) && item.selected_options.length > 0) {
    return item.selected_options.map(String);
  }
  const raw = (item.answer || '').trim();
  if (!raw) return [];
  const parts = item.multi_select ? raw.split(',').map((s) => s.trim()) : [raw];
  const keys = [];
  for (const part of parts) {
    const match = normalizedOptions.find(
      (o) =>
        o.key.toLowerCase() === part.toLowerCase() ||
        o.label.toLowerCase() === part.toLowerCase()
    );
    if (match) keys.push(match.key);
  }
  return keys;
}

export default function FollowupList({
  followups = [],
  scenarios = [],
  readOnly = false,
  lockAnswered = false,
  onSave,
  onSubmitAll,
}) {
  const items = [
    ...followups.map((q) => ({ ...q, kind: 'question' })),
    ...scenarios.map((s) => ({ ...s, kind: 'scenario' })),
  ];
  const [index, setIndex] = useState(0);
  const [drafts, setDrafts] = useState({});
  const [selectedDrafts, setSelectedDrafts] = useState({});
  const [otherTextDrafts, setOtherTextDrafts] = useState({});
  const [commentDrafts, setCommentDrafts] = useState({});
  const [status, setStatus] = useState('');
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [comments, setComments] = useState('');

  useEffect(() => {
    if (index >= items.length && items.length > 0) {
      setIndex(items.length - 1);
    }
  }, [items.length, index]);

  if (items.length === 0) return null;

  const current = items[Math.min(index, items.length - 1)];
  const currentKey = `${current.kind}-${current.id}`;
  const rawOptions = current.options || [];
  const options = rawOptions.map(normalizeOption);
  const isMulti = Boolean(current.multi_select);
  const allowOther = current.allow_other !== undefined ? Boolean(current.allow_other) : current.kind === 'question';
  const isRequired = current.is_required !== undefined ? Boolean(current.is_required) : true;

  const selectedKeys =
    selectedDrafts[currentKey] !== undefined
      ? selectedDrafts[currentKey]
      : deriveSelectedKeys(current, options);

  const hasOtherSelected = selectedKeys.includes('__other__');
  const otherText =
    otherTextDrafts[currentKey] !== undefined
      ? otherTextDrafts[currentKey]
      : (() => {
          if (!current.answer) return '';
          const matchedLabels = new Set(options.map((o) => o.label.toLowerCase()));
          const raw = current.answer.trim();
          if (raw && !matchedLabels.has(raw.toLowerCase()) && selectedKeys.length === 0) {
            return raw;
          }
          return '';
        })();

  const currentComment =
    commentDrafts[currentKey] !== undefined
      ? commentDrafts[currentKey]
      : (current.client_comment || '');

  const buildAnswerText = (keys, customOtherText) => {
    const labels = keys
      .filter((k) => k !== '__other__')
      .map((k) => options.find((o) => o.key === k)?.label || k);
    if (keys.includes('__other__') && customOtherText.trim()) {
      labels.push(`Other: ${customOtherText.trim()}`);
    } else if (!keys.length && customOtherText.trim()) {
      labels.push(customOtherText.trim());
    }
    return labels.join(', ');
  };

  const currentAnswer =
    drafts[currentKey] !== undefined
      ? drafts[currentKey]
      : options.length > 0
        ? buildAnswerText(selectedKeys, otherText) || (current.answer || '')
        : (current.answer || '');

  const isItemLocked = readOnly || (lockAnswered && Boolean(current.answer));
  const answeredCount = items.filter(
    (i) => Boolean((i.answer || '').trim()) || (Array.isArray(i.selected_options) && i.selected_options.length > 0)
  ).length;
  const requiredUnanswered = items.some((i) => {
    const req = i.is_required !== undefined ? Boolean(i.is_required) : true;
    if (!req) return false;
    return !Boolean((i.answer || '').trim()) && !(Array.isArray(i.selected_options) && i.selected_options.length > 0);
  });
  const allRequiredAnswered = !requiredUnanswered;
  const hasAnswer = Boolean(currentAnswer.trim()) || selectedKeys.filter((k) => k !== '__other__').length > 0;
  const canProceed = !isRequired || hasAnswer;

  const saveAnswer = async (item, value, keysToSave, commentToSave, advanceAfter = false) => {
    if (isRequired && !value.trim() && !(keysToSave || []).filter((k) => k !== '__other__').length) {
      setStatus('Please select or enter an answer for this required question.');
      return;
    }
    setSaving(true);
    setStatus('Saving...');
    try {
      const cleanKeys = (keysToSave || []).filter((k) => k !== '__other__');
      await onSave(item, value, {
        selected_options: cleanKeys,
        comment: commentToSave?.trim() || undefined,
      });
      setDrafts((prev) => ({ ...prev, [`${item.kind}-${item.id}`]: value }));
      setStatus('Saved');
      if (advanceAfter && index < items.length - 1) {
        setIndex((i) => Math.min(i + 1, items.length - 1));
        setStatus('');
      }
    } catch (err) {
      setStatus(errorMessage(err, 'Could not save. Try again.'));
    } finally {
      setSaving(false);
    }
  };

  const handleSingleSelect = (optKey) => {
    if (isItemLocked || saving) return;
    if (optKey === '__other__') {
      setSelectedDrafts((prev) => ({ ...prev, [currentKey]: ['__other__'] }));
      const nextText = buildAnswerText(['__other__'], otherText);
      setDrafts((prev) => ({ ...prev, [currentKey]: nextText }));
      setStatus('');
      return;
    }
    const nextKeys = [optKey];
    const nextText = buildAnswerText(nextKeys, '');
    setSelectedDrafts((prev) => ({ ...prev, [currentKey]: nextKeys }));
    setDrafts((prev) => ({ ...prev, [currentKey]: nextText }));
    saveAnswer(current, nextText, nextKeys, currentComment, true);
  };

  const handleMultiToggle = (optKey) => {
    if (isItemLocked || saving) return;
    const exists = selectedKeys.includes(optKey);
    const nextKeys = exists ? selectedKeys.filter((k) => k !== optKey) : [...selectedKeys, optKey];
    const nextText = buildAnswerText(nextKeys, otherText);
    setSelectedDrafts((prev) => ({ ...prev, [currentKey]: nextKeys }));
    setDrafts((prev) => ({ ...prev, [currentKey]: nextText }));
    setStatus('');
  };

  const handleNext = async () => {
    if (!canProceed) return;
    if (hasAnswer && currentAnswer.trim() !== (current.answer || '').trim() && !isItemLocked) {
      await saveAnswer(current, currentAnswer.trim(), selectedKeys, currentComment, true);
    } else if (index < items.length - 1) {
      setIndex((i) => i + 1);
      setStatus('');
    }
  };

  const handlePrev = () => {
    if (index > 0) {
      setIndex((i) => i - 1);
      setStatus('');
    }
  };

  const handleSubmitAll = async (e) => {
    e.preventDefault();
    if (!onSubmitAll) return;
    setSubmitting(true);
    try {
      if (hasAnswer && currentAnswer.trim() !== (current.answer || '').trim() && !isItemLocked) {
        await onSave(current, currentAnswer.trim(), {
          selected_options: selectedKeys.filter((k) => k !== '__other__'),
          comment: currentComment?.trim() || undefined,
        });
      }
      await onSubmitAll(comments);
    } catch (err) {
      setStatus(errorMessage(err, 'Could not submit responses. Try again.'));
    } finally {
      setSubmitting(false);
    }
  };

  const labelId = `followup-${currentKey}`;
  const pct = Math.round(((index + 1) / items.length) * 100);

  return (
    <Card
      title="Follow-up Questions"
      subtitle={`Question ${index + 1} of ${items.length} · ${answeredCount} of ${items.length} answered`}
    >
      <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden mb-5">
        <div className="h-full bg-teal-500 transition-all duration-300" style={{ width: `${pct}%` }} />
      </div>

      <div className="space-y-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-teal-700">
              {current.kind === 'scenario' ? 'Edge-Case Scenario' : 'Clarification Question'}
            </span>
            <span
              className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                isRequired ? 'bg-amber-100 text-amber-900' : 'bg-slate-100 text-slate-700'
              }`}
            >
              {isRequired ? 'Required' : 'Optional'}
            </span>
            {options.length > 0 && (
              <span className="text-[10px] font-semibold text-navy-600">
                {isMulti ? 'Select all that apply' : 'Select one'}
              </span>
            )}
          </div>
          <p id={labelId} className="text-base font-bold text-navy-900 mt-1">
            {current.question}
          </p>
          {current.why && <p className="text-xs text-navy-700 mt-1">Why we ask: {current.why}</p>}
        </div>

        {options.length > 0 && (
          <div
            role={isMulti ? 'group' : 'radiogroup'}
            aria-labelledby={labelId}
            className="space-y-2"
          >
            {options.map((opt) => {
              const checked = selectedKeys.includes(opt.key) || (!selectedKeys.length && currentAnswer === opt.label);
              return (
                <label
                  key={opt.key}
                  className={`flex items-center gap-3 w-full text-left px-4 py-3 rounded-xl text-sm border cursor-pointer transition ${
                    checked
                      ? 'border-teal-500 bg-teal-500/15 font-semibold text-navy-900'
                      : 'border-slate-200 hover:border-teal-400 bg-white'
                  } ${isItemLocked || saving ? 'opacity-70 cursor-not-allowed' : ''}`}
                >
                  <input
                    type={isMulti ? 'checkbox' : 'radio'}
                    name={`mcq-${currentKey}`}
                    value={opt.key}
                    checked={checked}
                    disabled={isItemLocked || saving}
                    onChange={() => (isMulti ? handleMultiToggle(opt.key) : handleSingleSelect(opt.key))}
                    className="h-4 w-4 text-teal-600 focus:ring-teal-500"
                  />
                  <span>{opt.label}</span>
                </label>
              );
            })}

            {allowOther && (
              <div
                className={`rounded-xl border px-4 py-3 transition ${
                  hasOtherSelected ? 'border-teal-500 bg-teal-500/10' : 'border-slate-200 bg-white'
                }`}
              >
                <label className="flex items-center gap-3 text-sm cursor-pointer">
                  <input
                    type={isMulti ? 'checkbox' : 'radio'}
                    name={`mcq-${currentKey}`}
                    value="__other__"
                    checked={hasOtherSelected}
                    disabled={isItemLocked || saving}
                    onChange={() => (isMulti ? handleMultiToggle('__other__') : handleSingleSelect('__other__'))}
                    className="h-4 w-4 text-teal-600 focus:ring-teal-500"
                  />
                  <span className="font-medium text-navy-900">Other</span>
                </label>
                {hasOtherSelected && !isItemLocked && (
                  <input
                    type="text"
                    value={otherText}
                    placeholder="Specify your answer..."
                    onChange={(e) => {
                      const val = e.target.value;
                      setOtherTextDrafts((prev) => ({ ...prev, [currentKey]: val }));
                      setDrafts((prev) => ({
                        ...prev,
                        [currentKey]: buildAnswerText(selectedKeys, val),
                      }));
                      setStatus('');
                    }}
                    className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                )}
              </div>
            )}
          </div>
        )}

        {!isItemLocked && options.length === 0 && (
          <textarea
            aria-labelledby={labelId}
            rows={3}
            maxLength={2000}
            value={currentAnswer}
            placeholder="Type your answer..."
            onChange={(e) => {
              setDrafts((prev) => ({ ...prev, [currentKey]: e.target.value }));
              setStatus('');
            }}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        )}

        {!isItemLocked && (
          <div className="flex flex-col sm:flex-row gap-2 items-start sm:items-end">
            <div className="flex-1 w-full">
              <label htmlFor={`comment-${currentKey}`} className="block text-xs font-medium text-navy-700 mb-1">
                Optional clarification or comment
              </label>
              <input
                id={`comment-${currentKey}`}
                type="text"
                maxLength={1000}
                value={currentComment}
                placeholder="Add any nuance or context (optional)..."
                onChange={(e) => {
                  setCommentDrafts((prev) => ({ ...prev, [currentKey]: e.target.value }));
                  setStatus('');
                }}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <Button
              variant="outline"
              disabled={saving || !hasAnswer}
              onClick={() => saveAnswer(current, currentAnswer.trim(), selectedKeys, currentComment, false)}
            >
              Save
            </Button>
          </div>
        )}

        {status && (
          <p role="status" className="text-xs font-medium text-teal-700">
            {status}
          </p>
        )}

        <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-3">
          <Button variant="outline" disabled={index === 0 || saving} onClick={handlePrev}>
            <ArrowLeft className="h-4 w-4" /> Previous Question
          </Button>
          {index < items.length - 1 ? (
            <Button disabled={!canProceed || saving} onClick={handleNext}>
              Next Question <ArrowRight className="h-4 w-4" />
            </Button>
          ) : (
            <span className="text-xs font-semibold text-teal-700 flex items-center gap-1">
              <CheckCircle2 className="h-4 w-4" /> Last Question
            </span>
          )}
        </div>

        {!readOnly && onSubmitAll && (index === items.length - 1 || allRequiredAnswered) && (
          <form onSubmit={handleSubmitAll} className="pt-4 mt-2 border-t border-slate-200 space-y-3">
            <label htmlFor="client-comments" className="block text-xs font-semibold text-navy-900">
              Additional Comments or Clarification (optional)
            </label>
            <textarea
              id="client-comments"
              rows={2}
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              placeholder="Add any extra context for your freelancer..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <Button type="submit" variant="accent" disabled={!allRequiredAnswered || submitting || saving}>
              {submitting ? 'Submitting...' : 'Submit Answers'}
            </Button>
          </form>
        )}
      </div>
    </Card>
  );
}
