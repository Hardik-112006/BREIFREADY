import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { CheckCircle2, ExternalLink, Lock, Send } from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import { useAsyncData } from '../hooks/useAsyncData';
import AppLayout from '../layouts/AppLayout';
import { errorMessage } from '../services/analysisService';
import { collaborationService } from '../services/portalService';
import { projectService } from '../services/projectService';

const weeks = (p) => (p.start_week === p.end_week ? `Week ${p.start_week}` : `Weeks ${p.start_week} to ${p.end_week}`);

function isValidHttpUrl(value) {
  try {
    const parsed = new URL(value.trim());
    return parsed.protocol === 'http:' || parsed.protocol === 'https:';
  } catch {
    return false;
  }
}

export default function PlanPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [building, setBuilding] = useState(false);
  const [project, setProject] = useState(null);
  const [completing, setCompleting] = useState(false);
  const [sendingDelivery, setSendingDelivery] = useState(false);
  const [websiteUrl, setWebsiteUrl] = useState('');
  const [urlError, setUrlError] = useState('');
  const { data, setData, loading, error, reload } = useAsyncData(
    () => collaborationService.getPlan(projectId).then((res) => res.data),
    [projectId]
  );
  const plan = data?.plan;

  useEffect(() => {
    projectService
      .get(projectId)
      .then((res) => {
        setProject(res.data);
        if (res.data.delivery_url) setWebsiteUrl(res.data.delivery_url);
      })
      .catch(() => {});
  }, [projectId]);

  const build = async () => {
    setBuilding(true);
    try {
      const res = await collaborationService.buildPlan(projectId);
      setData(res.data);
      addToast(
        res.data.ai_error ? `${res.data.ai_error} Built-in rules were used.` : 'Development plan created.',
        res.data.ai_error ? 'info' : 'success'
      );
    } catch (err) {
      addToast(errorMessage(err, 'Could not create the plan. Try again.'), 'error');
    } finally {
      setBuilding(false);
    }
  };

  const setStatus = async (key, status) => {
    try {
      const res = await collaborationService.setPhaseStatus(projectId, key, status);
      setData(res.data);
      addToast('Progress updated. Your client can see it.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not update the progress. Try again.'), 'error');
    }
  };

  const toggleTask = async (key, taskIndex, done) => {
    try {
      const res = await collaborationService.setTaskDone(projectId, key, taskIndex, done);
      setData(res.data);
      addToast(done ? 'Task marked completed.' : 'Task marked pending.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not update the task. Try again.'), 'error');
    }
  };

  const handleCompleteBuild = async () => {
    setCompleting(true);
    try {
      const res = await collaborationService.completeBuild(projectId);
      setProject(res.data);
      addToast('Build marked as completed. You can now send the finished website URL to your client.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not mark build as completed.'), 'error');
    } finally {
      setCompleting(false);
    }
  };

  const handleSendDelivery = async (e) => {
    e.preventDefault();
    if (!isValidHttpUrl(websiteUrl)) {
      setUrlError('Enter a valid live website URL starting with http:// or https://');
      return;
    }
    setUrlError('');
    setSendingDelivery(true);
    try {
      const res = await collaborationService.deliverProject(projectId, websiteUrl.trim());
      setProject(res.data);
      addToast('Delivered website URL sent to client.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not send website URL to client.'), 'error');
    } finally {
      setSendingDelivery(false);
    }
  };

  const buildLocked = project ? !project.build_unlocked : !data?.approved_version;
  const allPlanTasksDone = Boolean(plan?.all_completed);

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Development Plan</h1>
          <p className="text-sm text-navy-700">Built from the approved scope. Your client sees only the parts and their progress, not the hours.</p>
        </div>
        {!buildLocked && data?.approved_version && (
          <div className="flex flex-wrap gap-2">
            <Button disabled={building} onClick={build}>
              {building ? 'Planning...' : plan ? 'Rebuild plan' : 'Create plan'}
            </Button>
            {!project?.build_completed && plan && (
              <Button
                variant="accent"
                disabled={!allPlanTasksDone || completing}
                title={
                  allPlanTasksDone
                    ? 'Mark the Build Plan as completed'
                    : 'Complete every Build Plan task and milestone first'
                }
                onClick={handleCompleteBuild}
              >
                <CheckCircle2 className="h-4 w-4" />
                {completing ? 'Marking...' : 'Mark Build Plan as Completed'}
              </Button>
            )}
          </div>
        )}
      </div>
      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && buildLocked && (
        <Card className="border-amber-300 bg-amber-50">
          <div className="flex items-start gap-3">
            <Lock className="h-5 w-5 text-amber-700 shrink-0 mt-0.5" />
            <div>
              <h2 className="text-base font-bold text-navy-900">Stage 04 – Build is Locked</h2>
              <p className="text-sm text-navy-800 mt-1">
                Development Plan and ScopeGuard remain locked until the client explicitly approves the final brief.
              </p>
            </div>
          </div>
        </Card>
      )}
      {!loading && !error && !buildLocked && !plan && (
        <EmptyState
          title="Ready to plan"
          description={`Version ${data?.approved_version} of the brief is approved.`}
        />
      )}
      {plan && (
        <div className="space-y-4">
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
              <div className="text-sm font-bold text-navy-900">
                Build Plan Progress: {plan.progress_percent ?? 0}%
              </div>
              <div className="flex gap-4 text-xs font-semibold text-navy-700">
                <span>Completed: {plan.completed_tasks ?? 0}</span>
                <span>Pending: {plan.pending_tasks ?? 0}</span>
              </div>
            </div>
            <div className="w-full h-2.5 rounded-full bg-slate-100 overflow-hidden">
              <div
                className="h-full bg-teal-500 transition-all duration-300"
                style={{ width: `${plan.progress_percent ?? 0}%` }}
              />
            </div>
            {!allPlanTasksDone && !project?.build_completed && (
              <p className="mt-2 text-xs text-amber-800 font-medium">
                Complete all {plan.pending_tasks ?? 0} remaining task(s) before marking the Build Plan as completed.
              </p>
            )}
          </Card>
          {plan.outdated && (
            <p role="alert" className="rounded-xl bg-amber-100 text-amber-900 px-4 py-3 text-sm font-semibold">
              The approved scope changed after this plan. Rebuild it. Your progress is kept.
            </p>
          )}
          <p className="text-sm text-navy-900">
            About <strong>{plan.total_hours} hours</strong> over <strong>{plan.total_weeks} weeks</strong>. This is an
            estimate from the effort table, not a quote.
          </p>
          <ol className="space-y-4">
            {plan.phases.map((phase) => (
              <li key={phase.key}>
                <Card
                  title={phase.title}
                  subtitle={`${weeks(phase)}, about ${phase.hours} hours`}
                  action={
                    <label className="text-xs font-semibold text-navy-900">
                      Progress{' '}
                      <select
                        aria-label={`Progress of ${phase.title}`}
                        value={phase.status || 'todo'}
                        onChange={(e) => setStatus(phase.key, e.target.value)}
                        className="ml-1 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm font-normal"
                      >
                        <option value="todo">Not started</option>
                        <option value="in_progress">In progress</option>
                        <option value="done">Finished</option>
                      </select>
                    </label>
                  }
                >
                  <div className="grid md:grid-cols-2 gap-6">
                    <div>
                      <h3 className="text-xs font-bold text-navy-900 mb-2">Work</h3>
                      <ul className="space-y-1 text-sm text-navy-800">
                        {phase.work.map((w) => (
                          <li key={w.item} className="flex justify-between gap-3">
                            <span>{w.item}</span>
                            <span className="tabular-nums shrink-0">{w.hours} h</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h3 className="text-xs font-bold text-navy-900 mb-2">Approved requirements</h3>
                      {phase.tasks.length === 0 && <p className="text-sm text-navy-700">None in this phase.</p>}
                      <ul className="space-y-2 text-sm">
                        {phase.tasks.map((t, taskIdx) => (
                          <li key={t.requirement}>
                            <label className="flex items-start gap-2.5 cursor-pointer">
                              <input
                                type="checkbox"
                                checked={Boolean(t.done)}
                                disabled={Boolean(project?.build_completed)}
                                onChange={(e) => toggleTask(phase.key, taskIdx, e.target.checked)}
                                className="mt-1 h-4 w-4 text-teal-600 rounded focus:ring-teal-500"
                              />
                              <span>
                                <span className={`font-semibold ${t.done ? 'line-through text-slate-500' : 'text-navy-900'}`}>
                                  {t.requirement}
                                </span>
                                {t.task && <span className="block text-xs text-navy-700">{t.task}</span>}
                              </span>
                            </label>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                  <p className="mt-4 pt-3 border-t border-slate-100 text-sm text-navy-800">
                    <strong>Done when:</strong> {phase.done_when}
                  </p>
                </Card>
              </li>
            ))}
          </ol>
        </div>
      )}
      {!loading && !error && !buildLocked && project?.build_completed && (
        <Card
          className="mt-6 border-teal-500/40"
          title="Website Delivery"
          subtitle="Build Plan completed. Send the finished website's live URL to your client."
          action={<StatusBadge value={project.delivery_status === 'sent' ? 'sent' : 'pending'} />}
        >
          <form onSubmit={handleSendDelivery} className="space-y-3" noValidate>
            <div>
              <label htmlFor="delivery-url" className="block text-xs font-semibold text-navy-900 mb-1">
                Website URL
              </label>
              <input
                id="delivery-url"
                type="url"
                value={websiteUrl}
                onChange={(e) => setWebsiteUrl(e.target.value)}
                placeholder="Enter finished website URL (https://...)"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              {urlError && <p className="mt-1 text-xs font-medium text-rose-600">{urlError}</p>}
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" disabled={sendingDelivery}>
                <Send className="h-4 w-4" />
                {sendingDelivery ? 'Sending...' : 'Send Website to Client'}
              </Button>
              {project.delivery_status === 'sent' && project.delivery_url && (
                <a
                  href={project.delivery_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-700 hover:underline"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> Open Delivered Website
                </a>
              )}
            </div>
          </form>
        </Card>
      )}
    </AppLayout>
  );
}
