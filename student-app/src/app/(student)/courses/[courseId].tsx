import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import {
  ActivityIndicator, Image, ScrollView, StyleSheet, Text,
  TouchableOpacity, View,
} from 'react-native';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseDetail } from '@/types/course';

export default function CourseDetailsScreen() {
  const { courseId, purchased } = useLocalSearchParams<{ courseId: string; purchased?: string }>();
  const [isPurchased, setIsPurchased] = useState(purchased === 'true');
  const [course, setCourse] = useState<StudentCourseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    if (!courseId) return;
    const load = async () => {
      const [cachedCourse, cachedPurchases] = await Promise.all([
        studentCourseService.getCachedCourseDetail(courseId),
        studentCourseService.getCachedMyCourses(),
      ]);
      if (!active) return;
      if (cachedCourse) { setCourse(cachedCourse); setLoading(false); }
      if (cachedPurchases) setIsPurchased(cachedPurchases.some((item) => item.id === courseId));
      // Refresh independently: My Courses failure must not block Course details.
      const refreshCourse = async () => {
        try {
          const latest = await studentCourseService.syncCourseDetail(courseId);
          if (active) { setCourse(latest); setError(null); }
        } catch (err) {
          if (active && !cachedCourse) setError(err instanceof Error ? err.message : 'Unable to load Course.');
        } finally {
          if (active) setLoading(false);
        }
      };
      const refreshPurchases = async () => {
        try {
          const latest = await studentCourseService.syncMyCourses();
          if (active) setIsPurchased(latest.some((item) => item.id === courseId));
        } catch { /* Preserve cached purchase status when refresh fails. */ }
      };
      await Promise.all([refreshCourse(), refreshPurchases()]);
    };
    void load();
    return () => { active = false; };
  }, [courseId]);

  if (loading) return <View style={s.center}><ActivityIndicator size="large" color="#791A27" /></View>;
  if (error || !course) return <View style={s.center}><Text style={s.error}>{error || 'Course not found.'}</Text><TouchableOpacity onPress={() => router.back()}><Text style={s.link}>Go Back</Text></TouchableOpacity></View>;

  return (
    <ScrollView style={s.page} contentContainerStyle={s.content}>
      <TouchableOpacity onPress={() => router.back()}><Text style={s.link}>← Back to {course.exam_title}</Text></TouchableOpacity>
      {course.exam_thumbnail_url ? <Image source={{ uri: course.exam_thumbnail_url }} style={s.banner} resizeMode="cover" /> : (
        <View style={[s.banner, s.placeholder]}><Text style={s.placeholderText}>CAREER LUV</Text></View>
      )}
      <Text style={s.eyebrow}>{course.exam_title}</Text>
      <Text style={s.title}>{course.name}</Text>
      <Text style={s.summary}>{course.description}</Text>
      <View style={s.info}>
        <Text style={s.price}>{Number(course.price) === 0 ? 'FREE' : `₹${course.price}`}</Text>
        <Text style={s.muted}>Duration: {course.duration}</Text>
        <Text style={s.muted}>Faculty: {course.faculty_name || 'Academy Faculty'}</Text>
      </View>
      {isPurchased ? (
        <>
          <View style={s.purchased}><Text style={s.purchasedText}>✓ COURSE PURCHASED & ACTIVE</Text></View>
          <TouchableOpacity style={s.contentButton} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]/content', params: { courseId } })}><Text style={s.contentButtonText}>View Course Content</Text></TouchableOpacity>
        </>
      ) : (
        <View style={s.actions}>
          <TouchableOpacity style={s.secondary} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]/details', params: { courseId } })}><Text style={s.secondaryText}>View Details</Text></TouchableOpacity>
          <TouchableOpacity style={s.secondary} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]/demo', params: { courseId } })}><Text style={s.secondaryText}>Demo</Text></TouchableOpacity>
          <TouchableOpacity style={s.primary} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]/buy', params: { courseId } })}><Text style={s.primaryText}>Buy Now</Text></TouchableOpacity>
        </View>
      )}
    </ScrollView>
  );
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#F5F5F5' }, content: { paddingBottom: 35 },
  banner: { width: '100%', height: 205, marginTop: 16, backgroundColor: '#791A27' },
  placeholder: { alignItems: 'center', justifyContent: 'center' }, placeholderText: { color: '#FFF', fontSize: 25, fontWeight: '900', letterSpacing: 3 },
  eyebrow: { color: '#791A27', fontWeight: '800', marginHorizontal: 20, marginTop: 20 },
  title: { color: '#202020', fontSize: 27, fontWeight: '900', marginHorizontal: 20, marginTop: 7 },
  summary: { color: '#555', lineHeight: 23, marginHorizontal: 20, marginTop: 12 },
  info: { backgroundColor: '#FFF', margin: 20, padding: 18, borderRadius: 12, gap: 8 },
  price: { color: '#791A27', fontSize: 23, fontWeight: '900' }, muted: { color: '#666', fontSize: 14 },
  actions: { marginHorizontal: 20, gap: 10 }, secondary: { borderWidth: 1, borderColor: '#791A27', borderRadius: 9, padding: 15, alignItems: 'center' },
  secondaryText: { color: '#791A27', fontWeight: '800' }, primary: { backgroundColor: '#791A27', borderRadius: 9, padding: 16, alignItems: 'center' },
  primaryText: { color: '#FFF', fontWeight: '900' }, purchased: { marginHorizontal: 20, padding: 15, borderRadius: 9, backgroundColor: '#E7F5EC', alignItems: 'center' }, purchasedText: { color: '#18733B', fontWeight: '900' }, contentButton: { marginHorizontal: 20, marginTop: 12, backgroundColor: '#791A27', borderRadius: 9, padding: 16, alignItems: 'center' }, contentButtonText: { color: '#FFF', fontWeight: '900' }, link: { color: '#791A27', fontWeight: '800', margin: 18 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center', padding: 24 }, error: { color: '#B42318' },
});
