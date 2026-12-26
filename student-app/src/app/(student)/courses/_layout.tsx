import { Stack } from 'expo-router';

export default function CoursesStackLayout() {
  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Screen name="index" />
      <Stack.Screen name="[courseId]" />
      <Stack.Screen name="[courseId]/details" />
      <Stack.Screen name="[courseId]/demo" />
      <Stack.Screen name="[courseId]/buy" />
      <Stack.Screen name="[courseId]/payment" />
      <Stack.Screen name="[courseId]/content" />
    </Stack>
  );
}
