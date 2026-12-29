import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { questionsApi } from '../api/endpoints';
import Layout from '../components/Layout';
import StatusBadge from '../components/ui/StatusBadge';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';

export default function QuestionsPage() {
  const { projectId } = useParams();
  const [questions, setQuestions] = useState([]);
  const [questionText, setQuestionText] = useState('');
  const [rationale, setRationale] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    questionsApi
      .list(projectId)
      .then((res) => setQuestions(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load questions.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleCreate = async (e) => {
    e.preventDefault();
    await questionsApi.create(projectId, {
      question_text: questionText,
      rationale: rationale || null,
      rank_order: questions.length + 1,
    });
    setQuestionText('');
    setRationale('');
    load();
  };

  const handleAnswer = async (id, answerText) => {
    await questionsApi.update(projectId, id, {
      answer_text: answerText,
      status: answerText ? 'answered' : 'unanswered',
    });
    load();
  };

  return (
    <Layout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">Question Management</h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Ranked clarification questions for resolving unclear and missing requirements.
      </p>

      <form
        onSubmit={handleCreate}
        className="rounded-2xl bg-white border border-slate-200 p-5 mb-6 space-y-3"
      >
        <input
          required
          value={questionText}
          onChange={(e) => setQuestionText(e.target.value)}
          placeholder="Clarification question for the client..."
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          value={rationale}
          onChange={(e) => setRationale(e.target.value)}
          placeholder="Why this matters (impact on scope/architecture)..."
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-teal-500 text-navy-950 font-bold text-xs"
        >
          Add Ranked Question
        </button>
      </form>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && questions.length === 0 && (
        <EmptyState title="No clarification questions yet" />
      )}
      {!loading && !error && questions.length > 0 && (
        <div className="space-y-3">
          {questions.map((q) => (
            <div key={q.id} className="rounded-xl bg-white border border-slate-200 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-teal-600">Rank #{q.rank_order}</span>
                <StatusBadge value={q.status} />
              </div>
              <p className="text-sm font-semibold text-navy-900">{q.question_text}</p>
              {q.rationale && <p className="text-xs text-navy-700/70">{q.rationale}</p>}
              <div className="pt-2">
                <input
                  defaultValue={q.answer_text || ''}
                  onBlur={(e) => handleAnswer(q.id, e.target.value)}
                  placeholder="Record client answer (auto-saves on blur)..."
                  className="w-full rounded-lg border border-slate-200 bg-cream-50 px-3 py-1.5 text-xs"
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
