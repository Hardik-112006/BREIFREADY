import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import FormField from '../components/ui/FormField';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { nextPath } from '../utils/navigation';
import { validateEmail, validatePassword, validateRequired } from '../utils/validators';

export default function RegisterPage() {
  const { register } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: ['client', 'freelancer', 'agency'].includes(params.get('role')) ? params.get('role') : 'developer',
    organization: '',
  });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const nextErrors = {
      full_name: validateRequired(form.full_name, 'Full name', 2),
      email: validateEmail(form.email),
      password: validatePassword(form.password),
    };
    if (nextErrors.full_name || nextErrors.email || nextErrors.password) {
      setErrors(nextErrors);
      return;
    }
    setErrors({});
    setServerError('');
    setSubmitting(true);
    try {
      await register(form);
      addToast('Account created successfully.');
      navigate(nextPath(params));
    } catch (err) {
      setServerError(err.response?.data?.detail || 'Registration failed. Please check your details.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-xl">
        <div className="mb-6">
          <Link to="/" className="text-sm font-bold text-teal-600">
            BriefReady
          </Link>
          <h1 className="text-2xl font-extrabold text-navy-900 mt-1">Create your account</h1>
          <p className="text-sm text-navy-700/70 mt-1">
            Start building evidence-backed project briefs.
          </p>
        </div>

        {serverError && (
          <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-xs font-medium text-red-700">
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <FormField label="Full Name" htmlFor="full_name" error={errors.full_name}>
            <input
              id="full_name"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Alex Morgan"
            />
          </FormField>
          <FormField label="Email Address" htmlFor="email" error={errors.email}>
            <input
              id="email"
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="alex@teamcommit.dev"
            />
          </FormField>
          <FormField label="Password (min 8 chars)" htmlFor="password" error={errors.password}>
            <input
              id="password"
              type="password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="••••••••"
            />
          </FormField>
          <div className="grid grid-cols-2 gap-3">
            <FormField label="I am a" htmlFor="role">
              <select
                id="role"
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="developer">Developer</option>
                <option value="freelancer">Freelancer</option>
                <option value="agency">Agency</option>
                <option value="client">Client (I need something built)</option>
              </select>
            </FormField>
            <FormField label="Organization" htmlFor="organization">
              <input
                id="organization"
                value={form.organization}
                onChange={(e) => setForm({ ...form, organization: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="Team Commit2.0"
              />
            </FormField>
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 rounded-lg bg-teal-500 text-navy-950 font-bold text-sm hover:bg-teal-400 disabled:opacity-60"
          >
            {submitting ? 'Creating Account...' : 'Create Account'}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-navy-700/70">
          Already have an account?{' '}
          <Link to={{ pathname: "/login", search: params.toString() }} className="font-semibold text-teal-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
