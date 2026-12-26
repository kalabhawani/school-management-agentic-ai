import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import {
  ActivityIndicator,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import * as FileSystem from 'expo-file-system/legacy';
import { PdfView } from '@kishannareshpal/expo-pdf';
import { useVideoPlayer, VideoView } from 'expo-video';

import { API_CONFIG, COURSE_ENDPOINTS } from '@/constants/config';
import { tokenService } from '@/services/token.service';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseMaterial } from '@/types/course';

export default function CourseMaterialViewerScreen() {
  const { materialId } = useLocalSearchParams<{ materialId: string }>();
  const [material, setMaterial] = useState<StudentCourseMaterial | null>(null);
  const [pdfUri, setPdfUri] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const player = useVideoPlayer(null);

  useEffect(() => {
    let isMounted = true;

    async function loadMaterial() {
      try {
        setIsLoading(true);
        setError(null);

        const [details, token] = await Promise.all([
          studentCourseService.getMaterial(materialId),
          tokenService.getAccessToken(),
        ]);

        if (!token) {
          throw new Error('Your session has expired. Please sign in again.');
        }
        if (isMounted) setMaterial(details);

        const contentUrl =
          `${API_CONFIG.BASE_URL}${COURSE_ENDPOINTS.MATERIAL_CONTENT(materialId)}`;

        if (details.content_type === 'application/pdf') {
          if (!FileSystem.cacheDirectory) {
            throw new Error('Local cache storage is unavailable.');
          }

          const localUri =
            `${FileSystem.cacheDirectory}course-material-${details.id}.pdf`;
          const download = await FileSystem.downloadAsync(
            contentUrl,
            localUri,
            {
              headers: { Authorization: `Bearer ${token}` },
            },
          );

          if (download.status < 200 || download.status >= 300) {
            throw new Error('Unable to download this PDF.');
          }
          if (isMounted) setPdfUri(download.uri);
        } else if (details.content_type === 'video/mp4') {
          await player.replaceAsync({
            uri: contentUrl,
            contentType: 'progressive',
            headers: { Authorization: `Bearer ${token}` },
            metadata: { title: details.title },
          });
          if (isMounted) player.play();
        } else {
          throw new Error('This file format is not supported.');
        }
      } catch (err) {
        if (isMounted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to open this course material.',
          );
        }
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }

    if (materialId) void loadMaterial();
    return () => {
      isMounted = false;
      player.pause();
    };
  }, [materialId, player]);

  const isPdf = material?.content_type === 'application/pdf';

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity
          onPress={() => {
            player.pause();
            router.back();
          }}
          style={styles.backButton}
        >
          <Text style={styles.backText}>← Back</Text>
        </TouchableOpacity>
        <Text style={styles.headerTitle} numberOfLines={1}>
          {material?.title ?? 'Course Material'}
        </Text>
      </View>

      {isLoading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color="#1E3A8A" />
          <Text style={styles.statusText}>Loading course material...</Text>
        </View>
      ) : error ? (
        <View style={styles.center}>
          <Text style={styles.errorTitle}>Unable to open material</Text>
          <Text style={styles.errorText}>{error}</Text>
          <TouchableOpacity style={styles.retryButton} onPress={() => router.back()}>
            <Text style={styles.retryText}>Back to Course</Text>
          </TouchableOpacity>
        </View>
      ) : isPdf && pdfUri ? (
        <View style={styles.viewer}>
          <PdfView
            uri={pdfUri}
            style={styles.pdf}
            fitMode="width"
            doubleTapToZoom
            onError={({ message }) => setError(message)}
          />
        </View>
      ) : material?.content_type === 'video/mp4' ? (
        <View style={styles.videoContainer}>
          <VideoView
            player={player}
            style={styles.video}
            nativeControls
            contentFit="contain"
            fullscreenOptions={{ enable: true }}
            allowsPictureInPicture
          />
          <Text style={styles.videoTitle}>{material.title}</Text>
          <Text style={styles.videoSubtitle}>{material.batch_name}</Text>
        </View>
      ) : (
        <View style={styles.center}>
          <Text style={styles.errorText}>No viewer available for this file.</Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0F172A' },
  header: {
    minHeight: 58,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#E2E8F0',
  },
  backButton: { paddingRight: 14, paddingVertical: 6 },
  backText: { color: '#1E3A8A', fontWeight: '700', fontSize: 14 },
  headerTitle: { flex: 1, color: '#0F172A', fontSize: 15, fontWeight: '700' },
  viewer: { flex: 1, backgroundColor: '#334155' },
  pdf: { flex: 1, width: '100%' },
  videoContainer: {
    flex: 1,
    justifyContent: 'center',
    padding: 16,
    backgroundColor: '#0F172A',
  },
  video: {
    width: '100%',
    aspectRatio: 16 / 9,
    backgroundColor: '#000000',
    borderRadius: 12,
  },
  videoTitle: { color: '#FFFFFF', fontSize: 18, fontWeight: '700', marginTop: 20 },
  videoSubtitle: { color: '#CBD5E1', marginTop: 6, fontSize: 13 },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 28,
    backgroundColor: '#F8FAFC',
  },
  statusText: { marginTop: 12, color: '#64748B' },
  errorTitle: { color: '#0F172A', fontSize: 18, fontWeight: 'bold' },
  errorText: { color: '#DC2626', textAlign: 'center', marginTop: 10, lineHeight: 22 },
  retryButton: {
    backgroundColor: '#1E3A8A',
    paddingHorizontal: 22,
    paddingVertical: 12,
    borderRadius: 9,
    marginTop: 20,
  },
  retryText: { color: '#FFFFFF', fontWeight: '700' },
});
