import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import { ActivityIndicator, ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseDetail } from '@/types/course';

export default function CourseInformationScreen() {
  const { courseId, purchased } = useLocalSearchParams<{ courseId: string; purchased?: string }>();
  const isPurchased = purchased === 'true';
  const [course, setCourse] = useState<StudentCourseDetail | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    const load = async () => {
      const cached = await studentCourseService.getCachedCourseDetail(courseId);
      if (active && cached) setCourse(cached);
      try {
        const latest = await studentCourseService.syncCourseDetail(courseId);
        if (active) { setCourse(latest); setError(''); }
      } catch (e) {
        if (active && !cached) setError(e instanceof Error ? e.message : 'Unable to load details.');
      }
    };
    void load();
    return () => { active = false; };
  }, [courseId]);
  if (error) return <View style={s.center}><Text>{error}</Text></View>;
  if (!course) return <View style={s.center}><ActivityIndicator color="#791A27" /></View>;
  return <ScrollView style={s.page} contentContainerStyle={s.content}>
    <TouchableOpacity onPress={() => router.back()}><Text style={s.link}>← Back to Course</Text></TouchableOpacity>
    <Text style={s.eyebrow}>{course.exam_title}</Text><Text style={s.title}>{course.name}</Text>
    <Text style={s.heading}>About this Course</Text><Text style={s.body}>{course.description}</Text>
    <View style={s.card}>
      <Text style={s.label}>Schedule / Date & Time</Text><Text style={s.value}>{course.schedule || 'Schedule will be shared by faculty.'}</Text>
      <Text style={s.label}>Duration</Text><Text style={s.value}>{course.duration}</Text>
      <Text style={s.label}>Price</Text><Text style={s.value}>{Number(course.price) === 0 ? 'FREE' : `₹${course.price}`}</Text>
      <Text style={s.label}>Faculty</Text><Text style={s.value}>{course.faculty_name || 'Academy Faculty'}</Text>
    </View>
    {!isPurchased ? <TouchableOpacity style={s.buy} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]/buy', params: { courseId } })}><Text style={s.buyText}>Buy Now</Text></TouchableOpacity> : null}
  </ScrollView>;
}
const s = StyleSheet.create({
  page:{flex:1,backgroundColor:'#F5F5F5'},content:{padding:20},center:{flex:1,justifyContent:'center',alignItems:'center'},
  link:{color:'#791A27',fontWeight:'800',marginBottom:22},eyebrow:{color:'#791A27',fontWeight:'800'},title:{fontSize:26,fontWeight:'900',color:'#222',marginTop:6},
  heading:{fontSize:19,fontWeight:'900',color:'#222',marginTop:25,marginBottom:8},body:{fontSize:15,lineHeight:24,color:'#555'},
  card:{backgroundColor:'#FFF',padding:18,borderRadius:12,marginTop:22,gap:7},label:{color:'#888',fontSize:12,marginTop:9},value:{color:'#222',fontSize:15,fontWeight:'700'},
  buy:{backgroundColor:'#791A27',padding:16,borderRadius:9,alignItems:'center',marginTop:20},buyText:{color:'#FFF',fontWeight:'900'},
});
