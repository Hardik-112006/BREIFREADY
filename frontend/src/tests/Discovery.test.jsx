import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import QuestionCard from '../components/discovery/QuestionCard';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import ClientDiscoveryPage from '../pages/ClientDiscoveryPage';
import DiscoveryPage from '../pages/DiscoveryPage';
import { analysisService, sourceMessage } from '../services/analysisService';
import apiClient from '../services/apiClient';

vi.mock('../services/apiClient', () => ({
  default: { get: vi.fn(), put: vi.fn(), post: vi.fn(), delete: vi.fn() },
}));

const question = (over = {}) => ({
  id: 'S01Q01',
  set_id: 'S01',
  set_title: 'Business',
  topic: 'Offer',
  text: 'What do you offer?',
  multi: false,
  options: [
    { key: 'a', label: 'Products', exclusive: false },
    { key: 'b', label: 'Services', exclusive: false },
    { key: 'other', label: 'Other', exclusive: false },
    { key: 'not_sure', label: 'Not sure', exclusive: true },
  ],
  detail: null,
  answer: null,
  ...over,
});

const state = (over = {}) => ({
  status: 'in_progress',
  is_complete: false,
  next_question: question(),
  answered: [],
  progress: { total: 10, answered: 0, percent: 0 },
  open_items: [],
  conflicts: [],
  share_token: null,
  project_title: 'Bakery',
  ...over,
});

const done = {
  is_complete: true,
  next_question: null,
  answered: [{ ...question(), answer: { options: ['a'], detail: null }, answer_text: 'Products', open_reason: null }],
  progress: { total: 10, answered: 10, percent: 100 },
};

function renderAt(path) {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/projects/:projectId/discovery" element={<DiscoveryPage />} />
            <Route path="/projects/:projectId/requirements" element={<p>Requirements page</p>} />
            <Route path="/client/:token" element={<ClientDiscoveryPage />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
});

describe('QuestionCard', () => {
  it('needs a description for Other and submits the chosen option', () => {
    const onSubmit = vi.fn();
    render(<QuestionCard question={question()} onSubmit={onSubmit} />);
    const save = screen.getByRole('button', { name: 'Next' });
    expect(save).toBeDisabled();
    fireEvent.click(screen.getByLabelText('Other'));
    expect(save).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Please describe'), { target: { value: ' Workshops ' } });
    fireEvent.click(save);
    expect(onSubmit).toHaveBeenCalledWith({ options: ['other'], detail: 'Workshops' });
  });

  it('keeps exclusive options apart in multi-choice questions', () => {
    const onSubmit = vi.fn();
    render(<QuestionCard question={question({ multi: true })} onSubmit={onSubmit} />);
    fireEvent.click(screen.getByLabelText('Products'));
    fireEvent.click(screen.getByLabelText('Services'));
    fireEvent.click(screen.getByLabelText('Not sure'));
    expect(screen.getByLabelText('Products')).not.toBeChecked();
    fireEvent.click(screen.getByLabelText('Services'));
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(onSubmit).toHaveBeenCalledWith({ options: ['b'], detail: null });
  });

  it('moves on at once when a plain option is tapped, but waits when details are needed', () => {
    const onSubmit = vi.fn();
    const q = question({ detail: { type: 'text', prompt: 'Which ones?', options: ['b'] } });
    render(<QuestionCard question={q} onSubmit={onSubmit} />);
    fireEvent.click(screen.getByLabelText('Services'), { detail: 1 });
    fireEvent.click(screen.getByLabelText('Other'), { detail: 1 });
    fireEvent.click(screen.getByLabelText('Products'), { detail: 0 }); // keyboard
    expect(onSubmit).not.toHaveBeenCalled();
    fireEvent.click(screen.getByText('Products'), { detail: 1 });
    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onSubmit).toHaveBeenCalledWith({ options: ['a'], detail: null });
  });

  it('asks for a date or amount only for the options that need it', () => {
    const q = question({ detail: { type: 'date', prompt: 'Target date', options: ['a'] } });
    render(<QuestionCard question={q} onSubmit={vi.fn()} />);
    fireEvent.click(screen.getByLabelText('Services'));
    expect(screen.queryByLabelText('Target date')).toBeNull();
    fireEvent.click(screen.getByLabelText('Products'));
    expect(screen.getByLabelText('Target date')).toHaveAttribute('type', 'date');
  });
});

describe('DiscoveryPage', () => {
  it('saves an answer, shows the next question and the count', async () => {
    apiClient.get.mockResolvedValue({ data: state() });
    apiClient.put.mockResolvedValue({
      data: state({
        next_question: question({ id: 'S01Q02', text: 'What is the main problem?' }),
        progress: { total: 10, answered: 1, percent: 10 },
      }),
    });
    renderAt('/projects/7/discovery');
    fireEvent.click(await screen.findByLabelText('Products'));
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByRole('heading', { name: 'What is the main problem?' })).toBeInTheDocument();
    expect(apiClient.put).toHaveBeenCalledWith('/projects/7/discovery/answers/S01Q01', {
      options: ['a'],
      detail: null,
    });
    expect(screen.getByText('Question 2 of 10')).toBeInTheDocument();
    expect(screen.getByLabelText('Products')).not.toBeChecked();
  });

  it('completes the set and sends it for analysis', async () => {
    apiClient.get.mockImplementation((url) =>
      Promise.resolve({ data: url.endsWith('technical-notes') ? { notes: [] } : state(done) })
    );
    apiClient.post.mockImplementation((url) =>
      Promise.resolve({ data: url.endsWith('/complete') ? state({ ...done, status: 'completed' }) : { source: 'gemini' } })
    );
    renderAt('/projects/7/discovery');
    fireEvent.click(await screen.findByRole('button', { name: /Send to AI/ }));
    expect(await screen.findByText('Requirements page')).toBeInTheDocument();
    expect(apiClient.post.mock.calls.map((c) => c[0])).toEqual([
      '/projects/7/discovery/complete',
      '/requirements/analyze',
    ]);
    expect(apiClient.post.mock.calls[1][1]).toEqual({ project_id: 7 });
  });

  it('keeps the question and shows the server message when saving fails', async () => {
    apiClient.get.mockResolvedValue({ data: state() });
    apiClient.put.mockRejectedValue({ response: { data: { detail: 'Enter the amount as a number.' } } });
    renderAt('/projects/7/discovery');
    fireEvent.click(await screen.findByLabelText('Products'));
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Enter the amount as a number.');
    expect(screen.getByLabelText('Products')).toBeChecked();
  });
});

const portal = (over = {}) => ({
  project_id: null,
  project_title: 'Bakery',
  client_name: 'Asha',
  freelancer_name: 'Farah',
  questionnaire_status: 'completed',
  is_client: false,
  client_linked: false,
  can_edit: true,
  can_run_analysis: false,
  can_invite: false,
  invite_token: null,
  followups: [],
  scenarios: [],
  brief: null,
  can_request_change: false,
  changes: [],
  progress: [],
  scope: [],
  activity: [],
  next_step: { waiting_on: 'freelancer', text: 'Create the brief' },
  ...over,
});

const brief = {
  id: 9,
  version_number: 2,
  title: 'Bakery brief',
  content_markdown: '# Bakery\n\n## Scope\n- **Online payment** <script>x</script>',
  status: 'sent',
  decisions: [],
};

function servePortal(data) {
  apiClient.get.mockImplementation((url) =>
    Promise.resolve({ data: url.startsWith('/public/portal') ? data : state({ ...done, status: 'completed' }) })
  );
}

describe('ClientDiscoveryPage', () => {
  it('works without an account and is read-only after sending', async () => {
    servePortal(portal());
    renderAt('/client/tok');
    expect(await screen.findByText(/your answers were sent/)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Bakery' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Change answer/ })).toBeNull();
    expect(apiClient.get).toHaveBeenCalledWith('/public/portal/tok');
    expect(apiClient.get).toHaveBeenCalledWith('/public/discovery/tok');
  });

  it('explains an invalid link', async () => {
    apiClient.get.mockRejectedValue({ response: { data: { detail: 'This link is not valid any more.' } } });
    renderAt('/client/bad');
    await waitFor(() => expect(screen.getByText('This link is not valid any more.')).toBeInTheDocument());
  });

  it('lets the client ask for changes or approve the brief', async () => {
    servePortal(portal({ brief }));
    apiClient.post.mockResolvedValue({
      data: portal({
        brief: {
          ...brief,
          status: 'approved',
          decisions: [{ name: 'Asha', decision: 'approved', at: '2026-12-30T10:00:00Z', source: 'client_link' }],
        },
      }),
    });
    renderAt('/client/tok');
    expect(await screen.findByText('Online payment')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Ask for changes' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Write what should change.');
    expect(apiClient.post).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Approve brief' }));
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Approve brief' })).toBeNull());
    expect(apiClient.post).toHaveBeenCalledWith('/public/portal/tok/brief/9/decision', {
      approver_name: 'Asha',
      decision: 'approved',
      comments: null,
    });
  });

  it('lets the client request a change and approve the estimate they saw', async () => {
    const change = { id: 5, title: 'Gift cards', status: 'pending', impact_hours: 10, impact_cost: 5000, impact_timeline_days: 3, at: '2026-12-30T10:00:00Z' };
    const data = portal({
      brief: { ...brief, status: 'approved' },
      can_request_change: true,
      changes: [change],
      progress: [
        { key: 'design', title: 'Design', done_when: 'Agreed', status: 'done' },
        { key: 'core', title: 'Main features', done_when: 'It works', status: 'in_progress' },
      ],
      followups: [
        { id: 1, question: 'Old one?', answer: 'Yes' },
        { id: 2, question: 'New one?', answer: null },
      ],
    });
    servePortal(data);
    apiClient.post.mockResolvedValue({ data });
    renderAt('/client/tok');
    fireEvent.change(await screen.findByLabelText('What do you want to add or change?'), { target: { value: ' Add a blog ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Request change' }));
    await waitFor(() => expect(apiClient.post).toHaveBeenCalledWith('/public/portal/tok/changes', { description: 'Add a blog' }));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Approve change' })).toBeEnabled());
    fireEvent.click(screen.getByRole('button', { name: 'Approve change' }));
    await waitFor(() =>
      expect(apiClient.post).toHaveBeenCalledWith('/public/portal/tok/changes/5/decision', {
        decision: 'approved',
        impact_hours: 10,
        impact_cost: 5000,
        impact_timeline_days: 3,
      })
    );
    expect(screen.getByText('1 of 2 parts finished')).toBeInTheDocument();
    expect(screen.getByLabelText('New one?')).toBeInTheDocument();
    expect(screen.queryByLabelText('Old one?')).toBeNull();
  });

  it('saves follow-up answers and edge-case choices', async () => {
    const data = portal({
      followups: [{ id: 3, question: 'Which payment methods?', why: 'Affects cost', answer: null }],
      scenarios: [{ id: 4, title: 'Late', question: 'Paid late?', options: ['Wait', 'Cancel'], answer: null }],
    });
    servePortal(data);
    apiClient.put.mockResolvedValue({ data });
    renderAt('/client/tok');
    fireEvent.change(await screen.findByLabelText('Which payment methods?'), { target: { value: 'UPI' } });
    fireEvent.click(screen.getAllByRole('button', { name: 'Save' })[0]);
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    await waitFor(() => expect(apiClient.put).toHaveBeenCalledTimes(2));
    expect(apiClient.put.mock.calls).toEqual([
      ['/public/portal/tok/followups/question/3', { answer: 'UPI' }],
      ['/public/portal/tok/followups/scenario/4', { answer: 'Cancel' }],
    ]);
  });

  it('asks for sign-in when a client account is linked', async () => {
    servePortal(portal({ brief, client_linked: true, can_edit: false }));
    renderAt('/client/tok');
    expect(await screen.findByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login?next=%2Fclient%2Ftok');
    expect(screen.queryByRole('button', { name: 'Approve brief' })).toBeNull();
  });
});

describe('analysisService', () => {
  it('says plainly when rules replaced Gemini', () => {
    expect(sourceMessage({ source: 'rules', ai_errors: { A: 'Gemini request failed (error 429).' } })).toMatch(/429.*rules/);
    expect(sourceMessage({ source: 'rules' })).toMatch(/Add a Gemini API key/);
    analysisService.realityCheck('3', { hourly_rate: 5 });
    expect(apiClient.post).toHaveBeenCalledWith('/reality-check', { project_id: 3, hourly_rate: 5 });
  });
});
