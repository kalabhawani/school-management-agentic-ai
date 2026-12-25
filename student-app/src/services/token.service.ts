
import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

const ACCESS_TOKEN_KEY = 'student_access_token';

// Web access tokens remain in memory, never localStorage.
let webAccessToken: string | null = null;

export const tokenService = {
  async getAccessToken(): Promise<string | null> {
    if (Platform.OS === 'web') {
      return webAccessToken;
    }

    return SecureStore.getItemAsync(ACCESS_TOKEN_KEY);
  },

  async setAccessToken(token: string): Promise<void> {
    if (Platform.OS === 'web') {
      webAccessToken = token;
      return;
    }

    await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, token);
  },

  async removeAccessToken(): Promise<void> {
    if (Platform.OS === 'web') {
      webAccessToken = null;
      return;
    }

    await SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY);
  },
};
