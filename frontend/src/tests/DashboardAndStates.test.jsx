import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import MutualUnderstandingGauge from '../components/MutualUnderstandingGauge';
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States';
import StatusBadge from '../components/ui/StatusBadge';

describe('Reusable UI Components', () => {
  it('renders LoadingState, ErrorState, and EmptyState', () => {
    render(
      <div>
        <LoadingState message="Loading brief..." />
        <ErrorState message="Network error" />
        <EmptyState title="No requirements" description="Add one now." />
      </div>
    );
    expect(screen.getByText('Loading brief...')).toBeInTheDocument();
    expect(screen.getByText('Network error')).toBeInTheDocument();
    expect(screen.getByText('No requirements')).toBeInTheDocument();
  });

  it('renders StatusBadge and MutualUnderstandingGauge', () => {
    render(
      <div>
        <StatusBadge value="confirmed" />
        <MutualUnderstandingGauge score={88} />
      </div>
    );
    expect(screen.getByText('confirmed')).toBeInTheDocument();
    expect(screen.getByText('88%')).toBeInTheDocument();
    expect(screen.getByText('High Alignment')).toBeInTheDocument();
  });
});
