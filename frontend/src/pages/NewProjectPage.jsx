import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { projectsApi } from '../api/endpoints';
import Layout from '../components/Layout';

export default function NewProjectPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: '',
    client_name: '',
    client_email: '',
    summary: '',
    raw_content: '',
    source_type: 'email',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const projRes = await projectsApi.create({
        title: form.title,
        client_name: form.client_name,
        client_email: form.client_email || null,
        summary: form.summary || null,
      });
      const projectId = projRes.data.id;
      if (form.raw_content.trim().length >= 5) {
        await projectsApi.createRequest(projectId, {
          source_type: form.source_type,
          raw_content: form.raw_content,
          sender_name: form.client_name,
        });
      }
      navigate(`/projects/${projectId}/requirements`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not create project.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout>
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-extrabold text-navy-900 mb-1">New Project & Request</h1>
        <p className="text-sm text-navy-700/70 mb-6">
          Capture client details and paste their initial email, chat, or notes.
        </p>

        {error && (
          <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-xs text-red-700">
            {error}
          </div>
        )}

        <form
          onSubmit={handleSubmit}
          className="rounded-2xl bg-white border border-slate-200 p-6 space-y-4"
        >
          <div>
            <label className="block text-xs font-semibold text-navy-900 mb-1">Project Title</label>
            <input
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Customer Portal Modernization"
            />
          </div>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-navy-900 mb-1">Client Name</label>
              <input
                required
                value={form.client_name}
                onChange={(e) => setForm({ ...form, client_name: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="Acme Corp"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-navy-900 mb-1">
                Client Email (optional)
              </label>
              <input
                type="email"
                value={form.client_email}
                onChange={(e) => setForm({ ...form, client_email: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="client@acmecorp.com"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-navy-900 mb-1">Summary</label>
            <input
              value={form.summary}
              onChange={(e) => setForm({ ...form, summary: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Short overview of project goals"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-navy-900 mb-1">
              Initial Client Request (optional)
            </label>
            <textarea
              rows={5}
              value={form.raw_content}
              onChange={(e) => setForm({ ...form, raw_content: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Paste raw client email, Slack thread, or meeting notes..."
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="px-5 py-2.5 rounded-xl bg-teal-500 text-navy-950 font-bold text-sm hover:bg-teal-400 disabled:opacity-60"
          >
            {submitting ? 'Creating...' : 'Create Project'}
          </button>
        </form>
      </div>
    </Layout>
  );
}
