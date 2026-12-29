import { Redirect, Tabs, type Href } from 'expo-router';
import { Text } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useAuth } from '@/contexts/auth-context';

const icons: Record<string, string> = {
  index: '⌂',
  'my-courses': '▤',
  'exam-updates': '📢',
  downloads: '⇩',
  chat: '▱',
};

export default function StudentLayout() {
  const { isAuthenticated, isLoading } = useAuth();
  const insets = useSafeAreaInsets();

  if (isLoading) return null;

  if (!isAuthenticated) {
    const loginRoute: Href = '/login';
    return <Redirect href={loginRoute} />;
  }

  // Include Android's gesture/navigation-bar inset so the tabs sit above it.
  const bottomInset = Math.max(insets.bottom, 8);

  return (
    <Tabs
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarHideOnKeyboard: true,
        tabBarActiveTintColor: '#791A27',
        tabBarInactiveTintColor: '#777',
        tabBarStyle: {
          height: 58 + bottomInset,
          paddingTop: 5,
          paddingBottom: bottomInset,
          backgroundColor: '#FFF',
          borderTopColor: '#E6E6E6',
          elevation: 10,
        },
        tabBarLabelStyle: {
          fontSize: 11,
          fontWeight: '600',
          marginBottom: 2,
        },
        tabBarIcon: ({ color }) => (
          <Text style={{ color, fontSize: 24, lineHeight: 27 }}>
            {icons[route.name] ?? '•'}
          </Text>
        ),
      })}
    >
      <Tabs.Screen name="index" options={{ title: 'Home' }} />
      <Tabs.Screen name="my-courses" options={{ title: 'My Courses' }} />
      <Tabs.Screen name="exam-updates" options={{ title: 'Exam Updates' }} />
      <Tabs.Screen name="downloads" options={{ title: 'Downloads' }} />
      <Tabs.Screen name="chat" options={{ title: 'Chat' }} />
      <Tabs.Screen name="courses" options={{ href: null }} />
      <Tabs.Screen name="my-learning" options={{ href: null }} />
    </Tabs>
  );
}
