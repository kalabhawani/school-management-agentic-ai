import { useCallback, useEffect, useState } from 'react';
import { router } from 'expo-router';
import {
  ActivityIndicator,
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';

import { studentCourseService } from '@/services/course.service';
import type { CourseResponse } from '@/types/course';

export default function CoursesScreen() {
  const [courses, setCourses] = useState<CourseResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCourses = useCallback(async (refresh = false) => {
    try {
      if (refresh) {
        setIsRefreshing(true);
      } else {
        setIsLoading(true);
      }

      setError(null);

      const response = await studentCourseService.getCourses();

      setCourses(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to load courses.',
      );
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadCourses();
  }, [loadCourses]);

  const renderCourse = ({ item }: { item: CourseResponse }) => (
    <TouchableOpacity
      style={styles.courseCard}
      onPress={() =>
        router.push({
          pathname: '/courses/[courseId]',
          params: { courseId: item.id },
        })
      }
    >
      <View style={styles.thumbnail}>
        <Text style={styles.thumbnailText}>📚</Text>
      </View>

      <View style={styles.courseContent}>
        <Text style={styles.category}>{item.category}</Text>

        <Text style={styles.courseTitle}>
          {item.title}
        </Text>

        <Text style={styles.description} numberOfLines={2}>
          {item.description}
        </Text>

        <View style={styles.courseFooter}>
          <Text style={styles.price}>
            {Number(item.price) === 0
              ? 'FREE'
              : `₹${item.price}`}
          </Text>

          <Text style={styles.viewDetails}>
            View Details →
          </Text>
        </View>
      </View>
    </TouchableOpacity>
  );

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <Text style={styles.backButton}>← Back</Text>
        </TouchableOpacity>

        <Text style={styles.brand}>ANUSHKA ACADEMY</Text>
      </View>

      <View style={styles.headingContainer}>
        <Text style={styles.heading}>Explore Courses</Text>
        <Text style={styles.subheading}>
          Discover courses and start learning today.
        </Text>
      </View>

      {isLoading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color="#1E3A8A" />
          <Text style={styles.loadingText}>
            Loading courses...
          </Text>
        </View>
      ) : error ? (
        <View style={styles.center}>
          <Text style={styles.errorText}>{error}</Text>

          <TouchableOpacity
            style={styles.retryButton}
            onPress={() => void loadCourses()}
          >
            <Text style={styles.retryText}>Try Again</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <FlatList
          data={courses}
          keyExtractor={(item) => item.id}
          renderItem={renderCourse}
          contentContainerStyle={styles.listContent}
          refreshControl={
            <RefreshControl
              refreshing={isRefreshing}
              onRefresh={() => void loadCourses(true)}
            />
          }
          ListEmptyComponent={
            <View style={styles.center}>
              <Text style={styles.emptyIcon}>📚</Text>
              <Text style={styles.emptyTitle}>
                No Courses Available
              </Text>
              <Text style={styles.emptyDescription}>
                New courses will appear here once published
                by the academy.
              </Text>
            </View>
          }
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F8FAFC',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 20,
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: '#E2E8F0',
  },
  backButton: {
    color: '#1E3A8A',
    fontSize: 15,
    fontWeight: '600',
  },
  brand: {
    color: '#1E3A8A',
    fontSize: 16,
    fontWeight: 'bold',
  },
  headingContainer: {
    padding: 20,
  },
  heading: {
    fontSize: 26,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  subheading: {
    color: '#64748B',
    marginTop: 8,
    fontSize: 14,
  },
  listContent: {
    padding: 16,
    paddingBottom: 32,
  },
  courseCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    marginBottom: 16,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  thumbnail: {
    height: 110,
    backgroundColor: '#DBEAFE',
    justifyContent: 'center',
    alignItems: 'center',
  },
  thumbnailText: {
    fontSize: 42,
  },
  courseContent: {
    padding: 16,
  },
  category: {
    color: '#2563EB',
    fontSize: 12,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  courseTitle: {
    fontSize: 19,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  description: {
    color: '#64748B',
    fontSize: 14,
    marginTop: 8,
    lineHeight: 21,
  },
  courseFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 18,
  },
  price: {
    fontSize: 17,
    fontWeight: 'bold',
    color: '#15803D',
  },
  viewDetails: {
    color: '#1E3A8A',
    fontSize: 13,
    fontWeight: '600',
  },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 24,
  },
  loadingText: {
    marginTop: 12,
    color: '#64748B',
  },
  errorText: {
    color: '#DC2626',
    textAlign: 'center',
    fontSize: 15,
  },
  retryButton: {
    backgroundColor: '#1E3A8A',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
    marginTop: 16,
  },
  retryText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
  emptyIcon: {
    fontSize: 44,
    marginBottom: 16,
  },
  emptyTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  emptyDescription: {
    textAlign: 'center',
    color: '#64748B',
    marginTop: 8,
    lineHeight: 21,
  },
});