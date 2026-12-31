import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import FormField from '../components/ui/FormField';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { authService } from '../services/authService';
import { collaborationService } from '../services/portalService';
import { projectService } from '../services/projectService';
import { validateEmail, validateRequired } from '../utils/validators';

export default function NewProjectPage() {
  const navigate = useNavigate();
  const { addToast } = useToast();
  const { user } = useAuth();
  const isClient = user?.role === 'client';
  const [form, setForm] = useState({
    title: '',
    client_name: '',
    client_email: '',
    summary: '',
    raw_content: '',
    references: '',
    freelancer_id: '',
    source_type: 'email',
  });
  const [freelancers, setFreelancers] = useState([]);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!isClient) return;
    authService
      .listFreelancers()
      .then((res) => setFreelancers(res.data || []))
      .catch(() => setFreelancers([]));
  }, [isClient]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const clientName = isClient ? user.full_name : form.client_name;
    const nextErrors = {
      title: validateRequired(form.title, 'Project title', 2),
      client_name: validateRequired(clientName, 'Client name', 2),
      client_email: form.client_email ? validateEmail(form.client_email) : '',
    };
    if (nextErrors.title || nextErrors.client_name || nextErrors.client_email) {
      setErrors(nextErrors);
      return;
    }
    setErrors({});
    setSubmitting(true);
    try {
      const projRes = await projectService.create({
        title: form.title,
        client_name: clientName,
        client_email: form.client_email || null,
        summary: form.summary || null,
      });
      const projectId = projRes.data.id;
      const combinedRequest = [
        form.raw_content.trim(),
        form.references.trim() ? `References:\n${form.references.trim()}` : '',
      ]
        .filter(Boolean)
        .join('\n\n');
      if (combinedRequest.length >= 5) {
        await projectService.createRequest(projectId, {
          source_type: form.source_type,
          raw_content: combinedRequest,
          sender_name: clientName,
        });
      }
      if (isClient) {
        const fid = form.freelancer_id ? Number(form.freelancer_id) : null;
        await collaborationService.submitProject(projectId, fid);
      }
      addToast(
        isClient && form.freelancer_id
          ? 'Project submitted to your selected freelancer.'
          : 'Project created.'
      );
      if (isClient) {
        const { data } = await projectService.list();
        const token = data.find((p) => p.id === projectId)?.client_token;
        navigate(token ? `/client/${token}` : '/dashboard');
        return;
      }
      navigate(`/projects/${projectId}/requirements`);
    } catch (err) {
      addToast(err.response?.data?.detail || 'Could not create project.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppLayout>
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-extrabold text-navy-900 mb-1">Create Project</h1>
        <p className="text-sm text-navy-700/70 mb-6">
          {isClient
            ? 'Describe your idea in your own words. Next, you answer questions that fit your project.'
            : 'Capture client details and paste their initial email, chat, or meeting notes.'}
        </p>

        <Card>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <FormField label="Project Title" htmlFor="np-title" error={errors.title}>
              <input
                id="np-title"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="Customer Portal Modernization"
              />
            </FormField>
            {!isClient && (
            <div className="grid md:grid-cols-2 gap-4">
              <FormField label="Client Name" htmlFor="np-client" error={errors.client_name}>
                <input
                  id="np-client"
                  value={form.client_name}
                  onChange={(e) => setForm({ ...form, client_name: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  placeholder="Acme Corp"
                />
              </FormField>
              <FormField label="Client Email (optional)" htmlFor="np-email" error={errors.client_email}>
                <input
                  id="np-email"
                  type="email"
                  value={form.client_email}
                  onChange={(e) => setForm({ ...form, client_email: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  placeholder="client@acmecorp.com"
                />
              </FormField>
            </div>
            )}
            <FormField label="Summary" htmlFor="np-sum">
              <input
                id="np-sum"
                value={form.summary}
                onChange={(e) => setForm({ ...form, summary: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="Short overview of project goals"
              />
            </FormField>
            <FormField label={isClient ? 'Project Description & Requirements' : 'Initial Client Request (optional)'} htmlFor="np-raw">
              <textarea
                id="np-raw"
                rows={5}
                value={form.raw_content}
                onChange={(e) => setForm({ ...form, raw_content: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder={isClient ? 'Describe your idea, features, timeline, and budget expectations...' : 'Paste raw client email, Slack thread, or meeting notes...'}
              />
            </FormField>
            {isClient && (
              <>
                <FormField label="References or Inspiration Links (optional)" htmlFor="np-refs">
                  <textarea
                    id="np-refs"
                    rows={2}
                    value={form.references}
                    onChange={(e) => setForm({ ...form, references: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="https://example.com, competitor notes, or brand assets..."
                  />
                </FormField>
                <FormField label="Submit to Freelancer (optional)" htmlFor="np-freelancer">
                  <select
                    id="np-freelancer"
                    value={form.freelancer_id}
                    onChange={(e) => setForm({ ...form, freelancer_id: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  >
                    <option value="">Save to my projects first (share link later)</option>
                    {freelancers.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.full_name} {f.organization ? `(${f.organization})` : ''}
                      </option>
                    ))}
                  </select>
                </FormField>
              </>
            )}
            <Button type="submit" disabled={submitting}>
              {submitting ? 'Submitting...' : isClient && form.freelancer_id ? 'Submit Project to Freelancer' : 'Create Project'}
            </Button>
          </form>
        </Card>
      </div>
    </AppLayout>
  );
}
