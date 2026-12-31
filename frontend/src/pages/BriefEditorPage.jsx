import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Download, Handshake, Lock, Send, Unlock } from 'lucide-react';
import MutualUnderstandingGauge from '../components/MutualUnderstandingGauge';
import ShareLink from '../components/ShareLink';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage } from '../services/analysisService';
import { briefService } from '../services/briefService';
import { collaborationService } from '../services/portalService';
import { projectService } from '../services/projectService';
import { clientUrl } from '../utils/navigation';

export default function BriefEditorPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [briefs, setBriefs] = useState([]);
  const [project, setProject] = useState(null);
  const [title, setTitle] = useState('Structured Project Brief');
  const [content, setContent] = useState(
    '# Project Brief\n\n## Confirmed Scope\n- ...\n\n## Exclusions\n- ...'
  );
  const [score, setScore] = useState(0);
  const [generating, setGenerating] = useState(false);
  const [sentToken, setSentToken] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    Promise.all([briefService.list(projectId), projectService.get(projectId)])
      .then(([res, pRes]) => {
        setBriefs(res.data);
        setProject(pRes.data);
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
    try {
      await briefService.create(projectId, {
        title,
        content_markdown: content,
        mutual_understanding_score: Number(score) || 0,
      });
      addToast('New brief version saved.');
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not save brief version. Try again.'), 'error');
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      // Follow-up answers become requirements only when the AI check runs again.
      const project = await projectService.get(projectId);
      if (project.data.has_new_answers) await projectService.runWorkflow(projectId);
      else await analysisService.generateBrief(projectId);
      addToast('New brief version created from the checked requirements.');
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not generate the brief. Try again.'), 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleSend = async (brief) => {
    try {
      const { data } = await collaborationService.sendBrief(brief.id);
      setSentToken(data.share_token);
      addToast(`Version ${brief.version_number} was sent for approval.`);
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not send the brief. Try again.'), 'error');
    }
  };

  const handleDownload = async (brief) => {
    try {
      await collaborationService.downloadBrief(brief.id, `${brief.title} v${brief.version_number}`);
    } catch {
      addToast('Could not download the PDF. Try again.', 'error');
    }
  };

  const handleToggleLock = async (brief) => {
    try {
      if (brief.is_locked) {
        await collaborationService.unlockBrief(brief.id);
        addToast(`Version ${brief.version_number} unlocked.`);
      } else {
        await collaborationService.lockBrief(brief.id);
        addToast(`Version ${brief.version_number} locked.`);
      }
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not update lock state.'), 'error');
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
          {generating ? 'Generating, this can take a minute...' : 'Generate brief'}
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
      {!loading && !error && project?.stage_gates?.stage2_unlocked === false && (
        <Card className="mb-6 border-amber-300 bg-amber-50">
          <p className="text-sm font-bold text-navy-900">Stage 02 – Brief &amp; Approval is Locked</p>
          <p className="text-xs text-navy-800 mt-1">
            Complete Step 1 (Requirement Analysis, Initial &amp; Follow-up Question Rounds, ScenarioStress, and Verification) before preparing the final brief.
          </p>
        </Card>
      )}
      {!loading && !error && (
        <div className="space-y-6">
          <MutualUnderstandingGauge score={score} />

          {briefs[0]?.is_locked && (
            <div className="mb-4 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-navy-900">
              {briefs[0].status === 'approved'
                ? 'This brief is approved and permanently locked.'
                : briefs[0].status === 'sent'
                  ? 'This brief version has been sent to the client and is locked. Save a new version if changes are requested.'
                  : 'The latest draft version is locked. Unlock it in Saved Versions below to edit, or save a new version.'}
            </div>
          )}

          <Card>
            <form onSubmit={handleSaveVersion} className="space-y-4">
              <div className="grid md:grid-cols-3 gap-4">
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold text-navy-900 mb-1">
                    Brief Title
                  </label>
                  <input
                    required
                    disabled={Boolean(briefs[0]?.is_locked && briefs[0]?.status !== 'draft')}
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-100"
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
                    disabled={Boolean(briefs[0]?.is_locked && briefs[0]?.status !== 'draft')}
                    value={score}
                    onChange={(e) => setScore(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-100"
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
                  disabled={Boolean(briefs[0]?.is_locked && briefs[0]?.status !== 'draft')}
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono disabled:bg-slate-100"
                />
              </div>
              <Button type="submit" disabled={Boolean(briefs[0]?.status === 'approved')}>
                Save New Brief Version
              </Button>
            </form>
          </Card>

          {sentToken && (
            <Card title="Send this link to your client" subtitle="They can read, approve or ask for changes there.">
              <ShareLink url={clientUrl(sentToken)} label="Client link" message="Your project brief is ready to approve:" />
            </Card>
          )}

          {briefs.length > 0 && (
            <Card title="Saved Versions" subtitle="A version is locked once your client can see it.">
              <div className="space-y-2">
                {briefs.map((b, index) => (
                  <div
                    key={b.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-cream-50 px-4 py-2.5 text-sm"
                  >
                    <span className="font-semibold text-navy-900">
                      v{b.version_number} — {b.title}
                    </span>
                    <div className="flex flex-wrap items-center gap-3">
                      <span className="text-xs text-navy-700">
                        Score: {b.mutual_understanding_score}%
                      </span>
                      <StatusBadge value={b.status} />
                      <Button variant="outline" onClick={() => handleDownload(b)}>
                        <Download className="h-4 w-4" /> PDF
                      </Button>
                      <Button
                        variant="outline"
                        disabled={b.status === 'approved' || b.status === 'sent'}
                        onClick={() => handleToggleLock(b)}
                        title={
                          b.status === 'approved' || b.status === 'sent'
                            ? 'Approved or sent briefs stay locked'
                            : b.is_locked
                              ? 'Unlock draft'
                              : 'Lock draft'
                        }
                      >
                        {b.is_locked ? <Lock className="h-4 w-4 text-amber-600" /> : <Unlock className="h-4 w-4" />}
                        {b.is_locked ? 'Locked' : 'Lock'}
                      </Button>
                      {index === 0 && b.status === 'draft' && (
                        <Button onClick={() => handleSend(b)}>
                          <Send className="h-4 w-4" /> Send to client
                        </Button>
                      )}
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
