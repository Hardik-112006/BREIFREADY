import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import ApprovalHistoryPage from '../pages/ApprovalHistoryPage';
import BriefEditorPage from '../pages/BriefEditorPage';
import ClientDiscoveryPage from '../pages/ClientDiscoveryPage';
import DashboardPage from '../pages/DashboardPage';
import DiscoveryPage from '../pages/DiscoveryPage';
import EvidenceViewerPage from '../pages/EvidenceViewerPage';
import LandingPage from '../pages/LandingPage';
import LoginPage from '../pages/LoginPage';
import MutualUnderstandingPage from '../pages/MutualUnderstandingPage';
import NewProjectPage from '../pages/NewProjectPage';
import QuestionsPage from '../pages/QuestionsPage';
import RealityCheckPage from '../pages/RealityCheckPage';
import RegisterPage from '../pages/RegisterPage';
import RequestEditorPage from '../pages/RequestEditorPage';
import RequirementAnalysisPage from '../pages/RequirementAnalysisPage';
import ScenariosPage from '../pages/ScenariosPage';
import ScopeGuardPage from '../pages/ScopeGuardPage';
import SettingsPage from '../pages/SettingsPage';
import ProtectedRoute from './ProtectedRoute';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/client/:token" element={<ClientDiscoveryPage />} />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/new"
        element={
          <ProtectedRoute>
            <NewProjectPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/discovery"
        element={
          <ProtectedRoute>
            <DiscoveryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/request"
        element={
          <ProtectedRoute>
            <RequestEditorPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/requirements"
        element={
          <ProtectedRoute>
            <RequirementAnalysisPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/evidence"
        element={
          <ProtectedRoute>
            <EvidenceViewerPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/questions"
        element={
          <ProtectedRoute>
            <QuestionsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/scenarios"
        element={
          <ProtectedRoute>
            <ScenariosPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/feasibility"
        element={
          <ProtectedRoute>
            <RealityCheckPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/brief"
        element={
          <ProtectedRoute>
            <BriefEditorPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/understanding"
        element={
          <ProtectedRoute>
            <MutualUnderstandingPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/scope"
        element={
          <ProtectedRoute>
            <ScopeGuardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/approvals"
        element={
          <ProtectedRoute>
            <ApprovalHistoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/settings"
        element={
          <ProtectedRoute>
            <SettingsPage />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
