import React, { useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';
import Questionnaire from '../components/discovery/Questionnaire';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import { discoveryService } from '../services/discoveryService';

export default function ClientDiscoveryPage() {
  const { token } = useParams();
  const api = useMemo(() => discoveryService.forToken(token), [token]);
  const [title, setTitle] = useState('');

  return (
    <div className="min-h-screen bg-cream-50">
      <main className="max-w-2xl mx-auto px-4 py-8 sm:py-12">
        <h1 className="text-2xl font-extrabold text-navy-900">{title || 'Project questions'}</h1>
        <p className="text-sm text-navy-700 mt-1 mb-6">
          Answer in your own words where you can, and choose "Not sure" if you do not know yet. Every
          answer is saved, so you can come back to this link later.
        </p>
        <Questionnaire
          api={api}
          readOnlyWhenComplete
          onState={(data) => setTitle(data.project_title)}
          renderDone={({ state, complete, busy, error }) =>
            state.status === 'completed' ? (
              <Card title="Thank you, your answers were sent">
                <p className="text-sm text-navy-800">
                  You will get a written summary to check. To change something, contact the person who sent
                  you this link.
                </p>
              </Card>
            ) : (
              <Card title="That was the last question">
                <p className="text-sm text-navy-800 mb-4">
                  Check your answers below. You cannot change them after sending.
                </p>
                {error && (
                  <p role="alert" className="mb-3 text-sm font-medium text-rose-700">
                    {error}
                  </p>
                )}
                <Button disabled={busy} onClick={complete}>
                  {busy ? 'Sending...' : 'Send answers'}
                </Button>
              </Card>
            )
          }
        />
      </main>
    </div>
  );
}
