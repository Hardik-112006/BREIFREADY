import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Handshake } from 'lucide-react';
import MutualUnderstandingGauge from '../components/MutualUnderstandingGauge';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage } from '../services/analysisService';
import { briefService } from '../services/briefService';

export default function BriefEditorPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [briefs, setBriefs] = useState([]);
  const [title, setTitle] = useState('Structured Project Brief');
  const [content, setContent] = useState(
    '# Project Brief\n\n## Confirmed Scope\n- ...\n\n## Exclusions\n- ...'
  );
  const [score, setScore] = useState(0);
  const [generating, setGenerating] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    briefService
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
    await briefService.create(projectId, {
      title,
      content_markdown: content,
      mutual_understanding_score: Number(score) || 0,
    });
    addToast('New brief version saved.');
    load();
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await analysisService.generateBrief(projectId);
      addToast('New brief version created from the checked requirements.');
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not generate the brief. Try again.'), 'error');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Brief Editor</h1>
          <p className="text-sm text-navy-700/70">
            Edit the structured project brief and create versioned snapshots for sign-off.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
        <Button variant="accent" onClick={handleGenerate} disabled={generating}>
          {generating ? 'Generating...' : 'Generate brief'}
        </Button>
        <Link
          to={`/projects/${projectId}/understanding`}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-300 bg-white text-xs font-bold text-navy-900 hover:bg-cream-50"
        >
          <Handshake className="h-3.5 w-3.5 text-teal-600" /> Mutual Understanding
        </Link>
        </div>
      </div>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && (
        <div className="space-y-6">
          <MutualUnderstandingGauge score={score} />

          <Card>
            <form onSubmit={handleSaveVersion} className="space-y-4">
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
                  rows={22}
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono"
                />
              </div>
              <Button type="submit">Save New Brief Version</Button>
            </form>
          </Card>

          {briefs.length > 0 && (
            <Card title="Saved Versions">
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
            </Card>
          )}
        </div>
      )}
    </AppLayout>
  );
}
