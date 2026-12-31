import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import * as AuthContextModule from '../context/AuthContext';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import FollowupList from '../components/portal/FollowupList';
import MyClientsPage from '../pages/MyClientsPage';
import PlanPage from '../pages/PlanPage';
import { collaborationService } from '../services/portalService';
import { projectService } from '../services/projectService';

vi.mock('../services/projectService', () => ({
  projectService: {
    list: vi.fn(),
    get: vi.fn(),
  },
}));

vi.mock('../services/portalService', () => ({
  collaborationService: {
    getPlan: vi.fn(),
    buildPlan: vi.fn(),
    setPhaseStatus: vi.fn(),
    completeBuild: vi.fn(),
    deliverProject: vi.fn(),
  },
}));

function renderRoute(ui, route) {
  localStorage.setItem('briefready_token', 'tok');
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[route]}>
          <Routes>
            <Route path="/clients" element={ui} />
            <Route path="/projects/:projectId/plan" element={ui} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

describe('MyClientsPage & Delivery Flow QA', () => {
  it('lists clients and opens view-only Client Profile', async () => {
    projectService.list.mockResolvedValueOnce({
      data: [
        {
          id: 10,
          title: 'Bakery App',
          client_name: 'Clara Client',
          client_email: 'clara@bakery.test',
          client_linked: true,
          my_role: 'freelancer',
          status: 'in_review',
          workflow_status: 'Under Analysis',
          summary: 'Online ordering',
          created_at: '2026-12-30T10:00:00Z',
          next_step: { text: 'Run analysis' },
        },
      ],
    });
    renderRoute(<MyClientsPage />, '/clients');
    expect(await screen.findByText('Clara Client')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Open Profile/i }));
    expect(screen.getByText('Client Profile: Clara Client')).toBeInTheDocument();
    expect(screen.getByText('Email: clara@bakery.test')).toBeInTheDocument();
  });

  it('shows My Clients empty state when no clients exist', async () => {
    projectService.list.mockResolvedValueOnce({ data: [] });
    renderRoute(<MyClientsPage />, '/clients');
    expect(await screen.findByText('No clients yet')).toBeInTheDocument();
  });

  it('hides delivery box while build is in progress, reveals after completion, and validates URL', async () => {
    const baseProject = {
      id: 1,
      title: 'Storefront',
      client_name: 'Clara',
      status: 'approved',
      workflow_status: 'Approved',
      build_unlocked: true,
      build_completed: false,
      delivery_status: 'pending',
      delivery_url: null,
      steps: [],
      next_step: { waiting_on: null, text: 'Work in progress' },
    };
    projectService.get.mockResolvedValue({ data: baseProject });
    collaborationService.getPlan.mockResolvedValue({
      data: {
        approved_version: 1,
        plan: {
          phases: [{ key: 'p1', title: 'Phase 1', start_week: 1, end_week: 2, hours: 10, work: [], tasks: [], done_when: 'Done', status: 'done' }],
          total_hours: 10,
          total_weeks: 2,
          total_tasks: 1,
          completed_tasks: 1,
          pending_tasks: 0,
          progress_percent: 100,
          all_completed: true,
          outdated: false,
        },
      },
    });
    collaborationService.completeBuild.mockResolvedValue({
      data: { ...baseProject, build_completed: true },
    });
    collaborationService.deliverProject.mockResolvedValue({
      data: {
        ...baseProject,
        build_completed: true,
        delivery_status: 'sent',
        delivery_url: 'https://storefront.example.com',
      },
    });

    renderRoute(<PlanPage />, '/projects/1/plan');
    const completeBtn = await screen.findByRole('button', { name: /Mark Build Plan as Completed/i });
    expect(completeBtn).toBeEnabled();
    // Delivery box MUST NOT appear before build completion
    expect(screen.queryByText('Website Delivery')).toBeNull();

    fireEvent.click(completeBtn);
    expect(await screen.findByText('Website Delivery')).toBeInTheDocument();

    // Invalid URL rejected
    const input = screen.getByLabelText('Website URL');
    fireEvent.change(input, { target: { value: 'invalid-url' } });
    fireEvent.click(screen.getByRole('button', { name: /Send Website to Client/i }));
    expect(screen.getByText(/Enter a valid live website URL/i)).toBeInTheDocument();
    expect(collaborationService.deliverProject).not.toHaveBeenCalled();

    // Valid URL sent
    fireEvent.change(input, { target: { value: 'https://storefront.example.com' } });
    fireEvent.click(screen.getByRole('button', { name: /Send Website to Client/i }));
    await waitFor(() => {
      expect(collaborationService.deliverProject).toHaveBeenCalledWith('1', 'https://storefront.example.com');
    });
    expect(await screen.findByRole('link', { name: /Open Delivered Website/i })).toHaveAttribute(
      'href',
      'https://storefront.example.com'
    );
  });

  it('navigates FollowupList with Previous/Next, auto-advances on MCQ click, and submits answers', async () => {
    const onSave = vi.fn().mockResolvedValue({});
    const onSubmitAll = vi.fn().mockResolvedValue({});
    render(
      <FollowupList
        followups={[
          { id: 1, question: 'Need login?', options: ['Yes', 'No'], answer: '' },
          { id: 2, question: 'Target launch date?', options: [], answer: 'Next month' },
        ]}
        scenarios={[]}
        onSave={onSave}
        onSubmitAll={onSubmitAll}
      />
    );

    expect(screen.getByText('Question 1 of 2 · 1 of 2 answered')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Previous Question/i })).toBeDisabled();
    expect(screen.getByRole('button', { name: /Next Question/i })).toBeDisabled();

    // Clicking MCQ option saves and auto-advances to Question 2
    fireEvent.click(screen.getByRole('radio', { name: 'Yes' }));
    await waitFor(() => {
      expect(onSave).toHaveBeenCalledWith(expect.objectContaining({ id: 1 }), 'Yes', expect.any(Object));
    });
    expect(await screen.findByText('Target launch date?')).toBeInTheDocument();

    // Previous button returns to Question 1 and preserves selection
    fireEvent.click(screen.getByRole('button', { name: /Previous Question/i }));
    expect(screen.getByText('Need login?')).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Yes' })).toBeChecked();
  });

  it('renders multi-select checkboxes, Other option, and Required badge without auto-advancing', () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(
      <FollowupList
        followups={[
          {
            id: 10,
            question: 'Which payment methods should be supported?',
            options: [
              { key: 'a', label: 'UPI' },
              { key: 'b', label: 'Credit/Debit Card' },
            ],
            multi_select: true,
            allow_other: true,
            is_required: true,
          },
          {
            id: 11,
            question: 'Do you need order tracking?',
            options: [
              { key: 'a', label: 'Yes' },
              { key: 'b', label: 'No' },
            ],
            multi_select: false,
            allow_other: false,
            is_required: true,
          },
        ]}
        onSave={onSave}
      />
    );

    expect(screen.getByText('Required')).toBeInTheDocument();
    expect(screen.getByText('Select all that apply')).toBeInTheDocument();
    const upiBox = screen.getByRole('checkbox', { name: 'UPI' });
    const otherBox = screen.getByRole('checkbox', { name: 'Other' });
    fireEvent.click(upiBox);
    expect(upiBox).toBeChecked();
    // Must stay on question 1 after multi-select click
    expect(screen.getByText('Which payment methods should be supported?')).toBeInTheDocument();

    fireEvent.click(otherBox);
    expect(screen.getByPlaceholderText('Specify your answer...')).toBeInTheDocument();
  });

  it('does not render duplicate Completed Website Deliveries section on Client Dashboard', async () => {
    const { default: DashboardPage } = await import('../pages/DashboardPage');
    const spy = vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: { id: 1, full_name: 'Client User', role: 'client' },
      loading: false,
    });
    projectService.list.mockResolvedValue({
      data: [
        {
          id: 99,
          title: 'Clothing Store',
          client_name: 'Client User',
          summary: 'E-commerce site',
          workflow_status: 'Delivered',
          build_completed: true,
          delivery_status: 'sent',
          delivery_url: 'https://clothing.example.com',
          client_token: 'tok-99',
          stage_gates: {},
        },
      ],
    });
    render(
      <ToastProvider>
        <MemoryRouter>
          <DashboardPage />
        </MemoryRouter>
      </ToastProvider>
    );
    expect(await screen.findByText('Clothing Store')).toBeInTheDocument();
    expect(screen.queryByText('Completed Website Deliveries')).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'https://clothing.example.com' })).toHaveAttribute(
      'href',
      'https://clothing.example.com'
    );
    spy.mockRestore();
  });
});
