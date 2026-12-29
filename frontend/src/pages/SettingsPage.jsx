import React, { useState } from 'react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import FormField from '../components/ui/FormField';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { authService } from '../services/authService';
import { validateRequired } from '../utils/validators';

export default function SettingsPage() {
  const { user, setUser } = useAuth();
  const { addToast } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [organization, setOrganization] = useState(user?.organization || '');
  const [nameError, setNameError] = useState('');

  const handleSave = async (e) => {
    e.preventDefault();
    const err = validateRequired(fullName, 'Full name', 2);
    if (err) {
      setNameError(err);
      return;
    }
    setNameError('');
    const res = await authService.updateMe({
      full_name: fullName,
      organization: organization || null,
    });
    setUser(res.data);
    addToast('Profile updated.');
  };

  return (
    <AppLayout>
      <div className="max-w-xl">
        <h1 className="text-2xl font-extrabold text-navy-900 mb-1">Profile & Settings</h1>
        <p className="text-sm text-navy-700/70 mb-6">
          Manage your BriefReady workspace identity.
        </p>

        <Card>
          <form onSubmit={handleSave} className="space-y-4">
            <FormField label="Email" htmlFor="set-email">
              <input
                id="set-email"
                disabled
                value={user?.email || ''}
                className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-500"
              />
            </FormField>
            <FormField label="Full Name" htmlFor="set-name" error={nameError}>
              <input
                id="set-name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </FormField>
            <FormField label="Organization" htmlFor="set-org">
              <input
                id="set-org"
                value={organization}
                onChange={(e) => setOrganization(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </FormField>
            <Button type="submit" variant="secondary">
              Save Changes
            </Button>
          </form>
        </Card>
      </div>
    </AppLayout>
  );
}
