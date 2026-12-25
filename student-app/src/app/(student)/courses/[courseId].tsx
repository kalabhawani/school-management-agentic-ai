import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import {
  ActivityIndicator,
  Image,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';

import { studentCourseService } from '@/services/course.service';
import type { CourseResponse } from '@/types/course';

export default function CourseDetailsScreen() {
  const { courseId } = useLocalSearchParams<{
    courseId: string;
  }>();

  const [course, setCourse] = useState<CourseResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;

    async function loadCourse() {
      try {
        setIsLoading(true);
        setError(null);

        const response =
          await studentCourseService.getCourse(courseId);

        if (isMounted) {
          setCourse(response);
        }
      } catch (err) {
        if (isMounted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load course details.',
          );
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    if (courseId) {
      void loadCourse();
    }

    return () => {
      isMounted = false;
    };
  }, [courseId]);

  if (isLoading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#1E3A8A" />
        <Text style={styles.loadingText}>
          Loading course details...
        </Text>
      </View>
    );
  }

  if (error || !course) {
    return (
      <View style={styles.center}>
        <Text style={styles.errorText}>
          {error ?? 'Course not found.'}
        </Text>

        <TouchableOpacity
          style={styles.button}
          onPress={() => router.back()}
        >
          <Text style={styles.buttonText}>Go Back</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <Text style={styles.backButton}>← Back to Courses</Text>
        </TouchableOpacity>

        <Text style={styles.brand}>ANUSHKA ACADEMY</Text>
      </View>

      {course.thumbnail_url ? (
        <Image
          source={{ uri: course.thumbnail_url }}
          style={styles.thumbnail}
          resizeMode="cover"
        />
      ) : (
        <View style={styles.placeholder}>
          <Text style={styles.placeholderIcon}>📚</Text>
        </View>
      )}

      <View style={styles.content}>
        <Text style={styles.category}>{course.category}</Text>

        <Text style={styles.title}>{course.title}</Text>

        <View style={styles.priceCard}>
          <Text style={styles.priceLabel}>Course Price</Text>
          <Text style={styles.price}>
            {Number(course.price) === 0
              ? 'FREE'
              : `₹${course.price}`}
          </Text>
        </View>

        <Text style={styles.sectionTitle}>
          About This Course
        </Text>

        <Text style={styles.description}>
          {course.description}
        </Text>

        <View style={styles.infoCard}>
          <Text style={styles.infoLabel}>Course Category</Text>
          <Text style={styles.infoValue}>{course.category}</Text>

          <View style={styles.separator} />

          <Text style={styles.infoLabel}>Availability</Text>
          <Text style={styles.infoValue}>Published</Text>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F8FAFC',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    backgroundColor: '#FFFFFF',
  },
  backButton: {
    color: '#1E3A8A',
    fontWeight: '600',
  },
  brand: {
    color: '#1E3A8A',
    fontWeight: 'bold',
    fontSize: 15,
  },
  thumbnail: {
    width: '100%',
    height: 220,
    backgroundColor: '#DBEAFE',
  },
  placeholder: {
    height: 220,
    backgroundColor: '#DBEAFE',
    alignItems: 'center',
    justifyContent: 'center',
  },
  placeholderIcon: {
    fontSize: 64,
  },
  content: {
    padding: 22,
    maxWidth: 800,
    width: '100%',
    alignSelf: 'center',
  },
  category: {
    color: '#2563EB',
    fontWeight: 'bold',
    fontSize: 13,
    marginBottom: 10,
  },
  title: {
    fontSize: 27,
    fontWeight: 'bold',
    color: '#0F172A',
    lineHeight: 36,
  },
  priceCard: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 12,
    marginTop: 24,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  priceLabel: {
    color: '#64748B',
    fontSize: 13,
  },
  price: {
    color: '#15803D',
    fontSize: 26,
    fontWeight: 'bold',
    marginTop: 6,
  },
  sectionTitle: {
    color: '#0F172A',
    fontSize: 20,
    fontWeight: 'bold',
    marginTop: 30,
    marginBottom: 12,
  },
  description: {
    color: '#475569',
    fontSize: 15,
    lineHeight: 25,
  },
  infoCard: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 12,
    marginTop: 28,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  infoLabel: {
    color: '#64748B',
    fontSize: 13,
  },
  infoValue: {
    color: '#0F172A',
    fontSize: 15,
    fontWeight: '600',
    marginTop: 6,
  },
  separator: {
    height: 1,
    backgroundColor: '#E2E8F0',
    marginVertical: 16,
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
  },
  button: {
    backgroundColor: '#1E3A8A',
    padding: 14,
    borderRadius: 8,
    marginTop: 20,
  },
  buttonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
});