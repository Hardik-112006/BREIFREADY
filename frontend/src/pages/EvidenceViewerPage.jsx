import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { AlertTriangle, Plus, Quote } from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import FormField from '../components/ui/FormField';
import Modal from '../components/ui/Modal';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { evidenceService, requirementService } from '../services/requirementService';
import { validateRequired } from '../utils/validators';

export default function EvidenceViewerPage() {
  const { projectId } = useParams();
  const { addToast } = useToast();
  const [evidence, setEvidence] = useState([]);
  const [requirements, setRequirements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    requirement_id: '',
    quote_text: '',
    source_reference: '',
    vague_terms: '',
    has_contradiction: false,
  });
  const [formError, setFormError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [evRes, reqRes] = await Promise.all([
        evidenceService.list(projectId),
        requirementService.list(projectId),
      ]);
      setEvidence(evRes.data);
      setRequirements(reqRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load evidence quotations.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [projectId]);

  const reqMap = Object.fromEntries(requirements.map((r) => [r.id, r]));

  const handleSubmit = async (e) => {
    e.preventDefault();
    const err = validateRequired(form.quote_text, 'Client quote', 2);
    if (err) {
      setFormError(err);
      return;
    }
    setFormError('');
    try {
      await evidenceService.create(projectId, {
        requirement_id: form.requirement_id ? Number(form.requirement_id) : null,
        quote_text: form.quote_text,
        source_reference: form.source_reference || null,
        vague_terms: form.vague_terms || null,
        has_contradiction: form.has_contradiction,
      });
      addToast('Evidence quotation linked.');
      setModalOpen(false);
      setForm({
        requirement_id: '',
        quote_text: '',
        source_reference: '',
        vague_terms: '',
        has_contradiction: false,
      });
      load();
    } catch (errApi) {
      addToast(errApi.response?.data?.detail || 'Failed to save evidence.', 'error');
    }
  };

  return (
    <AppLayout>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Evidence Viewer</h1>
          <p className="text-sm text-navy-700/70">
            Exact client quotations, flagged vague language, and contradiction checks.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Add Evidence Quote
        </Button>
      </div>

      {loading && <LoadingState message="Loading evidence quotations..." />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && evidence.length === 0 && (
        <EmptyState
          title="No evidence quotations yet"
          description="Attach exact quotes from client emails or calls to back up requirements."
          action={<Button onClick={() => setModalOpen(true)}>Attach First Quote</Button>}
        />
      )}

      {!loading && !error && evidence.length > 0 && (
        <div className="space-y-4">
          {evidence.map((ev) => {
            const linkedReq = ev.requirement_id ? reqMap[ev.requirement_id] : null;
            return (
              <Card key={ev.id}>
                <div className="flex flex-wrap items-start justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2 text-xs font-semibold text-teal-700">
                    <Quote className="h-4 w-4" />
                    <span>{ev.source_reference || 'Client Message'}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    {ev.has_contradiction && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-100 text-rose-800 border border-rose-300">
                        <AlertTriangle className="h-3 w-3" /> Contradiction
                      </span>
                    )}
                    <StatusBadge value={ev.status} />
                  </div>
                </div>
                <blockquote className="text-sm italic text-navy-900 bg-cream-50 border-l-4 border-teal-500 p-3 rounded-r-lg">
                  &ldquo;{ev.quote_text}&rdquo;
                </blockquote>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-navy-700/80">
                  <span>
                    Linked Requirement:{' '}
                    <strong className="text-navy-900">
                      {linkedReq ? linkedReq.title : 'Unlinked'}
                    </strong>
                  </span>
                  {ev.vague_terms && (
                    <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-900 font-medium">
                      Vague terms: {ev.vague_terms}
                    </span>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Modal open={modalOpen} title="Attach Client Evidence Quote" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <FormField label="Linked Requirement (optional)" htmlFor="ev-req">
            <select
              id="ev-req"
              value={form.requirement_id}
              onChange={(e) => setForm({ ...form, requirement_id: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Unlinked</option>
              {requirements.map((r) => (
                <option key={r.id} value={r.id}>
                  #{r.id} — {r.title}
                </option>
              ))}
            </select>
          </FormField>
          <FormField label="Exact Client Quote" htmlFor="ev-quote" error={formError}>
            <textarea
              id="ev-quote"
              rows={3}
              value={form.quote_text}
              onChange={(e) => setForm({ ...form, quote_text: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Paste exact sentence from client..."
            />
          </FormField>
          <div className="grid grid-cols-2 gap-3">
            <FormField label="Source Reference" htmlFor="ev-src">
              <input
                id="ev-src"
                value={form.source_reference}
                onChange={(e) => setForm({ ...form, source_reference: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="Email #1"
              />
            </FormField>
            <FormField label="Vague Terms" htmlFor="ev-vague">
              <input
                id="ev-vague"
                value={form.vague_terms}
                onChange={(e) => setForm({ ...form, vague_terms: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="fast, modern"
              />
            </FormField>
          </div>
          <label className="flex items-center gap-2 text-xs font-semibold text-navy-900">
            <input
              type="checkbox"
              checked={form.has_contradiction}
              onChange={(e) => setForm({ ...form, has_contradiction: e.target.checked })}
            />
            Flag potential contradiction
          </label>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Evidence</Button>
          </div>
        </form>
      </Modal>
    </AppLayout>
  );
}
