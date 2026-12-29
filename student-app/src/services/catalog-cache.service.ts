import { Platform } from 'react-native';
import * as FileSystem from 'expo-file-system/legacy';

interface CatalogCacheEntry<T> {
  version: string;
  data: T;
  savedAt: number;
}

const CACHE_PREFIX = 'training_academy_catalog_';
let activeAccountId: string | null = null;

function scopedKey(key: string): string {
  const account = activeAccountId?.replace(/[^a-zA-Z0-9_-]/g, '_');
  return account ? `account_${account}_${key}` : key;
}

function webKey(key: string): string {
  return `${CACHE_PREFIX}${scopedKey(key)}`;
}

function nativeUri(key: string): string {
  const safeKey = scopedKey(key).replace(/[^a-zA-Z0-9_-]/g, '_');
  return `${FileSystem.documentDirectory ?? ''}${CACHE_PREFIX}${safeKey}.json`;
}

export const catalogCacheService = {
  async setAccountId(accountId: string): Promise<void> {
    if (!accountId || activeAccountId === accountId) return;
    activeAccountId = accountId;

    // Assign any pre-account-scoping cache created by the previous app version
    // to the first authenticated account on this device.
    if (Platform.OS === 'web') {
      const storage = globalThis.localStorage;
      if (!storage) return;
      const legacyKeys = Object.keys(storage).filter(
        (key) => key.startsWith(CACHE_PREFIX) && !key.startsWith(`${CACHE_PREFIX}account_`),
      );
      for (const oldKey of legacyKeys) {
        const suffix = oldKey.slice(CACHE_PREFIX.length);
        const target = webKey(suffix);
        if (storage.getItem(target) === null) {
          const value = storage.getItem(oldKey);
          if (value !== null) storage.setItem(target, value);
        }
        storage.removeItem(oldKey);
      }
      return;
    }

    const directory = FileSystem.documentDirectory;
    if (!directory) return;
    const files = await FileSystem.readDirectoryAsync(directory).catch(() => []);
    // Repair files created by the previous migration bug, which appended .json twice.
    for (const filename of files.filter(
      (name) => name.startsWith(CACHE_PREFIX) && name.endsWith('.json.json'),
    )) {
      const oldUri = `${directory}${filename}`;
      const newUri = `${directory}${filename.slice(0, -5)}`;
      try {
        const targetInfo = await FileSystem.getInfoAsync(newUri);
        if (!targetInfo.exists) {
          const value = await FileSystem.readAsStringAsync(oldUri);
          await FileSystem.writeAsStringAsync(newUri, value);
        }
        await FileSystem.deleteAsync(oldUri, { idempotent: true });
      } catch {
        // Keep the original file if repair fails.
      }
    }
    for (const filename of files.filter(
      (name) => name.startsWith(CACHE_PREFIX) && !name.startsWith(`${CACHE_PREFIX}account_`),
    )) {
      const oldUri = `${directory}${filename}`;
      const suffix = filename.slice(CACHE_PREFIX.length).replace(/(\.json)+$/, '');
      const newUri = nativeUri(suffix);
      try {
        const targetInfo = await FileSystem.getInfoAsync(newUri);
        if (!targetInfo.exists) {
          const value = await FileSystem.readAsStringAsync(oldUri);
          await FileSystem.writeAsStringAsync(newUri, value);
        }
        await FileSystem.deleteAsync(oldUri, { idempotent: true });
      } catch {
        // A failed migration must not prevent the student from signing in.
      }
    }
  },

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
      const storage = globalThis.localStorage;
      if (!storage) return;
      Object.keys(storage).filter((key) => key.startsWith(CACHE_PREFIX))
        .forEach((key) => storage.removeItem(key));
      return;
    }
    const directory = FileSystem.documentDirectory;
    if (!directory) return;
    const files = await FileSystem.readDirectoryAsync(directory).catch(() => []);
    await Promise.all(files.filter((file) => file.startsWith(CACHE_PREFIX))
      .map((file) => FileSystem.deleteAsync(`${directory}${file}`, { idempotent: true })));
  },
};
