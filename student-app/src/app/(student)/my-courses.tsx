import { useCallback, useState } from 'react';
import { router, useFocusEffect } from 'expo-router';
import {
  ActivityIndicator, FlatList, RefreshControl, StyleSheet, Text,
  TouchableOpacity, View,
} from 'react-native';
import { StudentHeader } from '@/components/student/student-header';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseCatalogItem } from '@/types/course';

export default function MyCoursesScreen() {
  const [courses, setCourses] = useState<StudentCourseCatalogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (refresh = false) => {
    let hasCachedData = false;
    try {
      if (refresh) setRefreshing(true);
      setError(null);

      if (!refresh) {
        const cached = await studentCourseService.getCachedMyCourses();
        if (cached) {
          hasCachedData = true;
          setCourses(cached);
          setLoading(false);
        }
      }

      const latest = await studentCourseService.syncMyCourses();
      setCourses(latest);
    } catch (err) {
      if (!hasCachedData) {
        setError(err instanceof Error ? err.message : 'Unable to load My Courses.');
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // Tab screens can remain mounted while navigating. Reload every time My Courses gets focus
  // so a successful demo purchase is visible immediately when the student returns here.
  useFocusEffect(useCallback(() => {
    void load();
  }, [load]));

  return (
    <View style={s.page}>
      <StudentHeader />
      <View style={s.heading}>
        <Text style={s.title}>My Courses</Text>
        <Text style={s.sub}>Courses you have activated or that are free to access.</Text>
      </View>
      {loading ? <ActivityIndicator color="#791A27" style={{ marginTop: 30 }} /> : error ? (
        <View><Text style={s.empty}>{error}</Text><TouchableOpacity onPress={() => void load()}><Text style={s.retry}>Try again</Text></TouchableOpacity></View>
      ) : (
        <FlatList
          data={courses}
          keyExtractor={(item) => item.id}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void load(true)} />}
          contentContainerStyle={s.list}
          ListEmptyComponent={<Text style={s.empty}>No Courses activated yet. Explore an Exam and select Buy Now to activate a Course.</Text>}
          renderItem={({ item }) => (
            <TouchableOpacity style={s.card} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]', params: { courseId: item.id, purchased: 'true' } })}>
              <Text style={s.name}>{item.name}</Text>
              <Text style={s.exam}>{item.exam_title}</Text>
              <Text style={s.faculty}>Faculty: {item.faculty_name || 'Academy Faculty'}</Text>
              <View style={s.row}><Text style={s.price}>{Number(item.price) === 0 ? 'FREE' : `₹${item.price}`}</Text><Text style={s.open}>Open Course →</Text></View>
            </TouchableOpacity>
          )}
        />
      )}
    </View>
  );
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#F2F2F2' }, heading: { padding: 18 },
  title: { fontSize: 25, fontWeight: '800', color: '#222' }, sub: { fontSize: 13, color: '#777', marginTop: 5 },
  list: { paddingHorizontal: 16, paddingBottom: 24 }, card: { backgroundColor: '#FFF', borderRadius: 10, padding: 16, marginBottom: 12, borderWidth: 1, borderColor: '#E8DADD' },
  name: { fontSize: 16, fontWeight: '800', color: '#222' }, exam: { fontSize: 13, color: '#791A27', marginTop: 6 },
  faculty: { fontSize: 12, color: '#777', marginTop: 6 }, price: { fontSize: 13, color: '#791A27', fontWeight: '800', marginTop: 8 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }, open: { color: '#791A27', fontWeight: '800', marginTop: 8 },
  empty: { textAlign: 'center', color: '#777', marginTop: 35, padding: 20 }, retry: { color: '#791A27', textAlign: 'center', fontWeight: '800' },
});
