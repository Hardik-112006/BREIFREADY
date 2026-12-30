import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import { useToast } from '../context/ToastContext';
import { useAsyncData } from '../hooks/useAsyncData';
import AppLayout from '../layouts/AppLayout';
import { errorMessage } from '../services/analysisService';
import { collaborationService } from '../services/portalService';

const weeks = (p) => (p.start_week === p.end_week ? `Week ${p.start_week}` : `Weeks ${p.start_week} to ${p.end_week}`);

export default function PlanPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [building, setBuilding] = useState(false);
  const { data, setData, loading, error, reload } = useAsyncData(
    () => collaborationService.getPlan(projectId).then((res) => res.data),
    [projectId]
  );
  const plan = data?.plan;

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

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Development plan</h1>
          <p className="text-sm text-navy-700">Built from the approved scope. Your client sees only the parts and their progress, not the hours.</p>
        </div>
        {data?.approved_version && (
          <Button disabled={building} onClick={build}>
            {building ? 'Planning...' : plan ? 'Rebuild plan' : 'Create plan'}
          </Button>
        )}
      </div>
      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && !plan && (
        <EmptyState
          title={data?.approved_version ? 'Ready to plan' : 'Waiting for approval'}
          description={
            data?.approved_version
              ? `Version ${data.approved_version} of the brief is approved.`
              : 'You can plan the work once the client approves the brief.'
          }
        />
      )}
      {plan && (
        <div className="space-y-4">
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
                        {phase.tasks.map((t) => (
                          <li key={t.requirement}>
                            <span className="font-semibold text-navy-900">{t.requirement}</span>
                            {t.task && <span className="block text-xs text-navy-700">{t.task}</span>}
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
    </AppLayout>
  );
}
