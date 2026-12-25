
import { Redirect, Stack, type Href } from 'expo-router';

import { useAuth } from '@/contexts/auth-context';

export default function StudentLayout() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return null;
  }

  if (!isAuthenticated) {
    const loginRoute: Href = '/login';
    return <Redirect href={loginRoute} />;
  }

  return <Stack screenOptions={{ headerShown: false }} />;
}
