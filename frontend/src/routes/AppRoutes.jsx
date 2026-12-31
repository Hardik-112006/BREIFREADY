import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import ApprovalHistoryPage from '../pages/ApprovalHistoryPage';
import BriefEditorPage from '../pages/BriefEditorPage';
import ClientDiscoveryPage from '../pages/ClientDiscoveryPage';
import DashboardPage from '../pages/DashboardPage';
import DiscoveryPage from '../pages/DiscoveryPage';
import EvidenceViewerPage from '../pages/EvidenceViewerPage';
import FindFreelancerPage from '../pages/FindFreelancerPage';
import ForgotPasswordPage from '../pages/ForgotPasswordPage';
import InvitePage from '../pages/InvitePage';
import LandingPage from '../pages/LandingPage';
import LoginPage from '../pages/LoginPage';
import MyClientsPage from '../pages/MyClientsPage';
import MutualUnderstandingPage from '../pages/MutualUnderstandingPage';
import NewProjectPage from '../pages/NewProjectPage';
import PlanPage from '../pages/PlanPage';
import QuestionsPage from '../pages/QuestionsPage';
import RealityCheckPage from '../pages/RealityCheckPage';
import ReceivedBriefsPage from '../pages/ReceivedBriefsPage';
import RegisterPage from '../pages/RegisterPage';
import RequestEditorPage from '../pages/RequestEditorPage';
import RequirementAnalysisPage from '../pages/RequirementAnalysisPage';
import ResetPasswordPage from '../pages/ResetPasswordPage';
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
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/client/:token" element={<ClientDiscoveryPage />} />
      <Route path="/invite/:token" element={<InvitePage />} />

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
          <ProtectedRoute freelancerOnly>
            <Navigate to="../requirements" replace />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/request"
        element={
          <ProtectedRoute freelancerOnly>
            <RequestEditorPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/requirements"
        element={
          <ProtectedRoute freelancerOnly>
            <RequirementAnalysisPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/evidence"
        element={
          <ProtectedRoute freelancerOnly>
            <EvidenceViewerPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/questions"
        element={
          <ProtectedRoute freelancerOnly>
            <QuestionsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/scenarios"
        element={
          <ProtectedRoute freelancerOnly>
            <ScenariosPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/feasibility"
        element={
          <ProtectedRoute freelancerOnly>
            <RealityCheckPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/brief"
        element={
          <ProtectedRoute freelancerOnly>
            <BriefEditorPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/understanding"
        element={
          <ProtectedRoute freelancerOnly>
            <MutualUnderstandingPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/scope"
        element={
          <ProtectedRoute freelancerOnly>
            <ScopeGuardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/approvals"
        element={
          <ProtectedRoute freelancerOnly>
            <ApprovalHistoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/projects/:projectId/plan"
        element={
          <ProtectedRoute freelancerOnly>
            <PlanPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/find-freelancer/:id"
        element={
          <ProtectedRoute>
            <FindFreelancerPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/received"
        element={
          <ProtectedRoute freelancerOnly>
            <ReceivedBriefsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/clients"
        element={
          <ProtectedRoute freelancerOnly>
            <MyClientsPage />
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
