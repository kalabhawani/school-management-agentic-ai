import { useCallback, useEffect, useState } from 'react';
import { router } from 'expo-router';
import {
  ActivityIndicator,
  FlatList,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { useAuth } from '@/contexts/auth-context';
import { StudentHeader } from '@/components/student/student-header';
import { studentCourseService } from '@/services/course.service';
import type { CourseResponse } from '@/types/course';

const burgundy = '#791A27';
function iconFor(label: string) {
  const value = label.toLowerCase();
  if (value.includes('free')) return '📚';
  if (value.includes('upsc')) return '🏛️';
  if (value.includes('bank')) return '🏦';
  if (value.includes('ras')) return '🎓';
  if (value.includes('rail')) return '🚆';
  if (value.includes('ssc')) return '📖';
  if (value.includes('test')) return '📝';
  return '🎯';
}

export default function StudentHomeScreen() {
  const { student } = useAuth();
  const [exams, setExams] = useState<CourseResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (refresh = false) => {
    let hasCachedData = false;
    try {
      if (refresh) setRefreshing(true);
      setError(null);

      const cachedExams = await studentCourseService.getCachedExams();
      if (cachedExams !== null) {
        hasCachedData = true;
        setExams(cachedExams);
        setLoading(false);
      }

      const latestExams = await studentCourseService.syncExams(refresh);
      setExams(latestExams);
    } catch (err) {
      if (!hasCachedData) {
        setError(err instanceof Error ? err.message : 'Unable to load Exams');
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  return (
    <View style={s.page}>
      <StudentHeader />
      <ScrollView
        contentContainerStyle={s.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void load(true)} />}
      >
        <Text style={s.greeting}>
          Hello, {student?.full_name?.split(' ')[0] ?? 'Student'}
        </Text>
        <View style={s.banner}>
          <View style={s.bannerTop}>
            <Text style={s.eyebrow}>CAREER LUV</Text>
            <Text style={s.tag}>ADMISSIONS OPEN</Text>
          </View>
          <Text style={s.bannerTitle}>YOUR SUCCESS{'\n'}STARTS HERE</Text>
          <Text style={s.bannerSub}>Prepare smarter. Learn from expert faculty.</Text>
          <View style={s.bannerFoot}>
            <Text style={s.bannerFootText}>Explore courses and start learning today →</Text>
          </View>
        </View>
        <View style={s.section}>
          <Text style={s.sectionTitle}>Exam Categories</Text>
          <Text style={s.hint}>Choose your goal</Text>
        </View>
        {loading ? (
          <ActivityIndicator color={burgundy} size="large" style={{ marginTop: 30 }} />
        ) : error ? (
          <View style={s.message}>
            <Text style={s.error}>{error}</Text>
            <TouchableOpacity onPress={() => void load()}><Text style={s.retry}>Try again</Text></TouchableOpacity>
          </View>
        ) : exams.length === 0 ? (
          <View style={s.message}>
            <Text style={s.emptyTitle}>No Exams published yet</Text>
            <Text style={s.emptyText}>Published Exam categories will appear here.</Text>
          </View>
        ) : (
          <FlatList
            data={exams}
            numColumns={2}
            scrollEnabled={false}
            keyExtractor={(item) => item.id}
            columnWrapperStyle={s.row}
            contentContainerStyle={s.grid}
            renderItem={({ item }) => (
              <TouchableOpacity
                style={s.card}
                activeOpacity={0.8}
                onPress={() => {
                  if (item.title.trim().toLowerCase() === 'exam updates') {
                    router.push('/(student)/exam-updates');
                    return;
                  }
                  router.push({
                    pathname: '/courses',
                    params: { examId: item.id, examTitle: item.title },
                  });
                }}
              >
                <Text style={s.examIcon}>{iconFor(item.title)}</Text>
                <Text style={s.examTitle} numberOfLines={2}>{item.title}</Text>
                <Text style={s.cardHint}>
                  {item.title.trim().toLowerCase() === 'exam updates' ? 'View Updates ›' : 'View Courses ›'}
                </Text>
              </TouchableOpacity>
            )}
          />
        )}
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#F1F1F1' },
  content: { paddingHorizontal: 16, paddingTop: 12, paddingBottom: 24 },
  greeting: { fontSize: 27, fontWeight: '500', color: '#171717', marginBottom: 12 },
  banner: { backgroundColor: '#7A1525', borderRadius: 4, minHeight: 190, padding: 18, justifyContent: 'space-between', marginBottom: 18 },
  bannerTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  eyebrow: { color: '#FFF', fontSize: 12, fontWeight: '900', letterSpacing: 1.2 },
  tag: { color: '#7A1525', backgroundColor: '#FFD65A', paddingHorizontal: 8, paddingVertical: 5, fontSize: 10, fontWeight: '900' },
  bannerTitle: { fontSize: 31, fontWeight: '900', color: '#FFF', lineHeight: 35, marginTop: 18 },
  bannerSub: { fontSize: 13, color: '#FCECEF', marginTop: 7 },
  bannerFoot: { borderTopWidth: 1, borderTopColor: 'rgba(255,255,255,0.3)', paddingTop: 10, marginTop: 15 },
  bannerFootText: { color: '#FFF', fontSize: 12, fontWeight: '700' },
  section: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 12 },
  sectionTitle: { fontSize: 19, fontWeight: '800', color: '#222' },
  hint: { fontSize: 12, color: '#777' },
  grid: { paddingBottom: 6 },
  row: { justifyContent: 'space-between' },
  card: { width: '48.5%', minHeight: 88, backgroundColor: '#FFF', borderColor: burgundy, borderWidth: 1.5, borderRadius: 10, marginBottom: 10, flexDirection: 'row', alignItems: 'center', paddingHorizontal: 9, paddingVertical: 8, elevation: 2 },
  examIcon: { fontSize: 25, width: 38, textAlign: 'center' },
  examTitle: { flex: 1, fontSize: 14, fontWeight: '800', color: '#171717', textAlign: 'center' },
  cardHint: { position: 'absolute', bottom: 3, right: 8, color: burgundy, fontSize: 9, fontWeight: '700' },
  message: { backgroundColor: '#FFF', padding: 20, borderRadius: 10, alignItems: 'center' },
  error: { color: '#A51D32', textAlign: 'center' },
  retry: { color: burgundy, fontWeight: '800', marginTop: 12 },
  emptyTitle: { fontWeight: '800', fontSize: 16, color: '#222' },
  emptyText: { color: '#777', textAlign: 'center', marginTop: 7 },
});
