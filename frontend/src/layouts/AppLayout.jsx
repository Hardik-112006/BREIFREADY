import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate, useParams } from 'react-router-dom';
import {
  CalendarRange,
  CheckCircle2,
  CheckSquare,
  FileText,
  Handshake,
  HelpCircle,
  History,
  Inbox,
  LayoutDashboard,
  ListChecks,
  Lock,
  LogOut,
  Menu,
  PlusCircle,
  Settings,
  ShieldAlert,
  Sparkles,
  Users,
  X,
  Zap,
} from 'lucide-react';
import ProjectFlowBar from '../components/ProjectFlowBar';
import { BRAND } from '../assets/brand';
import { useAuth } from '../context/AuthContext';
import { projectService } from '../services/projectService';

const PROJECT_STAGES = [
  {
    key: 'stage1',
    title: 'Stage 01 – Requirement Analysis',
    badgeClass: 'text-teal-300 border-teal-500/30',
    items: [
      { page: 'request', label: 'Request Editor', icon: FileText },
      { page: 'requirements', label: 'Requirement Analysis', icon: ListChecks },
      { page: 'questions', label: 'Question Manager', icon: HelpCircle },
      { page: 'scenarios', label: 'ScenarioStress', icon: Zap },
    ],
  },
  {
    key: 'stage2',
    title: 'Stage 02 – Brief & Approval',
    badgeClass: 'text-sky-300 border-sky-400/30',
    items: [
      { page: 'brief', label: 'Brief Editor', icon: Sparkles },
      { page: 'understanding', label: 'Mutual Understanding', icon: Handshake },
      { page: 'approvals', label: 'Approval History', icon: History },
    ],
  },
  {
    key: 'stage3',
    title: 'Stage 03 – Build',
    badgeClass: 'text-lime-300 border-lime-400/30',
    requiresApproval: true,
    items: [
      { page: 'plan', label: 'Development Plan', icon: CalendarRange },
      { page: 'scope', label: 'ScopeGuard', icon: ShieldAlert },
    ],
  },
];

export default function AppLayout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { projectId } = useParams();
  const isClient = user?.role === 'client';
  const [mobileOpen, setMobileOpen] = useState(false);
  const [projectMeta, setProjectMeta] = useState(null);

  useEffect(() => {
    document.body.style.overflow = mobileOpen ? 'hidden' : '';
    return () => {
      document.body.style.overflow = '';
    };
  }, [mobileOpen]);

  useEffect(() => {
    if (!projectId) {
      setProjectMeta(null);
      return;
    }
    let active = true;
    const loadMeta = () =>
      projectService
        .get(projectId)
        .then((res) => active && setProjectMeta(res.data))
        .catch(() => {});
    loadMeta();
    window.addEventListener('briefready:changed', loadMeta);
    return () => {
      active = false;
      window.removeEventListener('briefready:changed', loadMeta);
    };
  }, [projectId]);

  const gates = projectMeta?.stage_gates || {};
  const isStageLocked = (key) => {
    if (!projectMeta) return key !== 'stage1';
    if (key === 'stage2') return !gates.stage2_unlocked;
    if (key === 'stage3') return !projectMeta.build_unlocked;
    return false;
  };
  const isStageDone = (key) => Boolean(gates[`${key}_done`]);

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
          <LayoutDashboard className="h-4 w-4" /> {isClient ? 'My Projects' : 'Dashboard'}
        </NavLink>
        {isClient ? (
          <NavLink to="/projects/new" className={navClass} onClick={() => setMobileOpen(false)}>
            <PlusCircle className="h-4 w-4" /> Create Project
          </NavLink>
        ) : (
          <>
            <NavLink to="/received" className={navClass} onClick={() => setMobileOpen(false)}>
              <Inbox className="h-4 w-4" /> Received Briefs
            </NavLink>
            <NavLink to="/clients" className={navClass} onClick={() => setMobileOpen(false)}>
              <Users className="h-4 w-4" /> My Clients
            </NavLink>
          </>
        )}

        {projectId && !isClient && (
          <div className="pt-4 mt-4 border-t border-navy-800 space-y-3">
            {PROJECT_STAGES.map((stage) => {
              const locked = isStageLocked(stage.key);
              const done = !locked && isStageDone(stage.key);
              return (
                <div
                  key={stage.key}
                  className={`rounded-xl border p-2 ${
                    locked ? 'border-navy-800 bg-navy-950/40 opacity-75' : 'border-navy-800/80 bg-navy-950/20'
                  }`}
                >
                  <div className="flex items-center justify-between px-2 py-1 mb-1">
                    <p className={`text-[11px] font-bold uppercase tracking-wide ${stage.badgeClass}`}>
                      {stage.title}
                    </p>
                    {locked ? (
                      <span
                        title="Complete the previous stage first"
                        className="inline-flex items-center gap-1 text-[10px] font-semibold text-amber-300"
                      >
                        <Lock className="h-3 w-3" /> Locked
                      </span>
                    ) : done ? (
                      <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-lime-400">
                        <CheckCircle2 className="h-3 w-3" /> Done
                      </span>
                    ) : null}
                  </div>
                  <div className="space-y-0.5">
                    {stage.items.map(({ page, label, icon: Icon }) =>
                      locked ? (
                        <div
                          key={page}
                          aria-disabled="true"
                          className="flex items-center justify-between gap-2 px-3 py-2 rounded-lg text-sm font-medium text-slate-500 cursor-not-allowed"
                        >
                          <span className="flex items-center gap-2.5">
                            <Icon className="h-4 w-4" /> {label}
                          </span>
                          <Lock className="h-3.5 w-3.5" />
                        </div>
                      ) : (
                        <NavLink
                          key={page}
                          to={`/projects/${projectId}/${page}`}
                          className={navClass}
                          onClick={() => setMobileOpen(false)}
                        >
                          <Icon className="h-4 w-4" /> {label}
                        </NavLink>
                      )
                    )}
                  </div>
                </div>
              );
            })}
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
      <aside className="hidden lg:flex w-72 bg-navy-900 text-white flex-col shrink-0">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-navy-950/60"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-50 w-72 max-w-[85vw] bg-navy-900 text-white flex flex-col">
            {sidebarContent}
          </aside>
        </div>
      )}

      <main className="flex-1 flex flex-col min-w-0 overflow-x-hidden">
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
        <div className="flex-1 p-4 sm:p-6 md:p-8 max-w-7xl w-full mx-auto">
          {projectId && <ProjectFlowBar projectId={projectId} />}
          {children}
        </div>
      </main>
    </div>
  );
}
