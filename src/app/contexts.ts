import { createContext } from 'react';

export type Theme = 'light' | 'dark';
export type ThemeContextValue = { theme: Theme; toggleTheme: () => void };
export type AuthContextValue = { user: { name: string } | null; loginDemo: () => void };
export const ThemeContext = createContext<ThemeContextValue | null>(null);
export const AuthContext = createContext<AuthContextValue | null>(null);
