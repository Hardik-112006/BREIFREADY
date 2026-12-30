import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, FileCheck2, ShieldCheck, Sparkles } from 'lucide-react';
import { BRAND } from '../assets/brand';

const WORKFLOW_STEPS = [
  '1. Client submits raw request',
  '2. Requirements classified (Confirmed / Unclear / Missing)',
  '3. Evidence quotes & contradictions checked',
  '4. Ranked questions & edge-case scenarios',
  '5. RealityCheck feasibility & ScopeGuard baseline',
  '6. Client approves the brief on their own page',
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-navy-950 text-white">
      <header className="max-w-6xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-teal-500 flex items-center justify-center text-navy-950 font-extrabold">
            B
          </div>
          <span className="text-xl font-bold tracking-tight">{BRAND.name}</span>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/login" className="px-4 py-2 text-sm font-medium text-slate-200 hover:text-white">
            Sign In
          </Link>
          <Link
            to="/register"
            className="px-4 py-2 rounded-lg bg-teal-500 text-navy-950 text-sm font-semibold hover:bg-teal-400 transition"
          >
            Get Started
          </Link>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-16 md:py-24">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-navy-800 border border-teal-500/30 text-lime-400 text-xs font-semibold mb-6">
            <Sparkles className="h-3.5 w-3.5" /> {BRAND.tagline}
          </span>
          <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight leading-tight">
            Turn vague client requests into{' '}
            <span className="text-teal-400">evidence-backed</span> project briefs.
          </h1>
          <p className="mt-6 text-lg text-slate-300 leading-relaxed">
            BriefReady helps freelancers, developers, and agencies surface confirmed, unclear, and
            missing requirements, verify exact client quotes, stress-test edge cases, and lock scope
            with mutual understanding.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link
              to="/register"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-lime-400 text-navy-950 font-bold hover:bg-lime-500 transition"
            >
              Start a Project Brief <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-navy-700 bg-navy-900 text-white font-semibold hover:bg-navy-800 transition"
            >
              Open Workspace
            </Link>
          </div>
        </div>

        <section className="mt-20 grid md:grid-cols-3 gap-6">
          {[
            {
              icon: CheckCircle2,
              title: 'Requirement Intelligence',
              desc: 'Classify requirements as Confirmed, Unclear, or Missing with exact client quote traceability.',
            },
            {
              icon: ShieldCheck,
              title: 'RealityCheck & ScopeGuard',
              desc: 'Evaluate budget and timeline feasibility early, then track every scope change impact.',
            },
            {
              icon: FileCheck2,
              title: 'Versioned Brief & Approval',
              desc: 'Measure Mutual Understanding Score and record immutable client approval decisions.',
            },
          ].map((item) => (
            <div
              key={item.title}
              className="rounded-2xl bg-navy-900/90 border border-navy-800 p-6 hover:border-teal-500/40 transition"
            >
              <item.icon className="h-7 w-7 text-teal-400 mb-4" />
              <h3 className="text-lg font-bold text-white">{item.title}</h3>
              <p className="mt-2 text-sm text-slate-300 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </section>

        <section className="mt-16 rounded-2xl bg-navy-900/70 border border-navy-800 p-6 md:p-8">
          <h2 className="text-xl font-bold text-white mb-4">How BriefReady Works</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {WORKFLOW_STEPS.map((step) => (
              <div
                key={step}
                className="rounded-xl bg-navy-950/70 border border-navy-800 px-4 py-3 text-xs font-semibold text-slate-200"
              >
                {step}
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
