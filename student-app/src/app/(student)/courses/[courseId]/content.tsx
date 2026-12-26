import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import { ActivityIndicator, FlatList, Linking, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { studentCourseService } from '@/services/course.service';
import type { StudentDemoMaterial } from '@/types/course';

export default function CourseContentScreen() {
  const { courseId } = useLocalSearchParams<{ courseId: string }>();
  const [items, setItems] = useState<StudentDemoMaterial[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    studentCourseService.getDemoMaterials(courseId)
      .then((data) => { if (active) setItems(data); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : 'Unable to load Course content.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [courseId]);

  const openMaterial = async (item: StudentDemoMaterial) => {
    if (!item.content_url) {
      setError('The content URL is not configured.');
      return;
    }
    const url = item.content_url.startsWith('http')
      ? item.content_url
      : `${(process.env.EXPO_PUBLIC_API_URL || '').replace(/\/+$/, '')}${item.content_url}`;
    try {
      await Linking.openURL(url);
    } catch {
      setError('Unable to open this file. Please try again.');
    }
  };

  return (
    <View style={s.page}>
      <TouchableOpacity onPress={() => router.back()}><Text style={s.back}>← Back to Course</Text></TouchableOpacity>
      <Text style={s.title}>Course Content</Text>
      <Text style={s.subtitle}>Your approved learning materials, shared by faculty.</Text>
      {loading ? <ActivityIndicator color="#791A27" style={{ marginTop: 30 }} /> : error ? (
        <Text style={s.empty}>{error}</Text>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(item) => item.id}
          contentContainerStyle={s.list}
          ListEmptyComponent={<Text style={s.empty}>No PDF or video content has been published for this Course yet. Please check again later.</Text>}
          renderItem={({ item }) => {
            const isPdf = item.content_type.toLowerCase().includes('pdf');
            return (
              <TouchableOpacity style={s.card} activeOpacity={0.8} onPress={() => void openMaterial(item)}>
                <Text style={s.kind}>{isPdf ? '📄 PDF DOCUMENT' : '▶ VIDEO / LEARNING RESOURCE'}</Text>
                <Text style={s.name}>{item.title}</Text>
                {!!item.description && <Text style={s.description}>{item.description}</Text>}
                <Text style={s.open}>Open content →</Text>
              </TouchableOpacity>
            );
          }}
        />
      )}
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
});
