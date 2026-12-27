import { Platform } from 'react-native';
import * as FileSystem from 'expo-file-system/legacy';

interface CatalogCacheEntry<T> {
  version: string;
  data: T;
  savedAt: number;
}

const CACHE_PREFIX = 'training_academy_catalog_';

function webKey(key: string): string {
  return `${CACHE_PREFIX}${key}`;
}

function nativeUri(key: string): string {
  const safeKey = key.replace(/[^a-zA-Z0-9_-]/g, '_');
  return `${FileSystem.documentDirectory ?? ''}${CACHE_PREFIX}${safeKey}.json`;
}

export const catalogCacheService = {
  async read<T>(key: string): Promise<CatalogCacheEntry<T> | null> {
    try {
      const raw = Platform.OS === 'web'
        ? globalThis.localStorage?.getItem(webKey(key))
        : await FileSystem.readAsStringAsync(nativeUri(key));
      if (!raw) return null;
      return JSON.parse(raw) as CatalogCacheEntry<T>;
    } catch {
      return null;
    }
  },

  async write<T>(key: string, entry: CatalogCacheEntry<T>): Promise<void> {
    try {
      const raw = JSON.stringify(entry);
      if (Platform.OS === 'web') {
        globalThis.localStorage?.setItem(webKey(key), raw);
        return;
      }

      const directory = FileSystem.documentDirectory;
      if (!directory) return;
      const info = await FileSystem.getInfoAsync(directory);
      if (!info.exists) await FileSystem.makeDirectoryAsync(directory, { intermediates: true });
      await FileSystem.writeAsStringAsync(nativeUri(key), raw);
    } catch {
      // Catalogue loading must still succeed when device storage is unavailable.
    }
  },

  async clearAll(): Promise<void> {
    if (Platform.OS === 'web') {
      const keys = Object.keys(globalThis.localStorage ?? {});
      keys.filter((key) => key.startsWith(CACHE_PREFIX)).forEach((key) => globalThis.localStorage.removeItem(key));
      return;
    }

    const directory = FileSystem.documentDirectory;
    if (!directory) return;
    const files = await FileSystem.readDirectoryAsync(directory).catch(() => []);
    await Promise.all(files
      .filter((file) => file.startsWith(CACHE_PREFIX))
      .map((file) => FileSystem.deleteAsync(`${directory}${file}`, { idempotent: true })));
  },
};
