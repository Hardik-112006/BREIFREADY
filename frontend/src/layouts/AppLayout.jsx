import React, { useState } from 'react';
import { Link, NavLink, useNavigate, useParams } from 'react-router-dom';
import {
  CheckSquare,
  FileText,
  Gauge,
  Handshake,
  HelpCircle,
  History,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  MessagesSquare,
  PlusCircle,
  Quote,
  Settings,
  ShieldAlert,
  Sparkles,
  X,
  Zap,
} from 'lucide-react';
import { BRAND } from '../assets/brand';
import { useAuth } from '../context/AuthContext';

export default function AppLayout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { projectId } = useParams();
  const [mobileOpen, setMobileOpen] = useState(false);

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

  const sidebarContent = (
    <>
      <div className="p-5 border-b border-navy-800 flex items-center justify-between">
        <Link to="/dashboard" className="flex items-center gap-2" onClick={() => setMobileOpen(false)}>
          <div className="h-8 w-8 rounded-lg bg-teal-500 flex items-center justify-center text-navy-950 font-bold">
            B
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight">{BRAND.name}</span>
            <p className="text-[11px] text-lime-400 font-medium">{BRAND.tagline}</p>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="lg:hidden text-slate-300 hover:text-white"
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
        <NavLink to="/dashboard" className={navClass} onClick={() => setMobileOpen(false)}>
          <LayoutDashboard className="h-4 w-4" /> Dashboard
        </NavLink>
        <NavLink to="/projects/new" className={navClass} onClick={() => setMobileOpen(false)}>
          <PlusCircle className="h-4 w-4" /> Create Project
        </NavLink>

        {projectId && (
          <div className="pt-4 mt-4 border-t border-navy-800 space-y-1">
            <p className="px-3 text-[11px] uppercase tracking-wider text-slate-400 font-semibold mb-2">
              Project #{projectId}
            </p>
            <NavLink to={`/projects/${projectId}/discovery`} className={navClass} onClick={() => setMobileOpen(false)}>
              <MessagesSquare className="h-4 w-4" /> Client Discovery
            </NavLink>
            <NavLink to={`/projects/${projectId}/request`} className={navClass} onClick={() => setMobileOpen(false)}>
              <FileText className="h-4 w-4" /> Request Editor
            </NavLink>
            <NavLink to={`/projects/${projectId}/requirements`} className={navClass} onClick={() => setMobileOpen(false)}>
              <ListChecks className="h-4 w-4" /> Requirement Analysis
            </NavLink>
            <NavLink to={`/projects/${projectId}/evidence`} className={navClass} onClick={() => setMobileOpen(false)}>
              <Quote className="h-4 w-4" /> Evidence Viewer
            </NavLink>
            <NavLink to={`/projects/${projectId}/questions`} className={navClass} onClick={() => setMobileOpen(false)}>
              <HelpCircle className="h-4 w-4" /> Question Manager
            </NavLink>
            <NavLink to={`/projects/${projectId}/scenarios`} className={navClass} onClick={() => setMobileOpen(false)}>
              <Zap className="h-4 w-4" /> ScenarioStress
            </NavLink>
            <NavLink to={`/projects/${projectId}/feasibility`} className={navClass} onClick={() => setMobileOpen(false)}>
              <Gauge className="h-4 w-4" /> RealityCheck
            </NavLink>
            <NavLink to={`/projects/${projectId}/brief`} className={navClass} onClick={() => setMobileOpen(false)}>
              <Sparkles className="h-4 w-4" /> Brief Editor
            </NavLink>
            <NavLink to={`/projects/${projectId}/understanding`} className={navClass} onClick={() => setMobileOpen(false)}>
              <Handshake className="h-4 w-4" /> Mutual Understanding
            </NavLink>
            <NavLink to={`/projects/${projectId}/scope`} className={navClass} onClick={() => setMobileOpen(false)}>
              <ShieldAlert className="h-4 w-4" /> ScopeGuard
            </NavLink>
            <NavLink to={`/projects/${projectId}/approvals`} className={navClass} onClick={() => setMobileOpen(false)}>
              <History className="h-4 w-4" /> Approval History
            </NavLink>
          </div>
        )}
      </nav>

      <div className="p-4 border-t border-navy-800 space-y-2">
        <NavLink to="/settings" className={navClass} onClick={() => setMobileOpen(false)}>
          <Settings className="h-4 w-4" /> Profile & Settings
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
    </>
  );

  return (
    <div className="min-h-screen flex bg-cream-50">
      <aside className="hidden lg:flex w-64 bg-navy-900 text-white flex-col shrink-0">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-navy-950/60"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-50 w-64 bg-navy-900 text-white flex flex-col">
            {sidebarContent}
          </aside>
        </div>
      )}

      <main className="flex-1 flex flex-col min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg text-navy-900 hover:bg-slate-100"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2 text-xs font-medium text-navy-700">
              <CheckSquare className="h-4 w-4 text-teal-600" />
              <span className="hidden sm:inline">Evidence-Backed Requirement Intelligence</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/settings"
              className="text-xs font-semibold text-navy-700 hover:text-teal-600 hidden sm:inline"
            >
              {user?.full_name || 'Workspace'}
            </Link>
            <span className="text-xs px-2.5 py-1 rounded-full bg-cream-100 text-navy-800 font-semibold">
              {BRAND.team}
            </span>
          </div>
        </header>
        <div className="flex-1 p-4 sm:p-6 md:p-8 max-w-7xl w-full mx-auto">{children}</div>
      </main>
    </div>
  );
}
