import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import LandingPage from '../pages/LandingPage';

describe('LandingPage', () => {
  it('renders BriefReady brand and core principle', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText('BriefReady')).toBeInTheDocument();
    expect(screen.getByText(/AI suggests\. Code checks\. People decide\./i)).toBeInTheDocument();
    expect(screen.getByText(/Start a Project Brief/i)).toBeInTheDocument();
  });
});
