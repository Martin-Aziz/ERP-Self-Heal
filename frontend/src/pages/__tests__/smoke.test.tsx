import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import DashboardPage from '../DashboardPage';

test('dashboard renders heading', () => {
  render(
    <BrowserRouter>
      <DashboardPage />
    </BrowserRouter>
  );
  expect(screen.getByText('ROI Dashboard')).toBeInTheDocument();
});
