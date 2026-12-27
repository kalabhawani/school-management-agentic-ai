import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';
import type { StudentResponse } from '@/types/auth';

const STORAGE_KEY = 'training_academy_offline_session_v1';
const OFFLINE_VALIDITY_MS = 30 * 24 * 60 * 60 * 1000;

interface OfflineSession {
  student: StudentResponse;
  expiresAt: number;
}

export const offlineSessionService = {
  async save(student: StudentResponse): Promise<void> {
    const value: OfflineSession = {
      student,
      expiresAt: Date.now() + OFFLINE_VALIDITY_MS,
    };
    const serialized = JSON.stringify(value);
    if (Platform.OS === 'web') {
      globalThis.localStorage?.setItem(STORAGE_KEY, serialized);
      return;
    }
    await SecureStore.setItemAsync(STORAGE_KEY, serialized);
  },

  async restore(): Promise<StudentResponse | null> {
    try {
      const raw = Platform.OS === 'web'
        ? globalThis.localStorage?.getItem(STORAGE_KEY)
        : await SecureStore.getItemAsync(STORAGE_KEY);
      if (!raw) return null;
      const session = JSON.parse(raw) as OfflineSession;
      if (!session.student?.id || !Number.isFinite(session.expiresAt) || Date.now() >= session.expiresAt) {
        await this.clear();
        return null;
      }
      return session.student;
    } catch {
      return null;
    }
  },

  async clear(): Promise<void> {
    if (Platform.OS === 'web') {
      globalThis.localStorage?.removeItem(STORAGE_KEY);
      return;
    }
    await SecureStore.deleteItemAsync(STORAGE_KEY);
  },
};
