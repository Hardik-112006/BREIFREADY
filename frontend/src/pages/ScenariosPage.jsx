import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import FormField from '../components/ui/FormField';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { analysisService, errorMessage, sourceMessage } from '../services/analysisService';
import { scenarioService } from '../services/requirementService';
import { validateRequired } from '../utils/validators';

const DEFAULT_OPTIONS = [
  'Handle gracefully with retry & user notice',
  'Block action and require manual admin review',
  'Defer to Phase 2 / out of initial MVP scope',
];

function optionsFor(scenario) {
  try {
    const options = JSON.parse(scenario.available_options);
    if (Array.isArray(options) && options.length > 0) return options;
  } catch {
    // Older or hand-written scenarios may have no option list.
  }
  return DEFAULT_OPTIONS;
}

export default function ScenariosPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [scenarios, setScenarios] = useState([]);
  const [form, setForm] = useState({
    title: '',
    scenario_prompt: '',
    edge_case_category: 'concurrency',
    risk_level: 'medium',
  });
  const [errors, setErrors] = useState({});
  const [generating, setGenerating] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    scenarioService
      .list(projectId)
      .then((res) => setScenarios(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load scenarios.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const handleAdd = async (e) => {
    e.preventDefault();
    const nextErrors = {
      title: validateRequired(form.title, 'Scenario title', 2),
      scenario_prompt: validateRequired(form.scenario_prompt, 'Scenario prompt', 5),
    };
    if (nextErrors.title || nextErrors.scenario_prompt) {
      setErrors(nextErrors);
      return;
    }
    setErrors({});
    await scenarioService.create(projectId, form);
    addToast('Scenario added.');
    setForm({ title: '', scenario_prompt: '', edge_case_category: 'concurrency', risk_level: 'medium' });
    load();
  };

  const handleDecision = async (scenarioId, choice) => {
    await scenarioService.update(projectId, scenarioId, {
      client_decision: choice,
      status: 'decided',
    });
    addToast('Client scenario decision saved.');
    load();
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const { data } = await analysisService.generateScenarios(projectId);
      addToast(sourceMessage(data), 'info');
      load();
    } catch (err) {
      addToast(errorMessage(err, 'Could not generate scenarios. Try again.'), 'error');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">ScenarioStress</h1>
          <p className="text-sm text-navy-700">
            Edge cases as multiple-choice questions, to surface hidden assumptions.
          </p>
        </div>
        <Button variant="accent" onClick={handleGenerate} disabled={generating}>
          {generating ? 'Generating...' : 'Generate scenarios'}
        </Button>
      </div>

      <Card className="mb-6">
        <form onSubmit={handleAdd} className="space-y-3">
          <div className="grid md:grid-cols-3 gap-3">
            <FormField label="Scenario Title" htmlFor="sc-title" error={errors.title}>
              <input
                id="sc-title"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="Payment Webhook Timeout"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </FormField>
            <FormField label="Category" htmlFor="sc-cat">
              <input
                id="sc-cat"
                value={form.edge_case_category}
                onChange={(e) => setForm({ ...form, edge_case_category: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </FormField>
            <FormField label="Risk Level" htmlFor="sc-risk">
              <select
                id="sc-risk"
                value={form.risk_level}
                onChange={(e) => setForm({ ...form, risk_level: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="low">Low Risk</option>
                <option value="medium">Medium Risk</option>
                <option value="high">High Risk</option>
                <option value="critical">Critical Risk</option>
              </select>
            </FormField>
          </div>
          <FormField label="Edge-Case Question" htmlFor="sc-prompt" error={errors.scenario_prompt}>
            <textarea
              id="sc-prompt"
              rows={2}
              value={form.scenario_prompt}
              onChange={(e) => setForm({ ...form, scenario_prompt: e.target.value })}
              placeholder="What should happen if a payment confirmation arrives 5 minutes late?"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </FormField>
          <Button type="submit">Add Scenario</Button>
        </form>
      </Card>

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && scenarios.length === 0 && (
        <EmptyState title="No edge-case scenarios yet" />
      )}
      {!loading && !error && scenarios.length > 0 && (
        <div className="grid md:grid-cols-2 gap-4">
          {scenarios.map((sc) => (
            <Card key={sc.id}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold uppercase text-teal-600">
                  {sc.edge_case_category}
                </span>
                <StatusBadge value={sc.risk_level} />
              </div>
              <h3 className="text-sm font-bold text-navy-900">{sc.title}</h3>
              <p className="text-xs text-navy-700/80 mt-1 mb-3">{sc.scenario_prompt}</p>
              <div className="space-y-1.5">
                {optionsFor(sc).map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => handleDecision(sc.id, opt)}
                    className={`w-full text-left px-3 py-2 rounded-lg text-xs border transition ${
                      sc.client_decision === opt
                        ? 'bg-teal-500/15 border-teal-500 text-navy-900 font-semibold'
                        : 'bg-cream-50 border-slate-200 text-navy-700 hover:border-teal-400'
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
