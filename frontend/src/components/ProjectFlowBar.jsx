import React, { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Clock, Lock } from 'lucide-react';
import { useToast } from '../context/ToastContext';
import { errorMessage } from '../services/analysisService';
import { collaborationService } from '../services/portalService';
import { projectService } from '../services/projectService';
import { pageForStep } from '../utils/flow';
import Button from './ui/Button';
import StatusBadge from './ui/StatusBadge';

/** Shown on every workspace page with the 3 sequential stages and Step 1 completion checklist. */
export default function ProjectFlowBar({ projectId }) {
  const [project, setProject] = useState(null);
  const [verifying, setVerifying] = useState(false);
  const { pathname } = useLocation();
  const { addToast } = useToast();

  useEffect(() => {
    let active = true;
    const load = () =>
      projectService
        .get(projectId)
        .then((res) => active && setProject(res.data))
        .catch(() => {});
    load();
    window.addEventListener('briefready:changed', load);
    return () => {
      active = false;
      window.removeEventListener('briefready:changed', load);
    };
  }, [projectId]);

  if (!project) return null;

  const gates = project.stage_gates || {};
  const checklist = gates.step1_checklist || {};
  const stage1Done = Boolean(gates.stage1_done);
  const stage2Unlocked = Boolean(gates.stage2_unlocked);
  const stage2Done = Boolean(gates.stage2_done);
  const stage3Unlocked = Boolean(project.build_unlocked || gates.stage3_unlocked);

  const stages = [
    {
      num: 1,
      title: 'Requirement Analysis',
      status: stage1Done ? 'Completed' : 'In Progress',
      to: `/projects/${projectId}/requirements`,
      locked: false,
    },
    {
      num: 2,
      title: 'Brief & Approval',
      status: stage2Done ? 'Completed' : stage2Unlocked ? 'In Progress' : 'Locked',
      to: `/projects/${projectId}/brief`,
      locked: !stage2Unlocked,
    },
    {
      num: 3,
      title: 'Build',
      status: project.build_completed ? 'Completed' : stage3Unlocked ? 'In Progress' : 'Locked',
      to: `/projects/${projectId}/plan`,
      locked: !stage3Unlocked,
    },
  ];

  const remaining = [];
  if (!checklist.has_requirements) remaining.push('Run Requirement Analysis');
  if (!checklist.initial_scenario_tested) remaining.push('Run ScenarioStress');
  if (!checklist.round1_completed) remaining.push('Complete Initial 10-question round with client');
  if (!checklist.round2_completed) remaining.push('Complete Follow-up question round with client');

  const canVerifyStep1 =
    !stage1Done &&
    checklist.has_requirements &&
    checklist.initial_scenario_tested &&
    checklist.round1_completed &&
    checklist.round2_completed;

  const handleVerifyStep1 = async () => {
    setVerifying(true);
    try {
      const { data } = await collaborationService.verifyStep1(projectId);
      setProject(data);
      addToast('Step 1 verified. Brief & Approval is now unlocked.');
    } catch (err) {
      addToast(errorMessage(err, 'Complete all Step 1 requirements before verifying.'), 'error');
    } finally {
      setVerifying(false);
    }
  };

  const next = project.next_step || {};
  const target = `/projects/${projectId}/${next.page || pageForStep(next.step)}`;

  return (
    <section aria-label="Project progress" className="mb-6 rounded-2xl bg-white border border-slate-200 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-bold text-navy-900">
          {project.title} <span className="font-normal text-navy-700">for {project.client_name}</span>
        </p>
        <StatusBadge value={project.workflow_status || project.status} />
      </div>

      <ol aria-label="Sequential project stages" className="grid sm:grid-cols-3 gap-2">
        {stages.map((s) => {
          const badgeStyle =
            s.status === 'Completed'
              ? 'bg-teal-50 text-teal-800 border-teal-200'
              : s.status === 'In Progress'
                ? 'bg-navy-900 text-white border-navy-900'
                : 'bg-slate-100 text-slate-600 border-slate-200';
          const Icon = s.status === 'Completed' ? CheckCircle2 : s.status === 'Locked' ? Lock : Clock;
          const card = (
            <div className={`rounded-xl border px-3 py-2.5 flex items-center justify-between gap-2 ${badgeStyle}`}>
              <span className="text-xs font-bold">
                {s.num}. {s.title}
              </span>
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold">
                <Icon className="h-3.5 w-3.5" /> {s.status}
              </span>
            </div>
          );
          return (
            <li key={s.num}>
              {s.locked ? card : <Link to={s.to} className="block hover:opacity-95">{card}</Link>}
            </li>
          );
        })}
      </ol>

      {!stage1Done && (
        <div className="rounded-xl bg-amber-50 border border-amber-200 px-3 py-2.5 flex flex-wrap items-center justify-between gap-3">
          <div className="text-xs text-navy-900">
            <span className="font-bold">Step 1 in progress: </span>
            {remaining.length > 0
              ? `Remaining: ${remaining.join(' · ')}`
              : 'All rounds complete. Verify Step 1 to unlock Brief & Approval.'}
          </div>
          {canVerifyStep1 && (
            <Button size="sm" variant="accent" disabled={verifying} onClick={handleVerifyStep1}>
              {verifying ? 'Verifying...' : 'Verify & Complete Step 1'}
            </Button>
          )}
        </div>
      )}

      {next.text && (
        <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs">
          <p className="text-navy-900">
            <strong>{next.waiting_on === 'client' ? 'Waiting for the client:' : 'Next:'}</strong> {next.text}
          </p>
          {next.waiting_on !== null && pathname !== target && !stages[1].locked && (
            <Link to={target} className="inline-flex items-center gap-1 font-bold text-teal-700 hover:underline">
              Go to this step <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          )}
        </div>
      )}
    </section>
  );
}
