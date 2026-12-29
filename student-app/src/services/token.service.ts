import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

const ACCESS_TOKEN_KEY = 'student_access_token';

// Keep the web token scoped to the current browser tab. Unlike memory-only
// storage, sessionStorage survives a page reload so protected deep links can
// restore the signed-in session; it is cleared when the tab session ends.
let webAccessToken: string | null = null;

function getWebAccessToken(): string | null {
  if (typeof window === 'undefined') return webAccessToken;
  try {
    return window.sessionStorage.getItem(ACCESS_TOKEN_KEY) ?? webAccessToken;
  } catch {
    return webAccessToken;
  }
}

function setWebAccessToken(token: string): void {
  webAccessToken = token;
  if (typeof window === 'undefined') return;
  try {
    window.sessionStorage.setItem(ACCESS_TOKEN_KEY, token);
  } catch {
    // Continue with the in-memory token if browser storage is unavailable.
  }
}

function clearWebAccessToken(): void {
  webAccessToken = null;
  if (typeof window === 'undefined') return;
  try {
    window.sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  } catch {
    // Clearing in-memory state is still effective for the current app instance.
  }
}

export const tokenService = {
  async getAccessToken(): Promise<string | null> {
    if (Platform.OS === 'web') {
      return getWebAccessToken();
    }

    return SecureStore.getItemAsync(ACCESS_TOKEN_KEY);
  },

  async setAccessToken(token: string): Promise<void> {
    if (Platform.OS === 'web') {
      setWebAccessToken(token);
      return;
    }

    await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, token);
  },

  async removeAccessToken(): Promise<void> {
    if (Platform.OS === 'web') {
      clearWebAccessToken();
      return;
    }

    await SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY);
  },
};
