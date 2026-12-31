import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import BriefEditorPage from '../pages/BriefEditorPage';
import DashboardPage from '../pages/DashboardPage';
import NewProjectPage from '../pages/NewProjectPage';
import QuestionsPage from '../pages/QuestionsPage';
import RequirementAnalysisPage from '../pages/RequirementAnalysisPage';

vi.mock('../services/projectService', () => ({
  projectService: {
    list: vi.fn().mockResolvedValue({
      data: [
        {
          id: 1,
          title: 'Portal Redesign',
          client_name: 'Acme Corp',
          status: 'draft',
          summary: 'Modernize client portal',
          updated_at: '2026-12-29T10:00:00Z',
        },
      ],
    }),
    get: vi.fn().mockResolvedValue({
      data: { id: 1, title: 'Portal Redesign', client_name: 'Acme Corp', status: 'draft' },
    }),
    create: vi.fn().mockResolvedValue({ data: { id: 1 } }),
    createRequest: vi.fn().mockResolvedValue({ data: { id: 1 } }),
  },
}));

vi.mock('../services/requirementService', () => ({
  requirementService: {
    list: vi.fn().mockResolvedValue({
      data: [
        { id: 1, title: 'OAuth Login', category: 'confirmed', priority: 'high' },
        { id: 2, title: 'Fast Search', category: 'unclear', priority: 'medium' },
        { id: 3, title: 'Audit Logs', category: 'missing', priority: 'low' },
      ],
    }),
    create: vi.fn().mockResolvedValue({ data: {} }),
  },
  evidenceService: {
    list: vi.fn().mockResolvedValue({ data: [] }),
  },
  questionService: {
    list: vi.fn().mockResolvedValue({
      data: [
        {
          id: 1,
          rank_order: 1,
          question_text: 'What is the target response time?',
          status: 'unanswered',
        },
      ],
    }),
    create: vi.fn().mockResolvedValue({ data: {} }),
    update: vi.fn().mockResolvedValue({ data: {} }),
  },
}));

vi.mock('../services/briefService', () => ({
  briefService: {
    list: vi.fn().mockResolvedValue({
      data: [
        {
          id: 1,
          version_number: 1,
          title: 'Portal Brief v1',
          content_markdown: '# Scope',
          mutual_understanding_score: 85,
          status: 'draft',
        },
      ],
    }),
    create: vi.fn().mockResolvedValue({ data: {} }),
  },
  feasibilityService: {
    list: vi.fn().mockResolvedValue({ data: [] }),
    create: vi.fn().mockResolvedValue({ data: {} }),
  },
}));

vi.mock('reactflow', () => ({
  default: ({ children }) => <div data-testid="react-flow-mock">{children}</div>,
  Background: () => null,
  Controls: () => null,
  MiniMap: () => null,
}));

function renderWithProviders(ui, initialRoute = '/projects/1/requirements') {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialRoute]}>
          <Routes>
            <Route path="/dashboard" element={ui} />
            <Route path="/projects/new" element={ui} />
            <Route path="/projects/:projectId/requirements" element={ui} />
            <Route path="/projects/:projectId/questions" element={ui} />
            <Route path="/projects/:projectId/brief" element={ui} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

describe('Pages, Navigation, and API States', () => {
  it('renders DashboardPage with project card and stats', async () => {
    renderWithProviders(<DashboardPage />, '/dashboard');
    await waitFor(() => {
      expect(screen.getAllByText('Portal Redesign').length).toBeGreaterThan(0);
    });
    expect(screen.getByText('Total Projects')).toBeInTheDocument();
  });

  it('renders DashboardPage API error state on failure without showing 0 stats and retries', async () => {
    const { projectService } = await import('../services/projectService');
    projectService.list.mockRejectedValueOnce({
      response: { data: { detail: 'Backend unavailable' } },
    });
    renderWithProviders(<DashboardPage />, '/dashboard');
    await waitFor(() => {
      expect(screen.getByText('Backend unavailable')).toBeInTheDocument();
    });
    expect(screen.queryByText('Total Projects')).not.toBeInTheDocument();
    projectService.list.mockResolvedValueOnce({ data: [] });
    fireEvent.click(screen.getByRole('button', { name: /Try again/i }));
    await waitFor(() => {
      expect(screen.getByText('Total Projects')).toBeInTheDocument();
    });
  });

  it('renders NewProjectPage creation form', () => {
    renderWithProviders(<NewProjectPage />, '/projects/new');
    expect(screen.getByLabelText(/Project Title/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Client Name/i)).toBeInTheDocument();
  });

  it('renders RequirementAnalysisPage Confirmed, Unclear, and Missing sections', async () => {
    renderWithProviders(<RequirementAnalysisPage />, '/projects/1/requirements');
    await waitFor(() => {
      expect(screen.getByText('Confirmed Requirements')).toBeInTheDocument();
    });
    expect(screen.getByText('Unclear Requirements')).toBeInTheDocument();
    expect(screen.getByText('Missing Requirements')).toBeInTheDocument();
    expect(screen.getByText('OAuth Login')).toBeInTheDocument();
  });

  it('renders QuestionsPage and BriefEditorPage', async () => {
    renderWithProviders(<QuestionsPage />, '/projects/1/questions');
    await waitFor(() => {
      expect(screen.getByText('What is the target response time?')).toBeInTheDocument();
    });

    renderWithProviders(<BriefEditorPage />, '/projects/1/brief');
    await waitFor(() => {
      expect(screen.getByText(/v1 — Portal Brief v1/i)).toBeInTheDocument();
    });
  });

  it('renders AppLayout sidebar navigation links and mobile hamburger drawer', () => {
    renderWithProviders(
      <AppLayout>
        <div>Body</div>
      </AppLayout>,
      '/projects/1/requirements'
    );
    expect(screen.getAllByText('Stage 01 – Requirement Analysis').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Stage 03 – Build').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Mutual Understanding').length).toBeGreaterThan(0);
    expect(screen.getAllByText('ScopeGuard').length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole('button', { name: /Open navigation/i }));
    const closeBtns = screen.getAllByRole('button', { name: /Close navigation/i });
    expect(closeBtns).toHaveLength(2);
    expect(screen.getAllByText('Received Briefs').length).toBeGreaterThan(1);
    expect(screen.getAllByText('My Clients').length).toBeGreaterThan(1);
    fireEvent.click(closeBtns[1]);
    expect(screen.getAllByRole('button', { name: /Close navigation/i })).toHaveLength(1);
  });
});
