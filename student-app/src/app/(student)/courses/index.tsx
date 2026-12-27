import { useCallback, useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import {
  ActivityIndicator, FlatList, RefreshControl, StyleSheet, Text,
  TouchableOpacity, View,
} from 'react-native';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseCatalogItem } from '@/types/course';

export default function CoursesScreen() {
  const { examId, examTitle } = useLocalSearchParams<{ examId: string; examTitle?: string }>();
  const [courses, setCourses] = useState<StudentCourseCatalogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCourses = useCallback(async (refresh = false) => {
    let hasCachedData = false;
    try {
      if (refresh) setRefreshing(true);
      setError(null);
      if (!examId) throw new Error('Please select an Exam first.');

      if (!refresh) {
        const cachedCourses = await studentCourseService.getCachedExamCourses(examId);
        if (cachedCourses) {
          hasCachedData = true;
          setCourses(cachedCourses);
          setLoading(false);
        }
      }

      const latestCourses = await studentCourseService.syncExamCourses(examId, refresh);
      setCourses(latestCourses);
    } catch (err) {
      if (!hasCachedData) {
        setError(err instanceof Error ? err.message : 'Unable to load Courses.');
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [examId]);

  useEffect(() => { void loadCourses(); }, [loadCourses]);

  return (
    <View style={s.container}>
      <View style={s.header}>
        <TouchableOpacity onPress={() => router.back()}><Text style={s.back}>← Back</Text></TouchableOpacity>
        <Text style={s.brand}>Career Luv</Text>
      </View>
      <View style={s.heading}>
        <Text style={s.title}>{examTitle || 'Courses'}</Text>
        <Text style={s.subtitle}>Choose a Course under this Exam.</Text>
      </View>
      {loading ? <ActivityIndicator color="#791A27" size="large" /> : error ? (
        <View style={s.center}>
          <Text style={s.error}>{error}</Text>
          <TouchableOpacity onPress={() => void loadCourses()}><Text style={s.retry}>Try Again</Text></TouchableOpacity>
        </View>
      ) : (
        <FlatList
          data={courses}
          keyExtractor={(item) => item.id}
          contentContainerStyle={s.list}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void loadCourses(true)} />}
          ListEmptyComponent={<Text style={s.empty}>No approved Courses are available under this Exam yet.</Text>}
          renderItem={({ item }) => (
            <TouchableOpacity
              style={s.card}
              activeOpacity={0.85}
              onPress={() => router.push({ pathname: '/(student)/courses/[courseId]', params: { courseId: item.id } })}
            >
              <Text style={s.name}>{item.name}</Text>
              <Text style={s.description} numberOfLines={3}>{item.description}</Text>
              <Text style={s.faculty}>Faculty: {item.faculty_name || 'Academy Faculty'}</Text>
              <View style={s.footer}>
                <Text style={s.price}>{Number(item.price) === 0 ? 'FREE' : `₹${item.price}`}</Text>
                <Text style={s.duration}>{item.duration}</Text>
              </View>
              <Text style={s.open}>View Course Details →</Text>
            </TouchableOpacity>
          )}
        />
      )}
    </View>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F4F4' },
  header: { padding: 18, backgroundColor: '#FFF', flexDirection: 'row', justifyContent: 'space-between' },
  back: { color: '#791A27', fontWeight: '700' }, brand: { color: '#791A27', fontWeight: '800' },
  heading: { padding: 18 }, title: { fontSize: 24, fontWeight: '800', color: '#222' },
  subtitle: { color: '#777', marginTop: 5 }, list: { padding: 16, paddingBottom: 30 },
  card: { backgroundColor: '#FFF', borderRadius: 12, padding: 16, marginBottom: 12, borderWidth: 1, borderColor: '#E8DADD' },
  name: { fontSize: 17, fontWeight: '800', color: '#222' }, description: { color: '#666', marginTop: 8, lineHeight: 20 },
  faculty: { color: '#777', fontSize: 12, marginTop: 10 }, footer: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 14 },
  price: { color: '#791A27', fontWeight: '800', fontSize: 16 }, duration: { color: '#777', fontSize: 12 },
  open: { color: '#791A27', fontWeight: '800', marginTop: 14 }, center: { padding: 24, alignItems: 'center' },
  error: { color: '#B42318', textAlign: 'center' }, retry: { color: '#791A27', fontWeight: '800', marginTop: 12 },
  empty: { textAlign: 'center', color: '#777', marginTop: 35 },
});
