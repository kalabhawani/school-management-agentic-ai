
import { Redirect, type Href } from 'expo-router';

import { useAuth } from '@/contexts/auth-context';

export default function IndexScreen() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return null;
  }

  const destination: Href = isAuthenticated
    ? '/(student)'
    : '/login';

  return <Redirect href={destination} />;
}
