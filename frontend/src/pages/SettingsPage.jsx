import React, { useState } from 'react';
import { authApi } from '../api/endpoints';
import Layout from '../components/Layout';
import { useAuth } from '../context/AuthContext';

export default function SettingsPage() {
  const { user, setUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [organization, setOrganization] = useState(user?.organization || '');
  const [savedMsg, setSavedMsg] = useState('');

  const handleSave = async (e) => {
    e.preventDefault();
    setSavedMsg('');
    const res = await authApi.updateMe({
      full_name: fullName,
      organization: organization || null,
    });
    setUser(res.data);
    setSavedMsg('Profile updated.');
  };

  return (
    <Layout>
      <div className="max-w-xl">
        <h1 className="text-2xl font-extrabold text-navy-900 mb-1">Settings & Profile</h1>
        <p className="text-sm text-navy-700/70 mb-6">
          Manage your BriefReady workspace identity.
        </p>

        {savedMsg && (
          <div className="mb-4 rounded-lg bg-teal-500/15 border border-teal-500/30 px-4 py-2 text-xs font-semibold text-teal-800">
            {savedMsg}
          </div>
        )}

        <form
          onSubmit={handleSave}
          className="rounded-2xl bg-white border border-slate-200 p-6 space-y-4"
        >
          <div>
            <label className="block text-xs font-semibold text-navy-900 mb-1">Email</label>
            <input
              disabled
              value={user?.email || ''}
              className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-500"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-navy-900 mb-1">Full Name</label>
            <input
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-navy-900 mb-1">Organization</label>
            <input
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-navy-900 text-white font-semibold text-sm hover:bg-navy-800"
          >
            Save Changes
          </button>
        </form>
      </div>
    </Layout>
  );
}
