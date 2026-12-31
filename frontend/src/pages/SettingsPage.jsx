import React, { useEffect, useState } from 'react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import FormField from '../components/ui/FormField';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import AppLayout from '../layouts/AppLayout';
import { errorMessage } from '../services/analysisService';
import { authService } from '../services/authService';
import { matchService } from '../services/matchService';
import { validateRequired } from '../utils/validators';

export default function SettingsPage() {
  const { user, setUser } = useAuth();
  const { addToast } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [organization, setOrganization] = useState(user?.organization || '');
  const [nameError, setNameError] = useState('');
  const isFreelancer = Boolean(user) && user.role !== 'client';
  const [options, setOptions] = useState([]);
  const [skills, setSkills] = useState(user?.skills || []);
  const [minBudget, setMinBudget] = useState(user?.min_budget ?? '');
  const [available, setAvailable] = useState(user?.is_available !== false);

  useEffect(() => {
    if (!isFreelancer) return;
    matchService
      .skills()
      .then((res) => setOptions(Array.isArray(res.data) ? res.data : []))
      .catch(() => addToast('Could not load the skills. Reload the page.', 'error'));
  }, [isFreelancer]);

  const toggleSkill = (key) =>
    setSkills((now) => (now.includes(key) ? now.filter((k) => k !== key) : [...now, key]));

  const handleSave = async (e) => {
    e.preventDefault();
    const err = validateRequired(fullName, 'Full name', 2);
    if (err) {
      setNameError(err);
      return;
    }
    setNameError('');
    try {
      const res = await authService.updateMe({
        full_name: fullName,
        organization: organization || null,
        ...(isFreelancer && {
          skills,
          min_budget: minBudget === '' ? null : Number(minBudget),
          is_available: available,
        }),
      });
      setUser(res.data);
      addToast('Profile updated.');
    } catch (err) {
      addToast(errorMessage(err, 'Could not save your profile. Try again.'), 'error');
    }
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
            {isFreelancer && (
              <>
                <fieldset>
                  <legend className="text-sm font-semibold text-navy-900">Your skills</legend>
                  <p className="text-xs text-navy-700 mb-2">Clients get matched with you by these.</p>
                  <div className="grid sm:grid-cols-2 gap-2">
                    {options.map(({ key, label }) => (
                      <label key={key} className="flex items-center gap-2 text-sm text-navy-900">
                        <input
                          type="checkbox"
                          checked={skills.includes(key)}
                          onChange={() => toggleSkill(key)}
                          className="h-4 w-4 accent-teal-600"
                        />
                        {label}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <FormField label="Smallest budget you accept (optional)" htmlFor="set-budget">
                  <input
                    id="set-budget"
                    type="number"
                    min="0"
                    step="1"
                    value={minBudget}
                    onChange={(e) => setMinBudget(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </FormField>
                <label className="flex items-center gap-2 text-sm font-semibold text-navy-900">
                  <input
                    type="checkbox"
                    checked={available}
                    onChange={(e) => setAvailable(e.target.checked)}
                    className="h-4 w-4 accent-teal-600"
                  />
                  I am available for new projects
                </label>
              </>
            )}
            <Button type="submit" variant="secondary">
              Save Changes
            </Button>
          </form>
        </Card>
      </div>
    </AppLayout>
  );
}
