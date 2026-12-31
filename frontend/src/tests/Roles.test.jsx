import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import { groupByClient } from '../pages/MyClientsPage';
import AppRoutes from '../routes/AppRoutes';
import apiClient from '../services/apiClient';
import { nextPath } from '../utils/navigation';

vi.mock('../services/apiClient', () => ({
  default: { get: vi.fn(), put: vi.fn(), post: vi.fn(), delete: vi.fn() },
}));

const project = (over = {}) => ({
  id: 1,
  title: 'Cakes',
  client_name: 'Asha',
  client_email: null,
  status: 'draft',
  updated_at: '2026-12-30T10:00:00Z',
  my_role: 'client',
  is_owner: true,
  client_linked: true,
  freelancer_name: null,
  client_token: 'tok',
  next_step: { waiting_on: 'client', text: 'Answer the project questions' },
  ...over,
});

function open(path, role, projects) {
  localStorage.setItem('briefready_token', 't');
  apiClient.get.mockImplementation((url) =>
    Promise.resolve({
      data: url === '/auth/me' ? { id: 5, full_name: 'Test', role } : url === '/match-requests' ? [] : url.endsWith('/plan') ? { approved_version: null, plan: null } : projects,
    })
  );
  render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[path]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
});

describe('role-based pages', () => {
  it('gives a client their own dashboard', async () => {
    open('/dashboard', 'client', [project()]);
    expect(await screen.findByRole('link', { name: 'Open Cakes' }, { timeout: 3000 })).toHaveAttribute(
      'href',
      '/client/tok'
    );
    expect(screen.getByRole('heading', { name: 'My Projects' })).toBeInTheDocument();
    expect(screen.getByText(/Your turn/)).toBeInTheDocument();
    expect(screen.queryByText('My Clients')).toBeNull();
  });

  it('opens or lists projects from the dashboard cards', async () => {
    const approved = { status: 'approved', my_role: 'freelancer', next_step: { waiting_on: null, text: 'Agreed' } };
    open('/dashboard', 'freelancer', [project(approved), project({ ...approved, id: 2, title: 'Shoes' }), project({ id: 3, title: 'New work', my_role: 'freelancer' })]);
    fireEvent.click(await screen.findByRole('button', { name: /Approved Briefs/ }));
    expect(screen.getByRole('link', { name: 'Open Shoes' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Open New work' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Show all projects' }));
    expect(screen.getByRole('link', { name: 'Open New work' })).toBeInTheDocument();
  });

  it('gives a client things to do once the brief is approved', async () => {
    open('/dashboard', 'client', [
      project({ status: 'approved', has_brief: true, can_request_change: true, activity: [{ at: '2026-12-30T10:00:00Z', text: 'Design: finished' }] }),
    ]);
    expect(await screen.findByRole('link', { name: 'See progress' })).toHaveAttribute('href', '/client/tok#progress');
    expect(screen.getByRole('link', { name: 'Request change' })).toHaveAttribute('href', '/client/tok#changes');
    expect(screen.getByRole('button', { name: 'Download PDF' })).toBeInTheDocument();
    expect(screen.getByText('Design: finished')).toBeInTheDocument();
  });

  it('sends a client away from the freelancer workspace', async () => {
    open('/projects/1/plan', 'client', [project()]);
    expect(await screen.findByRole('heading', { name: 'My Projects' })).toBeInTheDocument();
  });

  it('lists only shared projects under received briefs', async () => {
    open('/received', 'freelancer', [
      project({ my_role: 'freelancer', is_owner: false }),
      project({ id: 2, title: 'Own work', my_role: 'freelancer' }),
    ]);
    expect(await screen.findByRole('link', { name: 'Open Cakes' })).toHaveAttribute('href', '/projects/1/requirements');
    expect(screen.queryByText('Own work')).toBeNull();
  });

  it('explains why there is no plan before approval', async () => {
    open('/projects/1/plan', 'freelancer', []);
    expect(await screen.findByText('Stage 04 – Build is Locked')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Create plan' })).toBeNull();
  });
});

describe('one connected flow', () => {
  const steps = ['questions', 'analysis', 'followups', 'brief', 'build'].map((key, i) => ({
    key,
    done: i < 2,
    current: i === 2,
  }));

  it('shows the current step and the next action on workspace pages', async () => {
    localStorage.setItem('briefready_token', 't');
    const data = project({
      my_role: 'freelancer',
      steps,
      next_step: { step: 'followups', waiting_on: 'freelancer', text: 'Send the follow-up questions to the client' },
    });
    apiClient.get.mockImplementation((url) =>
      Promise.resolve({
        data:
          url === '/auth/me'
            ? { id: 5, full_name: 'Test', role: 'freelancer' }
            : url === '/projects/1'
              ? data
              : { approved_version: null, plan: null },
      })
    );
    render(
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/projects/1/plan']}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    );
    const bar = await screen.findByRole('list', { name: 'Sequential project stages' });
    expect(bar).toHaveTextContent('1. Requirement Analysis');
    expect(bar).toHaveTextContent('2. Brief & Approval');
    expect(bar).toHaveTextContent('3. Build');
    expect(screen.getByText('Send the follow-up questions to the client')).toBeInTheDocument();
  });
});

describe('helpers', () => {
  it('groups projects by client', () => {
    const mine = { my_role: 'freelancer', client_linked: false };
    const clients = groupByClient([
      project({ ...mine, client_email: 'A@x.com' }),
      project({ ...mine, id: 2, client_email: 'a@x.com', client_linked: true }),
      project({ ...mine, id: 3, client_name: 'Ravi' }),
      project({ id: 4 }),
    ]);
    expect(clients.map((c) => [c.name, c.projects.length, c.linked])).toEqual([
      ['Asha', 2, true],
      ['Ravi', 1, false],
    ]);
  });

  it('only follows next links inside the app', () => {
    const go = (next) => nextPath(new URLSearchParams({ next }));
    expect(go('/client/abc')).toBe('/client/abc');
    ['https://evil.com', '//evil.com', '/\\evil.com', ''].forEach((bad) => expect(go(bad)).toBe('/dashboard'));
  });
});
