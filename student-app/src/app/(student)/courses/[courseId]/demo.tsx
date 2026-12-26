import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import { ActivityIndicator, FlatList, Linking, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { API_CONFIG } from '@/constants/config';
import { studentCourseService } from '@/services/course.service';
import { tokenService } from '@/services/token.service';
import type { StudentDemoMaterial } from '@/types/course';

export default function CourseDemoScreen() {
  const { courseId } = useLocalSearchParams<{ courseId: string }>();
  const [items, setItems] = useState<StudentDemoMaterial[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    studentCourseService.getDemoMaterials(courseId).then((data) => { if (active) setItems(data); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : 'Unable to load demo content.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [courseId]);
  const openMaterial = async (item: StudentDemoMaterial) => {
    const token = await tokenService.getAccessToken();
    if (!token) { setError('Your session has expired. Please log in again.'); return; }
    // Open the authenticated content route through the API using a short-lived token URL.
    const url = `${API_CONFIG.BASE_URL}${item.content_url}?access_token=${encodeURIComponent(token)}`;
    await Linking.openURL(url);
  };
  return <View style={s.page}>
    <TouchableOpacity onPress={() => router.back()}><Text style={s.link}>← Back to Course</Text></TouchableOpacity>
    <Text style={s.title}>Course Demo</Text><Text style={s.subtitle}>Approved sample PDFs and videos shared by faculty.</Text>
    {loading ? <ActivityIndicator color="#791A27" style={{marginTop:30}} /> : error ? <Text style={s.empty}>{error}</Text> : (
      <FlatList data={items} keyExtractor={(item) => item.id} contentContainerStyle={s.list}
        ListEmptyComponent={<Text style={s.empty}>No approved demo PDF or video is available for this Course yet.</Text>}
        renderItem={({item}) => <TouchableOpacity style={s.card} onPress={() => void openMaterial(item)}>
          <Text style={s.type}>{item.content_type === 'application/pdf' ? '📄 PDF' : '▶ VIDEO'}</Text>
          <Text style={s.name}>{item.title}</Text>
          {!!item.description && <Text style={s.description}>{item.description}</Text>}
          <Text style={s.open}>Open demo content →</Text>
        </TouchableOpacity>}
      />
    )}
  </View>;
}
const s = StyleSheet.create({
  page:{flex:1,backgroundColor:'#F5F5F5',padding:18},link:{color:'#791A27',fontWeight:'800'},title:{fontSize:25,fontWeight:'900',color:'#222',marginTop:20},
  subtitle:{color:'#777',marginTop:6,lineHeight:20},list:{paddingTop:18,paddingBottom:25},card:{backgroundColor:'#FFF',padding:17,borderRadius:12,marginBottom:12},
  type:{color:'#791A27',fontWeight:'900',fontSize:12},name:{color:'#222',fontWeight:'800',fontSize:16,marginTop:8},description:{color:'#777',marginTop:6},
  open:{color:'#791A27',fontWeight:'800',marginTop:14},empty:{color:'#777',textAlign:'center',marginTop:35,lineHeight:22},
});
