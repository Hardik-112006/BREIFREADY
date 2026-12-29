import React from 'react';
import { Link, NavLink, useNavigate, useParams } from 'react-router-dom';
import {
  CheckSquare,
  FileText,
  Gauge,
  HelpCircle,
  History,
  LayoutDashboard,
  ListChecks,
  LogOut,
  PlusCircle,
  Settings,
  ShieldAlert,
  Sparkles,
  Zap,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { projectId } = useParams();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navClass = ({ isActive }) =>
    `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
      isActive
        ? 'bg-teal-500 text-navy-950 font-semibold'
        : 'text-slate-300 hover:bg-navy-800 hover:text-white'
    }`;

  return (
    <div className="min-h-screen flex bg-cream-50">
      <aside className="w-64 bg-navy-900 text-white flex flex-col shrink-0">
        <div className="p-5 border-b border-navy-800">
          <Link to="/dashboard" className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-lg bg-teal-500 flex items-center justify-center text-navy-950 font-bold">
              B
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight">BriefReady</span>
              <p className="text-[11px] text-lime-400 font-medium">AI suggests. People decide.</p>
            </div>
          </Link>
        </div>

        <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
          <NavLink to="/dashboard" className={navClass}>
            <LayoutDashboard className="h-4 w-4" /> Dashboard
          </NavLink>
          <NavLink to="/projects/new" className={navClass}>
            <PlusCircle className="h-4 w-4" /> New Project
          </NavLink>

          {projectId && (
            <div className="pt-4 mt-4 border-t border-navy-800 space-y-1">
              <p className="px-3 text-[11px] uppercase tracking-wider text-slate-400 font-semibold mb-2">
                Project #{projectId}
              </p>
              <NavLink to={`/projects/${projectId}/request`} className={navClass}>
                <FileText className="h-4 w-4" /> Request Editor
              </NavLink>
              <NavLink to={`/projects/${projectId}/requirements`} className={navClass}>
                <ListChecks className="h-4 w-4" /> Requirements
              </NavLink>
              <NavLink to={`/projects/${projectId}/questions`} className={navClass}>
                <HelpCircle className="h-4 w-4" /> Questions
              </NavLink>
              <NavLink to={`/projects/${projectId}/scenarios`} className={navClass}>
                <Zap className="h-4 w-4" /> Scenarios
              </NavLink>
              <NavLink to={`/projects/${projectId}/feasibility`} className={navClass}>
                <Gauge className="h-4 w-4" /> RealityCheck
              </NavLink>
              <NavLink to={`/projects/${projectId}/brief`} className={navClass}>
                <Sparkles className="h-4 w-4" /> Brief Editor
              </NavLink>
              <NavLink to={`/projects/${projectId}/scope`} className={navClass}>
                <ShieldAlert className="h-4 w-4" /> ScopeGuard
              </NavLink>
              <NavLink to={`/projects/${projectId}/approvals`} className={navClass}>
                <History className="h-4 w-4" /> Approvals & History
              </NavLink>
            </div>
          )}
        </nav>

        <div className="p-4 border-t border-navy-800 space-y-2">
          <NavLink to="/settings" className={navClass}>
            <Settings className="h-4 w-4" /> Settings & Profile
          </NavLink>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium text-slate-300 hover:bg-navy-800 hover:text-white"
          >
            <LogOut className="h-4 w-4" /> Sign Out
          </button>
          {user && (
            <div className="px-3 pt-2 text-xs text-slate-400 truncate">
              {user.full_name} ({user.role})
            </div>
          )}
        </div>
      </aside>

      <main className="flex-1 flex flex-col min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-medium text-navy-700">
            <CheckSquare className="h-4 w-4 text-teal-600" />
            <span>Evidence-Backed Requirement Intelligence</span>
          </div>
          <span className="text-xs px-2.5 py-1 rounded-full bg-cream-100 text-navy-800 font-semibold">
            Team Commit2.0
          </span>
        </header>
        <div className="flex-1 p-6 md:p-8 max-w-7xl w-full mx-auto">{children}</div>
      </main>
    </div>
  );
}
