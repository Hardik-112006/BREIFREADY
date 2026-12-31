import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import ShareLink from '../components/ShareLink';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage, sourceMessage } from '../services/analysisService';
import { discoveryService } from '../services/discoveryService';
import { collaborationService } from '../services/portalService';
import { projectService } from '../services/projectService';
import { questionService } from '../services/requirementService';
import { clientUrl } from '../utils/navigation';

export default function QuestionsPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [project, setProject] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [questionText, setQuestionText] = useState('');
  const [rationale, setRationale] = useState('');
  const [generating, setGenerating] = useState(false);
  const [sentToken, setSentToken] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    Promise.all([questionService.list(projectId), projectService.get(projectId)])
      .then(([qRes, pRes]) => {
        setQuestions(qRes.data);
        setProject(pRes.data);
      })
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load questions.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (questionText.trim().length < 3) return;
    try {
      await questionService.create(projectId, {
        question_text: questionText,
        rationale: rationale || null,
        rank_order: questions.length + 1,
      });
      const { data } = await discoveryService.share(projectId);
      setSentToken(data.share_token);
    } catch (err) {
      addToast(errorMessage(err, 'Could not add the question. Try again.'), 'error');
      return;
    }
    addToast('Question added. Your client can see it on their page now.');
    setQuestionText('');
    setRationale('');
    load();
  };

  const handleAnswer = async (id, answerText) => {
    if (answerText === (questions.find((q) => q.id === id)?.answer_text || '')) return;
    await questionService.update(projectId, id, {
      answer_text: answerText,
      status: answerText ? 'answered' : 'unanswered',
    });
    addToast('Answer saved.');
    load();
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const { data } = await analysisService.generateQuestions(projectId);
      setSentToken('');
      addToast(sourceMessage(data), 'info');
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not generate questions. Try again.'), 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleSend = async () => {
    try {
      const { data } = await collaborationService.sendFollowups(projectId);
      setSentToken(data.share_token);
      addToast('Your client can now see these questions.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not send the questions. Try again.'), 'error');
    }
  };

  const handleRunScenarioStress = async () => {
    try {
      const { data } = await collaborationService.markScenarioTested(projectId);
      setProject(data);
      addToast('Initial ScenarioStress test completed.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not run ScenarioStress.'), 'error');
    }
  };

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Question Manager</h1>
          <p className="text-sm text-navy-700">
            Questions you add appear on the client page at once. Run ScenarioStress before sending AI questions.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={handleRunScenarioStress}>
            {project?.scenario_tested ? 'ScenarioStress Tested ✓' : 'Run ScenarioStress'}
          </Button>
          <Button variant="accent" onClick={handleGenerate} disabled={generating}>
            {generating ? 'Generating...' : 'Generate questions'}
          </Button>
          <Button onClick={handleSend} disabled={generating || questions.length === 0}>
            Send to client
          </Button>
        </div>
      </div>
      {project && !project.scenario_tested && questions.length > 0 && (
        <div className="mb-4 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs font-semibold text-amber-900 flex flex-wrap items-center justify-between gap-2">
          <span>Recommended: Run the initial ScenarioStress test before sending questions to the client.</span>
          <Link to={`/projects/${projectId}/scenarios`} className="underline font-bold">
            Open ScenarioStress →
          </Link>
        </div>
      )}
      {project?.stage_gates?.stage2_unlocked === false && (
        <Card className="mb-6 border-amber-300 bg-amber-50">
          <p className="text-sm font-bold text-navy-900">Stage 02 – Follow-up Questions is Locked</p>
          <p className="text-xs text-navy-800 mt-1">
            Complete Stage 01 (Requirement Analysis) first before generating or sending follow-up questions.
          </p>
        </Card>
      )}
      {sentToken && (
        <Card className="mb-6" title="On the client page" subtitle="Send this link to your client. It is the same link as before.">
          <ShareLink
            url={clientUrl(sentToken)}
            label="Client link"
            message="A few follow-up questions about your project:"
          />
        </Card>
      )}

      <Card className="mb-6">
        <form onSubmit={handleCreate} className="space-y-3">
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
          <Button type="submit">Add question for client</Button>
        </form>
      </Card>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && questions.length === 0 && (
        <EmptyState title="No clarification questions yet" />
      )}
      {!loading && !error && questions.length > 0 && (
        <div className="space-y-3">
          {questions.map((q) => (
            <Card key={q.id}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-bold text-teal-600">Rank #{q.rank_order}</span>
                <StatusBadge value={q.status} />
              </div>
              <p className="text-sm font-semibold text-navy-900">{q.question_text}</p>
              {q.rationale && <p className="text-xs text-navy-700/70 mt-1">{q.rationale}</p>}
              <div className="pt-3">
                <input
                  defaultValue={q.answer_text || ''}
                  onBlur={(e) => handleAnswer(q.id, e.target.value)}
                  placeholder="Record client answer (auto-saves on blur)..."
                  className="w-full rounded-lg border border-slate-200 bg-cream-50 px-3 py-1.5 text-xs"
                />
              </div>
            </Card>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
