import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { ErrorState, LoadingState } from '../components/ui/States';
import { useAuth } from '../context/AuthContext';
import { errorMessage } from '../services/analysisService';
import { collaborationService } from '../services/portalService';

export default function InvitePage() {
  const { token } = useParams();
  const { user, loading } = useAuth();
  const navigate = useNavigate();
  const [invite, setInvite] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const next = encodeURIComponent(`/invite/${token}`);

  useEffect(() => {
    collaborationService
      .getInvite(token)
      .then((res) => setInvite(res.data))
      .catch((err) => setError(errorMessage(err, 'Could not open this invitation.')));
  }, [token]);

  const accept = async () => {
    setBusy(true);
    try {
      const { data } = await collaborationService.acceptInvite(token);
      navigate(`/projects/${data.project_id}/brief`);
    } catch (err) {
      setError(errorMessage(err, 'Could not accept. Try again.'));
      setBusy(false);
    }
  };

  return (
    <main className="min-h-screen bg-cream-50 px-4 py-12">
      <div className="max-w-lg mx-auto">
        {error && <ErrorState message={error} />}
        {!error && (!invite || loading) && <LoadingState message="Opening the invitation..." />}
        {!error && invite && !loading && (
          <Card>
            <h1 className="text-2xl font-extrabold text-navy-900">{invite.project_title}</h1>
            <p className="text-sm text-navy-700 mt-1">{invite.client_name} wants to share this project with you.</p>
            {invite.summary && <p className="text-sm text-navy-900 mt-4">{invite.summary}</p>}
            <div className="mt-6">
              {!user && (
                <div className="flex flex-wrap gap-4 text-sm font-bold text-teal-700 underline">
                  <Link to={`/register?role=freelancer&next=${next}`}>Create a freelancer account</Link>
                  <Link to={`/login?next=${next}`}>Sign in</Link>
                </div>
              )}
              {user?.role === 'client' && (
                <p className="text-sm text-navy-800">
                  You are signed in as a client. Sign in with a freelancer account to accept.
                </p>
              )}
              {user && user.role !== 'client' && (
                <Button disabled={busy} onClick={accept}>
                  {busy ? 'Accepting...' : 'Accept and open the brief'}
                </Button>
              )}
            </div>
          </Card>
        )}
      </div>
    </main>
  );
}
