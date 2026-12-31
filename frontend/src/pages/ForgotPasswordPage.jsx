import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import FormField from '../components/ui/FormField';
import { authService } from '../services/authService';
import { validateEmail } from '../utils/validators';

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [serverError, setServerError] = useState('');
  const [submittedMessage, setSubmittedMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const emailError = validateEmail(email);
    if (emailError) {
      setError(emailError);
      return;
    }
    setError('');
    setServerError('');
    setSubmitting(true);
    try {
      const res = await authService.forgotPassword(email.trim());
      setSubmittedMessage(
        res.data?.message ||
          'If an account with that email exists, a password reset link has been sent.'
      );
    } catch (err) {
      setServerError(
        err.response?.data?.detail || 'Unable to process request right now. Please try again.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-xl">
        <div className="mb-6">
          <Link to="/" className="text-sm font-bold text-teal-600">
            BriefReady
          </Link>
          <h1 className="text-2xl font-extrabold text-navy-900 mt-1">Forgot your password?</h1>
          <p className="text-sm text-navy-700/70 mt-1">
            Enter your registered email address and we will send you a password reset link.
          </p>
        </div>

        {serverError && (
          <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-xs font-medium text-red-700">
            {serverError}
          </div>
        )}

        {submittedMessage ? (
          <div className="rounded-lg bg-teal-50 border border-teal-200 p-4 text-sm text-navy-900 space-y-3">
            <p className="font-semibold text-teal-800">{submittedMessage}</p>
            <p className="text-xs text-navy-700/80">
              Check your inbox and follow the link to choose a new password.
            </p>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <FormField label="Registered Email Address" htmlFor="reset-email" error={error}>
              <input
                id="reset-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                placeholder="you@agency.com"
              />
            </FormField>
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-lg bg-navy-900 text-white font-semibold text-sm hover:bg-navy-800 disabled:opacity-60"
            >
              {submitting ? 'Sending link...' : 'Send Reset Link'}
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-xs text-navy-700/70">
          Remembered your password?{' '}
          <Link to="/login" className="font-semibold text-teal-600 hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
