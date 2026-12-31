import React, { useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import FormField from '../components/ui/FormField';
import { useToast } from '../context/ToastContext';
import { authService } from '../services/authService';
import { validatePassword } from '../utils/validators';

export default function ResetPasswordPage() {
  const { addToast } = useToast();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const token = (params.get('token') || '').trim();

  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!token) {
      setServerError('Missing or invalid password reset link. Please request a new one.');
      return;
    }

    const nextErrors = {
      newPassword: validatePassword(newPassword),
      confirmPassword: !confirmPassword
        ? 'Confirm New Password is required.'
        : newPassword !== confirmPassword
          ? 'Passwords do not match.'
          : '',
    };
    if (nextErrors.newPassword || nextErrors.confirmPassword) {
      setErrors(nextErrors);
      return;
    }

    setErrors({});
    setServerError('');
    setSubmitting(true);
    try {
      await authService.resetPassword({
        token,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setSuccessMessage('Password reset successfully');
      addToast('Password reset successfully');
      navigate('/login');
    } catch (err) {
      setServerError(
        err.response?.data?.detail || 'Invalid or expired reset token. Please request a new link.'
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
          <h1 className="text-2xl font-extrabold text-navy-900 mt-1">Reset your password</h1>
          <p className="text-sm text-navy-700/70 mt-1">
            Choose a strong password of at least 8 characters.
          </p>
        </div>

        {serverError && (
          <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-xs font-medium text-red-700">
            {serverError}
          </div>
        )}

        {successMessage && (
          <div className="mb-4 rounded-lg bg-teal-50 border border-teal-200 p-3 text-xs font-semibold text-teal-800">
            {successMessage}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <FormField label="New Password" htmlFor="new-password" error={errors.newPassword}>
            <div className="relative">
              <input
                id="new-password"
                type={showNew ? 'text' : 'password'}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                placeholder="At least 8 characters"
              />
              <button
                type="button"
                aria-label={showNew ? 'Hide new password' : 'Show new password'}
                onClick={() => setShowNew((v) => !v)}
                className="absolute inset-y-0 right-2 flex items-center text-slate-500 hover:text-navy-900"
              >
                {showNew ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </FormField>

          <FormField label="Confirm New Password" htmlFor="confirm-password" error={errors.confirmPassword}>
            <div className="relative">
              <input
                id="confirm-password"
                type={showConfirm ? 'text' : 'password'}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                placeholder="Re-enter new password"
              />
              <button
                type="button"
                aria-label={showConfirm ? 'Hide confirm password' : 'Show confirm password'}
                onClick={() => setShowConfirm((v) => !v)}
                className="absolute inset-y-0 right-2 flex items-center text-slate-500 hover:text-navy-900"
              >
                {showConfirm ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </FormField>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 rounded-lg bg-navy-900 text-white font-semibold text-sm hover:bg-navy-800 disabled:opacity-60"
          >
            {submitting ? 'Resetting password...' : 'Reset Password'}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-navy-700/70">
          <Link to="/login" className="font-semibold text-teal-600 hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
