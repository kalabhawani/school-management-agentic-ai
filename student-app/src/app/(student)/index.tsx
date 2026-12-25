import { router } from 'expo-router';
import {
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';

import { useAuth } from '@/contexts/auth-context';

export default function StudentHomeScreen() {
  const { student, logout } = useAuth();

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
    >
      <View style={styles.header}>
        <View>
          <Text style={styles.brand}>ANUSHKA ACADEMY</Text>
          <Text style={styles.subtitle}>Your learning journey starts here</Text>
        </View>

        <TouchableOpacity
          onPress={() => void logout()}
          style={styles.logoutButton}
        >
          <Text style={styles.logoutText}>Logout</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.welcomeCard}>
        <Text style={styles.greeting}>Welcome back,</Text>
        <Text style={styles.studentName}>
          {student?.full_name ?? 'Student'}!
        </Text>
        <Text style={styles.welcomeDescription}>
          Continue learning and achieve your goals.
        </Text>
      </View>

      <Text style={styles.sectionTitle}>Start Learning</Text>

      <TouchableOpacity
        style={styles.actionCard}
        onPress={() => router.push('/courses')}
      >
        <Text style={styles.actionIcon}>📚</Text>
        <View style={styles.actionContent}>
          <Text style={styles.actionTitle}>Explore Courses</Text>
          <Text style={styles.actionDescription}>
            Discover courses and learning opportunities.
          </Text>
        </View>
        <Text style={styles.arrow}>›</Text>
      </TouchableOpacity>

      <TouchableOpacity
        style={styles.actionCard}
        onPress={() => router.push('/my-learning')}
      >
        <Text style={styles.actionIcon}>🎓</Text>
        <View style={styles.actionContent}>
          <Text style={styles.actionTitle}>My Learning</Text>
          <Text style={styles.actionDescription}>
            Access your enrolled courses.
          </Text>
        </View>
        <Text style={styles.arrow}>›</Text>
      </TouchableOpacity>

      <View style={styles.footer}>
        <Text style={styles.footerText}>
          Anushka Academy
        </Text>
        <Text style={styles.footerSubtext}>
          Learn Today. Lead Tomorrow.
        </Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F8FAFC',
  },
  content: {
    padding: 24,
    paddingTop: 40,
    width: '100%',
    maxWidth: 800,
    alignSelf: 'center',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 32,
  },
  brand: {
    fontSize: 22,
    fontWeight: 'bold',
    color: '#1E3A8A',
  },
  subtitle: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 5,
  },
  logoutButton: {
    backgroundColor: '#FEE2E2',
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 8,
  },
  logoutText: {
    color: '#DC2626',
    fontWeight: '600',
  },
  welcomeCard: {
    backgroundColor: '#1E3A8A',
    padding: 28,
    borderRadius: 18,
    marginBottom: 32,
  },
  greeting: {
    color: '#DBEAFE',
    fontSize: 16,
  },
  studentName: {
    color: '#FFFFFF',
    fontSize: 28,
    fontWeight: 'bold',
    marginTop: 6,
  },
  welcomeDescription: {
    color: '#DBEAFE',
    fontSize: 14,
    marginTop: 12,
  },
  sectionTitle: {
    fontSize: 21,
    fontWeight: 'bold',
    color: '#0F172A',
    marginBottom: 16,
  },
  actionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 14,
    marginBottom: 14,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  actionIcon: {
    fontSize: 30,
    marginRight: 16,
  },
  actionContent: {
    flex: 1,
  },
  actionTitle: {
    fontSize: 17,
    fontWeight: 'bold',
    color: '#1E293B',
  },
  actionDescription: {
    color: '#64748B',
    fontSize: 13,
    marginTop: 5,
  },
  arrow: {
    fontSize: 28,
    color: '#64748B',
  },
  footer: {
    alignItems: 'center',
    marginTop: 36,
    marginBottom: 24,
  },
  footerText: {
    color: '#1E3A8A',
    fontSize: 16,
    fontWeight: 'bold',
  },
  footerSubtext: {
    color: '#94A3B8',
    fontSize: 12,
    marginTop: 5,
  },
});
