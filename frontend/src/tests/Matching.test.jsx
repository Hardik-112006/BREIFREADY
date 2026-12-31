import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import AppRoutes from '../routes/AppRoutes';
import apiClient from '../services/apiClient';

vi.mock('../services/apiClient', () => ({
  default: { get: vi.fn(), put: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}));

// The graph needs ResizeObserver, which the test browser does not have.
vi.mock('reactflow', () => ({ default: () => null, Background: () => null, Controls: () => null, MiniMap: () => null }));

const matches = {
  project_title: 'Kapda',
  client_token: 'tok',
  needs: ['Online payments'],
  answers_used: true,
  freelancer_name: null,
  matches: [{ freelancer_id: 7, name: 'Farah', organization: null, score: 90, reasons: ['Covers 1 of 1 needs: Online payments'] }],
  requests: [{ id: 1, freelancer_name: 'Omar', status: 'declined', decline_reason: 'Fully booked', at: '2026-12-30T10:00:00Z' }],
};
const request = {
  id: 3, project_title: 'Kapda', client_name: 'Asha', summary: 'A shop', message: 'Please help', score: 90,
  needs: ['Online payments'], budget: 50000, deadline: null, at: '2026-12-30T10:00:00Z',
};

function open(path, role, answers) {
  localStorage.setItem('briefready_token', 't');
  apiClient.get.mockImplementation((url) =>
    Promise.resolve({ data: url === '/auth/me' ? { id: 5, full_name: 'Test', role } : answers[url] ?? [] })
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

describe('matching', () => {
  it('lets a client ask a match and then shows the open request', async () => {
    open('/find-freelancer/1', 'client', { '/projects/1/matches': matches });
    expect(await screen.findByText('Covers 1 of 1 needs: Online payments')).toBeInTheDocument();
    expect(screen.getByText('Fully booked')).toBeInTheDocument();
    apiClient.post.mockResolvedValue({
      data: { ...matches, requests: [{ id: 2, freelancer_name: 'Farah', status: 'pending', at: '2026-12-31T10:00:00Z' }] },
    });
    fireEvent.change(screen.getByLabelText(/Message to the freelancer/), { target: { value: 'Hello' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ask Farah' }));
    expect(await screen.findByText('Waiting for Farah')).toBeInTheDocument();
    expect(apiClient.post).toHaveBeenCalledWith('/projects/1/match-requests', { freelancer_id: 7, message: 'Hello' });
    expect(screen.queryByRole('button', { name: 'Ask Farah' })).toBeNull();
  });

  it('shows a freelancer the request and sends the decline reason', async () => {
    open('/dashboard', 'freelancer', { '/match-requests': [request] });
    expect(await screen.findByText('New client requests (1)')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Decline' }));
    expect(apiClient.post).not.toHaveBeenCalled(); // asks for a reason first
    fireEvent.change(screen.getByLabelText(/Reason for the client/), { target: { value: 'Busy' } });
    apiClient.post.mockResolvedValue({ data: '' });
    fireEvent.click(screen.getByRole('button', { name: 'Decline request' }));
    await waitFor(() => expect(apiClient.post).toHaveBeenCalledWith('/match-requests/3/decline', { reason: 'Busy' }));
  });

  it('opens the project after accepting', async () => {
    const project = { id: 9, title: 'Kapda', client_name: 'Asha', summary: 'A shop', my_role: 'freelancer' };
    open('/received', 'freelancer', { '/match-requests': [request], '/projects/9': project });
    apiClient.post.mockResolvedValue({ data: { project_id: 9 } });
    fireEvent.click(await screen.findByRole('button', { name: 'Accept' }));
    expect(await screen.findByRole('heading', { name: /Requirement Analysis/ })).toBeInTheDocument();
    expect(apiClient.post).toHaveBeenCalledWith('/match-requests/3/accept');
  });

  it('saves the freelancer profile used for matching', async () => {
    open('/settings', 'freelancer', { '/match/skills': [{ key: 'payments', label: 'Online payments' }] });
    fireEvent.click(await screen.findByLabelText('Online payments'));
    fireEvent.change(screen.getByLabelText(/Smallest budget/), { target: { value: '20000' } });
    fireEvent.click(screen.getByLabelText(/I am available/));
    apiClient.patch.mockResolvedValue({ data: { id: 5, full_name: 'Test', role: 'freelancer' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save Changes' }));
    await waitFor(() =>
      expect(apiClient.patch).toHaveBeenCalledWith('/auth/me', {
        full_name: 'Test', organization: null, skills: ['payments'], min_budget: 20000, is_available: false,
      })
    );
  });
});
