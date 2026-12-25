import { router } from 'expo-router';
import {
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';

export default function MyLearningScreen() {
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <Text style={styles.backButton}>← Back</Text>
        </TouchableOpacity>

        <Text style={styles.brand}>ANUSHKA ACADEMY</Text>
      </View>

      <View style={styles.content}>
        <Text style={styles.title}>My Learning</Text>

        <Text style={styles.subtitle}>
          All your enrolled courses in one place.
        </Text>

        <View style={styles.emptyCard}>
          <Text style={styles.emptyIcon}>🎓</Text>

          <Text style={styles.emptyTitle}>
            Your Learning Journey Starts Here
          </Text>

          <Text style={styles.emptyDescription}>
            You haven't enrolled in any courses yet.
            Explore our courses and start learning today.
          </Text>

          <TouchableOpacity
            style={styles.exploreButton}
            onPress={() => router.push('/courses')}
          >
            <Text style={styles.exploreButtonText}>
              Explore Courses
            </Text>
          </TouchableOpacity>
        </View>
      </View>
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
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: '#E2E8F0',
  },
  backButton: {
    color: '#1E3A8A',
    fontWeight: '600',
  },
  brand: {
    color: '#1E3A8A',
    fontSize: 15,
    fontWeight: 'bold',
  },
  content: {
    padding: 24,
    maxWidth: 800,
    width: '100%',
    alignSelf: 'center',
  },
  title: {
    fontSize: 27,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  subtitle: {
    color: '#64748B',
    marginTop: 8,
    fontSize: 14,
  },
  emptyCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: 28,
    alignItems: 'center',
    marginTop: 40,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  emptyIcon: {
    fontSize: 58,
    marginBottom: 20,
  },
  emptyTitle: {
    fontSize: 19,
    fontWeight: 'bold',
    color: '#0F172A',
    textAlign: 'center',
  },
  emptyDescription: {
    color: '#64748B',
    textAlign: 'center',
    lineHeight: 23,
    marginTop: 12,
  },
  exploreButton: {
    backgroundColor: '#1E3A8A',
    paddingHorizontal: 26,
    paddingVertical: 14,
    borderRadius: 9,
    marginTop: 24,
  },
  exploreButtonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
    fontSize: 15,
  },
});