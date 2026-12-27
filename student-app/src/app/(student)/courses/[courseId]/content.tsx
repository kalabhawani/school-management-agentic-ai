import React, { useEffect, useMemo, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import { ActivityIndicator, FlatList, Platform, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { WebView } from 'react-native-webview';
import { useVideoPlayer, VideoView } from 'expo-video';
import { Directory, File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { studentCourseService } from '@/services/course.service';
import type { StudentDemoMaterial } from '@/types/course';

const API_BASE = (process.env.EXPO_PUBLIC_API_URL || '').replace(/\/+$/, '');

function VideoMaterial({ url }: { url: string }) {
  const player = useVideoPlayer(url, (instance) => { instance.play(); });
  return (
    <VideoView
      player={player}
      style={s.video}
      nativeControls
      contentFit="contain"
      fullscreenOptions={{ enable: true }}
      allowsPictureInPicture
    />
  );
}

export default function CourseContentScreen() {
  const { courseId, materialId } = useLocalSearchParams<{ courseId: string; materialId?: string }>();
  const [items, setItems] = useState<StudentDemoMaterial[]>([]);
  const [selected, setSelected] = useState<StudentDemoMaterial | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [pdfData, setPdfData] = useState<string | null>(null);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    studentCourseService.getDemoMaterials(courseId)
      .then((data) => {
        if (!active) return;
        setItems(data);
        if (materialId) setSelected(data.find((item) => item.id === materialId) ?? null);
      })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : 'Unable to load course content.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [courseId, materialId]);

  const contentUrl = useMemo(() => {
    if (!selected?.content_url) return '';
    return selected.content_url.startsWith('http') ? selected.content_url : `${API_BASE}${selected.content_url}`;
  }, [selected]);

  const downloadMaterial = async () => {
    if (!selected || !contentUrl) return;
    setDownloading(true);
    setError('');
    try {
      const downloads = new Directory(Paths.document, 'AnushkaAcademyDownloads');
      if (!downloads.exists) downloads.create({ idempotent: true, intermediates: true });
      const safeName = selected.original_filename.replace(/[^a-zA-Z0-9._-]/g, '_');
      const file = await File.downloadFileAsync(contentUrl, downloads, { idempotent: true });
      const namedFile = new File(downloads, safeName);
      if (namedFile.exists) namedFile.delete();
      if (file.uri !== namedFile.uri) {
        file.move(namedFile);
      }
      if (await Sharing.isAvailableAsync()) {
        await Sharing.shareAsync(namedFile.uri, {
          mimeType: selected.content_type,
          dialogTitle: `Save ${selected.title}`,
        });
      } else {
        setError('The file was downloaded to the app documents folder, but sharing is unavailable on this device.');
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to download this material.');
    } finally {
      setDownloading(false);
    }
  };

  const isPdf = selected?.content_type.toLowerCase().includes('pdf');

  useEffect(() => {
    let active = true;
    setPdfData(null);
    if (!selected || !selected.content_type.toLowerCase().includes('pdf') || !contentUrl) return;
    setPdfLoading(true);
    fetch(contentUrl)
      .then(async (response) => {
        if (!response.ok) throw new Error('Unable to load this PDF.');
        const bytes = new Uint8Array(await response.arrayBuffer());
        let binary = '';
        const chunkSize = 0x8000;
        for (let offset = 0; offset < bytes.length; offset += chunkSize) {
          binary += String.fromCharCode(...bytes.subarray(offset, offset + chunkSize));
        }
        return btoa(binary);
      })
      .then((base64) => { if (active) setPdfData(base64); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : 'Unable to display this PDF.'); })
      .finally(() => { if (active) setPdfLoading(false); });
    return () => { active = false; };
  }, [selected, contentUrl]);

  return (
    <View style={s.page}>
      <TouchableOpacity onPress={() => selected ? setSelected(null) : router.back()}>
        <Text style={s.back}>← {selected ? 'All course materials' : 'Back to Course'}</Text>
      </TouchableOpacity>
      <Text style={s.title}>{selected ? selected.title : 'Course Content'}</Text>
      <Text style={s.subtitle}>{selected ? selected.description || selected.original_filename : 'Your approved learning materials, available inside the app.'}</Text>

      {selected ? (
        <View style={s.viewerContainer}>
          <View style={s.toolbar}>
            <Text style={s.fileType}>{isPdf ? 'PDF DOCUMENT' : 'VIDEO LESSON'}</Text>
            <TouchableOpacity style={s.downloadButton} disabled={downloading} onPress={() => void downloadMaterial()}>
              <Text style={s.downloadText}>{downloading ? 'Preparing…' : '↓ Download'}</Text>
            </TouchableOpacity>
          </View>
          {isPdf ? (
            pdfLoading || !pdfData ? (
              <ActivityIndicator color="#791A27" style={{ marginTop: 30 }} />
            ) : (
              Platform.OS === 'web' ? (
                React.createElement('iframe', {
                  title: selected?.title || 'PDF document',
                  src: `data:application/pdf;base64,${pdfData}`,
                  style: { width: '100%', height: '100%', minHeight: '420px', border: 0, backgroundColor: '#E5E5E5' },
                })
              ) : (
                <WebView
                  style={s.pdf}
                  originWhitelist={['*']}
                  source={{ html: '<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{margin:0;background:#eee}#pages{padding:8px}canvas{display:block;max-width:100%;height:auto;margin:0 auto 12px;background:white}</style></head><body><div id="pages"></div><script type="module">import * as pdfjsLib from "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/4.4.168/pdf.min.mjs";pdfjsLib.GlobalWorkerOptions.workerSrc="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/4.4.168/pdf.worker.min.mjs";const raw=atob("__PDF_BASE64__");const data=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)data[i]=raw.charCodeAt(i);const pdf=await pdfjsLib.getDocument({data}).promise;const root=document.getElementById("pages");for(let n=1;n<=pdf.numPages;n++){const page=await pdf.getPage(n);const viewport=page.getViewport({scale:1.4});const canvas=document.createElement("canvas");const context=canvas.getContext("2d");canvas.width=viewport.width;canvas.height=viewport.height;root.appendChild(canvas);await page.render({canvasContext:context,viewport}).promise;}</script></body></html>'.replace("__PDF_BASE64__", pdfData) }}
                  onError={() => setError('Unable to display this PDF. Please try downloading it.')}
                />
              )
            )
          ) : (
            <VideoMaterial url={contentUrl} />
          )}
        </View>
      ) : loading ? (
        <ActivityIndicator color="#791A27" style={{ marginTop: 30 }} />
      ) : error && items.length === 0 ? (
        <Text style={s.empty}>{error}</Text>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(item) => item.id}
          contentContainerStyle={s.list}
          ListEmptyComponent={<Text style={s.empty}>No approved PDF or video content has been published for this course yet.</Text>}
          renderItem={({ item }) => {
            const pdf = item.content_type.toLowerCase().includes('pdf');
            return (
              <TouchableOpacity style={s.card} activeOpacity={0.8} onPress={() => { setError(''); setSelected(item); }}>
                <Text style={s.kind}>{pdf ? '📄 PDF DOCUMENT' : '▶ VIDEO LESSON'}</Text>
                <Text style={s.name}>{item.title}</Text>
                {!!item.description && <Text style={s.description}>{item.description}</Text>}
                <Text style={s.open}>View inside app →</Text>
              </TouchableOpacity>
            );
          }}
        />
      )}
      {!!error && selected && <Text style={s.error}>{error}</Text>}
    </View>
  );
}

const s = StyleSheet.create({
  page:{flex:1,backgroundColor:'#F5F5F5',padding:18},back:{color:'#791A27',fontWeight:'800'},
  title:{fontSize:25,fontWeight:'900',color:'#222',marginTop:20},subtitle:{color:'#777',marginTop:6,lineHeight:20},
  list:{paddingTop:18,paddingBottom:25},card:{backgroundColor:'#FFF',padding:17,borderRadius:12,marginBottom:12},
  kind:{color:'#791A27',fontWeight:'900',fontSize:12},name:{color:'#222',fontWeight:'800',fontSize:16,marginTop:8},
  description:{color:'#777',marginTop:6,lineHeight:19},open:{color:'#791A27',fontWeight:'800',marginTop:14},
  empty:{color:'#777',textAlign:'center',marginTop:35,lineHeight:22},
  viewerContainer:{flex:1,marginTop:16,backgroundColor:'#FFF',borderRadius:12,overflow:'hidden'},
  toolbar:{minHeight:56,paddingHorizontal:12,flexDirection:'row',alignItems:'center',justifyContent:'space-between',borderBottomWidth:1,borderBottomColor:'#EEE'},
  fileType:{fontSize:11,fontWeight:'900',color:'#791A27'},
  downloadButton:{backgroundColor:'#791A27',paddingHorizontal:14,paddingVertical:9,borderRadius:8},
  downloadText:{color:'#FFF',fontWeight:'800',fontSize:12},
  pdf:{flex:1,minHeight:420,backgroundColor:'#E5E5E5'},video:{width:'100%',height:260,backgroundColor:'#000'},
  error:{color:'#B42318',marginTop:12,fontSize:12},
});
