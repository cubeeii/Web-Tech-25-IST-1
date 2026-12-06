import { requestBookNest, type AuthTokens } from './client';

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  role: 'member' | 'librarian';
  is_active: boolean;
  created_at: string;
}

export interface RegistrationInput {
  email: string;
  full_name: string;
  password: string;
}

export function login(email: string, password: string): Promise<AuthTokens> {
  const form = new URLSearchParams({ username: email, password });
  return requestBookNest<AuthTokens>('/auth/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form
  });
}

export function register(input: RegistrationInput): Promise<AuthUser> {
  return requestBookNest<AuthUser>('/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input)
  });
}

export function getCurrentUser(signal?: AbortSignal): Promise<AuthUser> {
  return requestBookNest<AuthUser>('/auth/me', { signal });
}
