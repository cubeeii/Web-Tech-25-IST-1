import { createContext } from 'react';
import type { AuthUser, RegistrationInput } from '../api/auth';

export type Theme = 'light' | 'dark';
export type ThemeContextValue = { theme: Theme; toggleTheme: () => void };
export type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (input: RegistrationInput) => Promise<void>;
  logout: () => void;
};
export const ThemeContext = createContext<ThemeContextValue | null>(null);
export const AuthContext = createContext<AuthContextValue | null>(null);
