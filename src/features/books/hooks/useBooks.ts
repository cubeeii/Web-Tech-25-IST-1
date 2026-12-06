import { useCallback } from 'react';
import { listBooks } from '../../../api/catalog';
import { useFetch } from '../../../shared/hooks/useFetch';

export function useBooks() {
  const request = useCallback((signal: AbortSignal) => listBooks(signal), []);
  return useFetch(request);
}
