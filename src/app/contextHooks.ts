import { useContext } from 'react';
import { AuthContext, ThemeContext } from './contexts';

export function useTheme() {
  const value = useContext(ThemeContext);
  if (!value) throw new Error('useTheme must be used inside AppProviders.');
  return value;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AppProviders.');
  return value;
}
