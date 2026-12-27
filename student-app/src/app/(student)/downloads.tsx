import { useCallback, useState } from 'react';
import { router, useFocusEffect } from 'expo-router';
import {
  ActivityIndicator,
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { StudentHeader } from '@/components/student/student-header';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseCatalogItem, StudentDemoMaterial } from '@/types/course';

interface DownloadRow {
  courseId: string;
  courseName: string;
  examTitle: string;
  material: StudentDemoMaterial;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DownloadsScreen() {
  const [rows, setRows] = useState<DownloadRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (refresh = false) => {
    let hasCachedRows = false;
    try {
      refresh ? setRefreshing(true) : setLoading(true);
      setError(null);

      // Restore the student's cached access list first, then sync it in the background.
      // Downloads intentionally shows free Courses only.
      const cachedCourses = refresh ? null : await studentCourseService.getCachedMyCourses();
      if (cachedCourses) {
        const cachedFreeCourses = cachedCourses.filter((course) => Number(course.price) === 0);
        const cachedResults = await Promise.allSettled(
          cachedFreeCourses.map(async (course) => ({
            course,
            materials: await studentCourseService.getCachedDemoMaterials(course.id),
          })),
        );
        const cachedRows: DownloadRow[] = [];
        cachedResults.forEach((result) => {
          if (result.status !== 'fulfilled' || !result.value.materials) return;
          result.value.materials.forEach((material) => cachedRows.push({
            courseId: result.value.course.id,
            courseName: result.value.course.name,
            examTitle: result.value.course.exam_title,
            material,
          }));
        });
        if (cachedRows.length > 0) {
          hasCachedRows = true;
          setRows(cachedRows);
        }
        setLoading(false);
      }

      const accessibleCourses: StudentCourseCatalogItem[] = await studentCourseService.syncMyCourses();
      const freeCourses = accessibleCourses.filter((course) => Number(course.price) === 0);
      const materialResults = await Promise.allSettled(
        freeCourses.map(async (course) => ({
          course,
          materials: await studentCourseService.syncDemoMaterials(course.id),
        })),
      );

      const nextRows: DownloadRow[] = [];
      materialResults.forEach((result) => {
        if (result.status !== 'fulfilled') return;
        const { course, materials } = result.value;
        materials.forEach((material) => nextRows.push({
          courseId: course.id,
          courseName: course.name,
          examTitle: course.exam_title,
          material,
        }));
      });

      setRows(nextRows);
      if (freeCourses.length > 0 && materialResults.every((result) => result.status === 'rejected')) {
        setError('Unable to load free learning materials. Please try again.');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load free learning materials.');
      if (!hasCachedRows) setRows([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(useCallback(() => {
    void load();
  }, [load]));

  return (
    <View style={s.page}>
      <StudentHeader />
      <View style={s.heading}>
        <Text style={s.title}>Downloads</Text>
        <Text style={s.sub}>Free PDFs and video lessons available to every student.</Text>
      </View>

      {loading ? (
        <ActivityIndicator color="#791A27" style={{ marginTop: 30 }} />
      ) : error && rows.length === 0 ? (
        <View style={s.empty}>
          <Text style={s.emptyText}>{error}</Text>
          <TouchableOpacity onPress={() => void load()}><Text style={s.retry}>Try again</Text></TouchableOpacity>
        </View>
      ) : (
        <FlatList
          data={rows}
          keyExtractor={(item) => item.material.id}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void load(true)} />}
          contentContainerStyle={s.list}
          ListEmptyComponent={
            <View style={s.empty}>
              <Text style={{ fontSize: 38 }}>📚</Text>
              <Text style={s.emptyTitle}>No free materials available yet</Text>
              <Text style={s.emptyText}>Approved free PDFs and video lessons will appear here when faculty publishes them.</Text>
            </View>
          }
          renderItem={({ item }) => {
            const isPdf = item.material.content_type.toLowerCase().includes('pdf');
            return (
              <TouchableOpacity
                style={s.card}
                activeOpacity={0.8}
                onPress={() => router.push({
                  pathname: '/(student)/courses/[courseId]/content',
                  params: { courseId: item.courseId, materialId: item.material.id },
                })}
              >
                <View style={s.cardTop}>
                  <Text style={s.kind}>{isPdf ? '📄 PDF DOCUMENT' : '▶ VIDEO LESSON'}</Text>
                  <Text style={s.fileSize}>{formatFileSize(item.material.file_size)}</Text>
                </View>
                <Text style={s.name}>{item.material.title}</Text>
                <Text style={s.course}>{item.courseName} · {item.examTitle}</Text>
                {!!item.material.description && <Text style={s.description}>{item.material.description}</Text>}
                <Text style={s.open}>Open and download →</Text>
              </TouchableOpacity>
            );
          }}
        />
      )}
    </View>
  );
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#F2F2F2' },
  heading: { padding: 18 },
  title: { fontSize: 25, fontWeight: '800', color: '#222' },
  sub: { fontSize: 13, color: '#777', marginTop: 5, lineHeight: 19 },
  list: { paddingHorizontal: 16, paddingBottom: 24 },
  card: { backgroundColor: '#FFF', borderRadius: 10, padding: 15, marginBottom: 12 },
  cardTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  kind: { color: '#791A27', fontWeight: '900', fontSize: 11 },
  fileSize: { color: '#888', fontSize: 11 },
  name: { fontSize: 16, fontWeight: '800', color: '#222', marginTop: 9 },
  course: { fontSize: 12, color: '#791A27', fontWeight: '700', marginTop: 5 },
  description: { fontSize: 12, color: '#777', marginTop: 6, lineHeight: 18 },
  open: { color: '#791A27', fontWeight: '800', marginTop: 13 },
  empty: { alignItems: 'center', marginTop: 70, padding: 24 },
  emptyTitle: { fontSize: 17, fontWeight: '800', color: '#222', marginTop: 14, textAlign: 'center' },
  emptyText: { fontSize: 13, color: '#777', marginTop: 8, textAlign: 'center', lineHeight: 20 },
  retry: { color: '#791A27', fontWeight: '800', marginTop: 14 },
});
