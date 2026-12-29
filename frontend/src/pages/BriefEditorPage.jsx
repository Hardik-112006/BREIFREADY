import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { briefsApi } from '../api/endpoints';
import Layout from '../components/Layout';
import MutualUnderstandingGauge from '../components/MutualUnderstandingGauge';
import StatusBadge from '../components/ui/StatusBadge';
import { ErrorState, LoadingState } from '../components/ui/States';

export default function BriefEditorPage() {
  const { projectId } = useParams();
  const [briefs, setBriefs] = useState([]);
  const [title, setTitle] = useState('Structured Project Brief');
  const [content, setContent] = useState(
    '# Project Brief\n\n## Confirmed Scope\n- ...\n\n## Exclusions\n- ...'
  );
  const [score, setScore] = useState(80);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    briefsApi
      .list(projectId)
      .then((res) => {
        setBriefs(res.data);
        if (res.data.length > 0) {
          setTitle(res.data[0].title);
          setContent(res.data[0].content_markdown);
          setScore(res.data[0].mutual_understanding_score);
        }
      })
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load briefs.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleSaveVersion = async (e) => {
    e.preventDefault();
    await briefsApi.create(projectId, {
      title,
      content_markdown: content,
      mutual_understanding_score: Number(score) || 0,
    });
    load();
  };

  return (
    <Layout>
      <h1 className="text-2xl font-extrabold text-navy-900 mb-1">
        Project Brief Editor & Mutual Understanding
      </h1>
      <p className="text-sm text-navy-700/70 mb-6">
        Edit the structured brief and track expectation alignment before client sign-off.
      </p>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="space-y-6">
          <MutualUnderstandingGauge score={score} />

          <form
            onSubmit={handleSaveVersion}
            className="rounded-2xl bg-white border border-slate-200 p-6 space-y-4"
          >
            <div className="grid md:grid-cols-3 gap-4">
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-navy-900 mb-1">
                  Brief Title
                </label>
                <input
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-navy-900 mb-1">
                  Mutual Understanding (%)
                </label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={score}
                  onChange={(e) => setScore(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-navy-900 mb-1">
                Brief Content (Markdown)
              </label>
              <textarea
                required
                rows={10}
                value={content}
                onChange={(e) => setContent(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono"
              />
            </div>
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl bg-teal-500 text-navy-950 font-bold text-sm hover:bg-teal-400"
            >
              Save New Brief Version
            </button>
          </form>

          {briefs.length > 0 && (
            <div className="rounded-2xl bg-white border border-slate-200 p-5">
              <h2 className="text-sm font-bold text-navy-900 mb-3">Saved Versions</h2>
              <div className="space-y-2">
                {briefs.map((b) => (
                  <div
                    key={b.id}
                    className="flex items-center justify-between rounded-lg bg-cream-50 px-4 py-2.5 text-sm"
                  >
                    <span className="font-semibold text-navy-900">
                      v{b.version_number} — {b.title}
                    </span>
                    <div className="flex items-center gap-3">
                      <span className="text-xs text-navy-700">
                        Score: {b.mutual_understanding_score}%
                      </span>
                      <StatusBadge value={b.status} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </Layout>
  );
}
