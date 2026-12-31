import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import ForgotPasswordPage from '../pages/ForgotPasswordPage';
import LoginPage from '../pages/LoginPage';
import RegisterPage from '../pages/RegisterPage';
import ResetPasswordPage from '../pages/ResetPasswordPage';
import { authService } from '../services/authService';

describe('Authentication Pages', () => {
  it('renders LoginPage form fields and Forgot Password link', () => {
    render(
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    );
    expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Sign In/i })).toBeInTheDocument();
    const forgotLink = screen.getByRole('link', { name: /Forgot Password\?/i });
    expect(forgotLink).toHaveAttribute('href', '/forgot-password');
  });

  it('renders RegisterPage form fields', () => {
    render(
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>
            <RegisterPage />
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    );
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Create Account/i })).toBeInTheDocument();
  });

  it('submits ForgotPasswordPage and displays generic confirmation message', async () => {
    const spy = vi.spyOn(authService, 'forgotPassword').mockResolvedValue({
      data: { message: 'If an account with that email exists, a password reset link has been sent.' },
    });
    render(
      <MemoryRouter>
        <ForgotPasswordPage />
      </MemoryRouter>
    );
    fireEvent.change(screen.getByLabelText(/Registered Email Address/i), {
      target: { value: 'user@briefready.dev' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Send Reset Link/i }));
    expect(
      await screen.findByText(/If an account with that email exists, a password reset link has been sent./i)
    ).toBeInTheDocument();
    expect(spy).toHaveBeenCalledWith('user@briefready.dev');
    spy.mockRestore();
  });

  it('validates mismatched passwords, toggles visibility, and redirects on ResetPasswordPage', async () => {
    const spy = vi.spyOn(authService, 'resetPassword').mockResolvedValue({
      data: { message: 'Password reset successfully.' },
    });
    render(
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/reset-password?token=valid-reset-token-123']}>
            <Routes>
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/login" element={<LoginPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    );

    const newInput = screen.getByLabelText('New Password');
    const confirmInput = screen.getByLabelText('Confirm New Password');
    expect(newInput).toHaveAttribute('type', 'password');
    fireEvent.click(screen.getByRole('button', { name: /Show new password/i }));
    expect(newInput).toHaveAttribute('type', 'text');

    fireEvent.change(newInput, { target: { value: 'StrongPass1!' } });
    fireEvent.change(confirmInput, { target: { value: 'Mismatch1!' } });
    fireEvent.click(screen.getByRole('button', { name: /Reset Password/i }));
    expect(await screen.findByText(/Passwords do not match\./i)).toBeInTheDocument();
    expect(spy).not.toHaveBeenCalled();

    fireEvent.change(confirmInput, { target: { value: 'StrongPass1!' } });
    fireEvent.click(screen.getByRole('button', { name: /Reset Password/i }));
    await waitFor(() => {
      expect(spy).toHaveBeenCalledWith({
        token: 'valid-reset-token-123',
        new_password: 'StrongPass1!',
        confirm_password: 'StrongPass1!',
      });
    });
    expect(await screen.findByText(/Sign in to your workspace/i)).toBeInTheDocument();
    spy.mockRestore();
  });
});
