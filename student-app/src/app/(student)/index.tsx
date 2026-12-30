import { useCallback, useEffect, useRef, useState } from 'react';
import { router } from 'expo-router';
import {
  ActivityIndicator,
  Image,
  useWindowDimensions,
  FlatList,
  NativeScrollEvent,
  NativeSyntheticEvent,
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

function localBannerFor(title: string): number | null {
  const value = title.trim().toLowerCase();

 if (value.includes('exam updates')) return require('../../../assets/banners/exam-updates.png'); 
 if (value.includes('test series')) return require('../../../assets/banners/test-series.png');
 if (value.includes('ssc exams')) return require('../../../assets/banners/ssc-exams.png');
 if (value.includes('railway exams')) return require('../../../assets/banners/railway-exams.png');
 if (value.includes('state exams')) return require('../../../assets/banners/state-exams.png');
 if (value.includes('police exams')) return require('../../../assets/banners/police-exams.png');
 if (value.includes('ras')) return require('../../../assets/banners/ras-exams.png');
 if (value.includes('bank')) return require('../../../assets/banners/bank-exams.png');
 if (value.includes('upsc')) return require('../../../assets/banners/upsc-exams.png');
 if (value.includes('free content')) return require('../../../assets/banners/free-content.png');
 if (value.includes('cet exam')) return require('../../../assets/banners/cet-exam.png');

  return null;
}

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
  const { width: screenWidth } = useWindowDimensions();
  const bannerWidth = Math.max(0, screenWidth - 32);
  const bannerHeight = Math.min(300, Math.round(bannerWidth * 0.56));
  const [exams, setExams] = useState<CourseResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [bannerIndex, setBannerIndex] = useState(0);
  const [failedRemoteBannerIds, setFailedRemoteBannerIds] = useState<Set<string>>(() => new Set());
  const [failedLocalBannerIds, setFailedLocalBannerIds] = useState<Set<string>>(() => new Set());
  const bannerListRef = useRef<FlatList<CourseResponse> | null>(null);

  // Every published Exam gets a place in the carousel. Exams without a
  // custom banner use the built-in, offline-safe Career-Luv fallback design.
  const bannerExams = exams;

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

  useEffect(() => {
    setBannerIndex(0);
    bannerListRef.current?.scrollToOffset({ offset: 0, animated: false });
  }, [bannerExams.length]);

  useEffect(() => {
    if (bannerExams.length < 2) return;

    const interval = setInterval(() => {
      setBannerIndex((current) => {
        const next = (current + 1) % bannerExams.length;
        bannerListRef.current?.scrollToOffset({
          offset: next * bannerWidth,
          animated: true,
        });
        return next;
      });
    }, 4500);

    return () => clearInterval(interval);
  }, [bannerExams.length, bannerWidth]);

  function openExam(exam: CourseResponse) {
    if (exam.title.trim().toLowerCase() === 'exam updates') {
      router.push('/(student)/exam-updates');
      return;
    }
    router.push({
      pathname: '/courses',
      params: { examId: exam.id, examTitle: exam.title },
    });
  }

  function handleBannerScroll(event: NativeSyntheticEvent<NativeScrollEvent>) {
    const nextIndex = Math.round(
      event.nativeEvent.contentOffset.x / bannerWidth,
    );
    setBannerIndex(Math.max(0, Math.min(nextIndex, bannerExams.length - 1)));
  }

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

        {bannerExams.length > 0 && (
          <View style={s.bannerSection}>
            <FlatList
              ref={bannerListRef}
              data={bannerExams}
              horizontal
              pagingEnabled
              showsHorizontalScrollIndicator={false}
              keyExtractor={(item) => item.id}
              onMomentumScrollEnd={handleBannerScroll}
              getItemLayout={(_, index) => ({
                length: bannerWidth,
                offset: bannerWidth * index,
                index,
              })}
              renderItem={({ item }) => (
                <TouchableOpacity
                  activeOpacity={0.9}
                  onPress={() => openExam(item)}
                  style={[
                  s.bannerCard,
                  {
                    width: bannerWidth,
                    height: bannerHeight,
                  },
                ]}
                >
                  {localBannerFor(item.title) && !failedLocalBannerIds.has(item.id) ? (
                    <View style={s.localBanner}>
                      <Image
                        source={localBannerFor(item.title)!}
                        resizeMode="contain"
                        style={s.bannerImage}
                        onError={() => {
                          setFailedLocalBannerIds((current) => {
                            const next = new Set(current);
                            next.add(item.id);
                            return next;
                          });
                        }}
                      />
                      <View style={s.bannerOverlay}>
                        <Text style={s.bannerAction}>Explore Courses  →</Text>
                      </View>
                    </View>
                  ) : item.banner_url?.trim() && !failedRemoteBannerIds.has(item.id) ? (
                    <View style={s.localBanner}>
                      <Image
                        source={{ uri: item.banner_url.trim() }}
                        resizeMode="contain"
                        style={s.bannerImage}
                        onError={() => {
                          setFailedRemoteBannerIds((current) => {
                            const next = new Set(current);
                            next.add(item.id);
                            return next;
                          });
                        }}
                      />
                      <View style={s.bannerOverlay}>
                        <Text style={s.bannerEyebrow}>YOUR SUCCESS STARTS HERE</Text>
                        <Text style={s.bannerTitle} numberOfLines={2}>{item.title}</Text>
                        <Text style={s.bannerAction}>Explore Courses  →</Text>
                      </View>
                    </View>
                  ) : (
                    <View style={s.fallbackBanner}>
                      <View style={s.fallbackGlow} />
                      <Text style={s.fallbackEyebrow}>CAREER LUV  •  EXAM PREPARATION</Text>
                      <Text style={s.fallbackHeadline}>Your success starts here</Text>
                      <Text style={s.fallbackExam} numberOfLines={2}>{item.title}</Text>
                      <Text style={s.bannerAction}>Explore Courses  →</Text>
                      <Text style={s.fallbackCap}>✦</Text>
                    </View>
                  )}
                </TouchableOpacity>
              )}
            />
            {bannerExams.length > 1 && (
              <View style={s.dots}>
                {bannerExams.map((exam, index) => (
                  <TouchableOpacity
                    key={exam.id}
                    accessibilityRole="button"
                    accessibilityLabel={`Show ${exam.title} banner`}
                    onPress={() => {
                      setBannerIndex(index);
                      bannerListRef.current?.scrollToOffset({
                        offset: index * bannerWidth,
                        animated: true,
                      });
                    }}
                    style={[s.dot, index === bannerIndex && s.activeDot]}
                  />
                ))}
              </View>
            )}
          </View>
        )}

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
                onPress={() => openExam(item)}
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
  bannerSection: { marginBottom: 18 },
  bannerCard: { borderRadius: 10, overflow: 'hidden', backgroundColor: '#FFF' },
  bannerImageContainer: { flex: 1, justifyContent: 'flex-end', backgroundColor: '#FFF' },
  localBanner: { width: '100%', height: '100%', alignItems: 'center', justifyContent: 'center', backgroundColor: '#FFF' },
  bannerImage: { position: 'absolute', top: 0, right: 0, bottom: 0, left: 0, width: '100%', height: '100%' },
  fallbackBanner: {
    flex: 1,
    justifyContent: 'flex-end',
    overflow: 'hidden',
    borderRadius: 10,
    padding: 18,
    backgroundColor: '#54121F',
  },
  fallbackGlow: {
    position: 'absolute',
    width: 230,
    height: 230,
    borderRadius: 115,
    right: -65,
    top: -95,
    backgroundColor: 'rgba(221, 173, 91, 0.18)',
    borderWidth: 22,
    borderColor: 'rgba(221, 173, 91, 0.10)',
  },
  fallbackEyebrow: { color: '#E8C98E', fontSize: 10, fontWeight: '900', letterSpacing: 1 },
  fallbackHeadline: { color: '#FFF7E8', fontSize: 22, fontWeight: '800', marginTop: 12 },
  fallbackExam: { color: '#F0D7A8', fontSize: 25, fontWeight: '900', marginTop: 5 },
  fallbackCap: { position: 'absolute', right: 24, top: 34, color: '#E8C98E', fontSize: 58, opacity: 0.75 },
  bannerOverlay: {
    position: 'absolute',
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
    justifyContent: 'flex-end',
    alignItems: 'flex-end',
    padding: 14,
    backgroundColor: 'transparent',
  },
  bannerEyebrow: { color: '#FFF', fontSize: 10, fontWeight: '900', letterSpacing: 1 },
  bannerTitle: { color: '#FFF', fontSize: 27, fontWeight: '900', marginTop: 12 },
  bannerAction: { color: '#FFF', fontSize: 13, fontWeight: '800', marginTop: 12, paddingHorizontal: 14, paddingVertical: 9, borderRadius: 20, overflow: 'hidden', backgroundColor: 'rgba(121, 26, 39, 0.88)' },
  dots: { flexDirection: 'row', justifyContent: 'center', alignItems: 'center', gap: 7, marginTop: 10 },
  dot: { width: 7, height: 7, borderRadius: 4, backgroundColor: '#C9B7BA' },
  activeDot: { width: 20, backgroundColor: burgundy },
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
