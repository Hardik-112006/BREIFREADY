import React, { useEffect, useMemo, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { ArrowRight, ExternalLink, Sparkles } from 'lucide-react';
import StatusBadge from '../components/ui/StatusBadge';
import Questionnaire from '../components/discovery/Questionnaire';
import ChangeRequests from '../components/portal/ChangeRequests';
import BriefDecision from '../components/portal/BriefDecision';
import FlowSteps from '../components/FlowSteps';
import FollowupList from '../components/portal/FollowupList';
import ProgressSteps from '../components/ProgressSteps';
import ShareLink from '../components/ShareLink';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { errorMessage } from '../services/analysisService';
import { discoveryService } from '../services/discoveryService';
import { collaborationService, portalService } from '../services/portalService';
import { projectService } from '../services/projectService';
import { formatDate } from '../utils/formatters';
import { inviteUrl } from '../utils/navigation';

function AccountBox({ portal, token, user, onClaim }) {
  const next = encodeURIComponent(`/client/${token}`);
  if (portal.is_client) return null;
  if (portal.client_linked) {
    return (
      <Card className="mb-6">
        <p className="text-sm text-navy-800">
          {user
            ? 'You are viewing this page. Only the linked client account can answer or approve.'
            : 'This project is linked to a client account. Sign in to answer or approve.'}
        </p>
        {!user && (
          <Link to={`/login?next=${next}`} className="mt-2 inline-block text-sm font-bold text-teal-700 underline">
            Sign in
          </Link>
        )}
      </Card>
    );
  }
  if (user && user.role !== 'client') {
    return (
      <Card className="mb-6">
        <p className="text-sm text-navy-800">This is what your client sees. Send them this link.</p>
      </Card>
    );
  }
  return (
    <Card className="mb-6">
      {user ? (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-navy-800">
            Add this project to your dashboard. After that, only you can answer and approve.
          </p>
          <Button variant="secondary" onClick={onClaim}>
            Add to my projects
          </Button>
        </div>
      ) : (
        <p className="text-sm text-navy-800">
          You do not need an account. To keep this project on your own dashboard,{' '}
          <Link to={`/register?role=client&next=${next}`} className="font-bold text-teal-700 underline">
            create a client account
          </Link>{' '}
          or{' '}
          <Link to={`/login?next=${next}`} className="font-bold text-teal-700 underline">
            sign in
          </Link>
          .
        </p>
      )}
    </Card>
  );
}

function ShareWithFreelancer({ portal, onChange }) {
  const { addToast } = useToast();
  const act = async (action) => {
    try {
      await action();
      await onChange();
    } catch (err) {
      addToast(errorMessage(err, 'Could not update the link. Try again.'), 'error');
    }
  };
  return (
    <Card
      title="Or share a link"
      subtitle="The first freelancer who accepts this link gets the brief and your answers."
    >
      {portal.invite_token ? (
        <div className="space-y-2">
          <ShareLink
            url={inviteUrl(portal.invite_token)}
            label="Freelancer link"
            message={`Project brief: ${portal.project_title}.`}
          />
          <Button variant="outline" onClick={() => act(() => collaborationService.cancelInvite(portal.project_id))}>
            Turn off link
          </Button>
        </div>
      ) : (
        <Button onClick={() => act(() => collaborationService.createInvite(portal.project_id))}>Create link</Button>
      )}
    </Card>
  );
}

/** The client's page: questions, follow-ups and the brief. Opens with the private link. */
export default function ClientDiscoveryPage() {
  const { token } = useParams();
  const { hash } = useLocation();
  const { user, loading: checkingSession } = useAuth();
  const { addToast } = useToast();
  const api = useMemo(() => discoveryService.forToken(token), [token]);
  const [portal, setPortal] = useState(null);
  const [error, setError] = useState('');
  const [running, setRunning] = useState(false);

  const load = () => {
    setError('');
    return portalService
      .get(token)
      .then((res) => setPortal(res.data))
      .catch((err) => setError(errorMessage(err, 'Could not open this page. Try again.')));
  };

  useEffect(() => {
    if (!checkingSession) load();
  }, [token, checkingSession, user?.id]);

  // Real-time synchronization: refresh when tab gains focus or every 5s while visible
  useEffect(() => {
    window.addEventListener('focus', load);
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') load();
    }, 5000);
    return () => {
      window.removeEventListener('focus', load);
      clearInterval(timer);
    };
  }, [token]);

  // "/client/<token>#brief" opens at that part of the page, for example from the dashboard.
  const loaded = Boolean(portal);
  useEffect(() => {
    if (loaded && hash) document.getElementById(hash.slice(1))?.scrollIntoView?.();
  }, [loaded, hash]);

  const update = async (request) => setPortal((await request).data);

  const claim = async () => {
    try {
      await update(portalService.claim(token));
      addToast('Added to your projects.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not add this project.'), 'error');
    }
  };

  const runAnalysis = async () => {
    setRunning(true);
    try {
      await projectService.runWorkflow(portal.project_id);
      await load();
      addToast('Done. See your next step at the top.');
      window.scrollTo?.({ top: 0 });
    } catch (err) {
      addToast(errorMessage(err, 'The analysis failed. Try again.'), 'error');
    } finally {
      setRunning(false);
    }
  };

  const download = async () => {
    try {
      await portalService.downloadBrief(token, `${portal.brief.title} v${portal.brief.version_number}`);
    } catch {
      addToast('Could not download the PDF. Try again.', 'error');
    }
  };

  const hasFollowups = portal && portal.followups.length + portal.scenarios.length > 0;
  const approved = portal?.brief?.status === 'approved';
  const isClientSide = portal?.can_edit && !(user && user.role !== 'client');
  const showFollowupForm =
    Boolean(portal?.followups_sent) && !portal?.followups_submitted && hasFollowups && !approved;

  const handleSubmitFollowups = async (comments) => {
    await update(portalService.submitFollowups(token, comments));
    addToast('Responses submitted. Waiting for freelancer review.');
  };

  const followups = showFollowupForm && (
    <FollowupList
      followups={portal.followups}
      scenarios={portal.scenarios}
      readOnly={!isClientSide}
      lockAnswered={approved}
      onSave={(item, answer, extra) =>
        update(portalService.answer(token, item.kind, item.id, answer, extra))
      }
      onSubmitAll={handleSubmitFollowups}
    />
  );

  const questionnaire = portal?.can_answer_questions && (
    <section>
      <p className="text-sm text-navy-700 mb-4">
        Up to 10 questions. Each one depends on your last answer. Choose "Not sure" if you do not know yet.
      </p>
      <Questionnaire
        api={api}
        readOnlyWhenComplete
        onState={(data) => {
          if (data.status !== portal.questionnaire_status) load();
        }}
        renderDone={({ complete, busy, error: sendError }) => (
          <Card title="That was the last question">
            <p className="text-sm text-navy-800 mb-4">Check your answers below. You cannot change them after sending.</p>
            {sendError && (
              <p role="alert" className="mb-3 text-sm font-medium text-rose-700">
                {sendError}
              </p>
            )}
            <Button disabled={busy} onClick={complete}>
              {busy ? 'Sending...' : 'Send answers'}
            </Button>
          </Card>
        )}
      />
    </section>
  );

  const matchCard = portal?.can_find_freelancer && (
    <Card title={portal.pending_freelancer ? `Waiting for ${portal.pending_freelancer}` : 'Find a freelancer'}>
      <p className="text-sm text-navy-800 mb-3">
        {portal.pending_freelancer
          ? 'They can accept or decline your request.'
          : 'See the three best matches for this project and ask one of them.'}
      </p>
      <Link
        to={`/find-freelancer/${portal.project_id}`}
        className="inline-flex items-center gap-2 rounded-xl bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800"
      >
        {portal.pending_freelancer ? 'See request' : 'See my matches'} <ArrowRight className="h-4 w-4" />
      </Link>
    </Card>
  );

  const waitingCard = !portal?.brief && !showFollowupForm && !portal?.can_find_freelancer && (
    <Card
      title={
        portal?.followups_submitted
          ? 'Responses Submitted – Waiting for Freelancer Review'
          : 'Sent – Waiting for Freelancer Response'
      }
      subtitle={
        portal?.followups_submitted
          ? 'Your answers and comments have been saved. Your freelancer is reviewing them and updating the brief.'
          : 'Your project request has been sent. Your freelancer will analyze it and send follow-up questions if needed.'
      }
    >
      {portal?.summary && <p className="text-sm text-navy-800">{portal.summary}</p>}
    </Card>
  );

  return (
    <div className="min-h-screen bg-cream-50">
      <main className="max-w-3xl mx-auto px-4 py-8 sm:py-12">
        {user && (
          <Link to="/dashboard" className="text-sm font-bold text-teal-700">
            Back to dashboard
          </Link>
        )}
        {error && <ErrorState message={error} onRetry={load} />}
        {!portal && !error && <LoadingState message="Opening your project..." />}
        {portal && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h1 className="text-2xl font-extrabold text-navy-900">{portal.project_title}</h1>
              <StatusBadge value={portal.workflow_status || 'Project Submitted'} />
            </div>
            <p className="text-sm text-navy-700 mt-1 mb-4">
              {portal.freelancer_name ? `Freelancer: ${portal.freelancer_name}` : 'No freelancer yet'}
            </p>
            {portal.delivery_status === 'sent' && portal.delivery_url && (
              <Card
                className="mb-4 border-lime-500/50 bg-lime-400/20"
                title="Project Delivered"
                subtitle="Your freelancer has completed the build and sent the live website."
                action={<StatusBadge value="sent" />}
              >
                <a
                  href={portal.delivery_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm font-bold text-teal-800 underline break-all"
                >
                  <ExternalLink className="h-4 w-4 shrink-0" /> {portal.delivery_url}
                </a>
              </Card>
            )}
            <div className="mb-4 rounded-2xl bg-white border border-slate-200 p-4">
              <FlowSteps steps={portal.steps} />
            </div>
            {portal.next_step.waiting_on === 'client' ? (
              <p className="mb-6 flex items-center gap-2 rounded-xl bg-navy-900 text-white px-4 py-3 text-sm font-semibold">
                <ArrowRight className="h-4 w-4 text-lime-400 shrink-0" /> Your next step: {portal.next_step.text}
              </p>
            ) : (
              <p className="mb-6 rounded-xl bg-cream-100 px-4 py-3 text-sm text-navy-800">
                {portal.next_step.waiting_on
                  ? `Nothing to do right now. ${portal.freelancer_name || 'The freelancer'} is working on the next step.`
                  : portal.next_step.text}
              </p>
            )}
            <AccountBox portal={portal} token={token} user={user} onClaim={claim} />

            <div className="space-y-6">
              {questionnaire}
              {portal.can_run_analysis && (
                <Card title={portal.brief ? 'Changed an answer?' : portal.analysed ? 'Create your brief' : 'Check your answers'}>
                  <p className="text-sm text-navy-800 mb-3">
                    {portal.brief
                      ? 'The brief below keeps your earlier answers. Create a new version to include the changes.'
                      : portal.analysed
                        ? 'Answer the follow-up questions below first. Anything you skip is listed as open in the brief.'
                        : 'The AI looks for gaps in your answers, and code checks its work against your words.'}
                  </p>
                  <Button disabled={running} onClick={runAnalysis}>
                    <Sparkles className="h-4 w-4" />
                    {running
                      ? 'Working, this can take a minute...'
                      : portal.brief
                        ? 'Create new version'
                        : portal.analysed
                          ? 'Create the brief'
                        : 'Check my answers with AI'}
                  </Button>
                </Card>
              )}
              {portal.can_request_change && (
                <div id="progress">
                  <Card title="Project progress">
                    {portal.progress.length > 0 ? (
                      <ProgressSteps phases={portal.progress} />
                    ) : (
                      <p className="text-sm text-navy-800">
                        {portal.freelancer_name || 'The freelancer'} is planning the work. The parts and their progress
                        will appear here.
                      </p>
                    )}
                    {portal.scope.length > 0 && (
                      <details className="mt-5 pt-4 border-t border-slate-100">
                        <summary className="cursor-pointer text-sm font-bold text-navy-900">
                          What you are getting ({portal.scope.length})
                        </summary>
                        <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-navy-800">
                          {portal.scope.map((title) => (
                            <li key={title}>{title}</li>
                          ))}
                        </ul>
                      </details>
                    )}
                  </Card>
                </div>
              )}
              {portal.can_request_change && (
                <div id="changes">
                  <ChangeRequests
                    changes={portal.changes}
                    canAct={isClientSide}
                    onRequest={(text) => update(portalService.requestChange(token, text))}
                    onDecide={(change, decision) => update(portalService.decideChange(token, change, decision))}
                  />
                </div>
              )}
              {approved && followups}
              {portal.brief && (
                <div id="brief">
                  <BriefDecision
                    key={portal.brief.id}
                    brief={portal.brief}
                    defaultName={portal.is_client ? user?.full_name || '' : portal.client_name}
                    nameLocked={portal.is_client}
                    canDecide={isClientSide}
                    onDecide={(data) => update(portalService.decide(token, portal.brief.id, data))}
                    onDownload={download}
                  />
                </div>
              )}
              {matchCard}
              {portal.can_invite && <ShareWithFreelancer portal={portal} onChange={load} />}
              {!approved && followups}
              {waitingCard}
              {portal.brief && portal.activity.length > 0 && (
                <Card title="What happened so far">
                  <ul className="space-y-2 text-sm">
                    {portal.activity.map((event) => (
                      <li key={`${event.at}-${event.text}`} className="flex justify-between gap-4">
                        <span className="text-navy-900 min-w-0 break-words">{event.text}</span>
                        <span className="text-xs text-navy-700 shrink-0">{formatDate(event.at)}</span>
                      </li>
                    ))}
                  </ul>
                </Card>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
