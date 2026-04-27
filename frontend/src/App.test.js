import { render, screen, waitFor } from '@testing-library/react';
import axios from 'axios';
import App from './App';

// Mock axios
jest.mock('axios');

// Mocking localStorage
const localStorageMock = (function() {
  let store = {};
  return {
    getItem: function(key) {
      return store[key] || null;
    },
    setItem: function(key, value) {
      store[key] = value.toString();
    },
    clear: function() {
      store = {};
    }
  };
})();
Object.defineProperty(window, 'localStorage', { value: localStorageMock });

beforeEach(() => {
  jest.clearAllMocks();
  // Mock outlets fetch to prevent network errors in ArticlesContext
  axios.get.mockImplementation((url) => {
    if (url.includes('/outlets')) {
      return Promise.resolve({ data: [] });
    }
    return Promise.resolve({ data: [] });
  });
});

test('renders login page when not authenticated', async () => {
  localStorage.clear();
  render(<App />);
  expect(screen.getByRole('heading', { name: /ElectionGuard/i })).toBeInTheDocument();
  expect(screen.getByText(/Don't have an account?/i)).toBeInTheDocument();
});

test('redirects to login when trying to access private route without token', async () => {
  localStorage.clear();
  window.history.pushState({}, 'Dashboard', '/');
  render(<App />);
  
  await waitFor(() => {
    expect(screen.getByRole('heading', { name: /ElectionGuard/i })).toBeInTheDocument();
    // Use data-testid for the login submit button
    expect(screen.getByTestId('login-submit')).toBeInTheDocument();
  });
});
