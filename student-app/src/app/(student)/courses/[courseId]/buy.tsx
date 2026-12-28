import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import { ActivityIndicator, Image, ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseDetail } from '@/types/course';

export default function BuyCourseScreen() {
  const { courseId } = useLocalSearchParams<{ courseId: string }>();
  const [course, setCourse] = useState<StudentCourseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    const load = async () => {
      const cached = await studentCourseService.getCachedCourseDetail(courseId);
      if (active && cached) { setCourse(cached); setLoading(false); }
      try {
        const latest = await studentCourseService.syncCourseDetail(courseId);
        if (active) { setCourse(latest); setError(''); }
      } catch (e) {
        if (active && !cached) setError(e instanceof Error ? e.message : 'Unable to load Course.');
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => { active = false; };
  }, [courseId]);

  if (loading) return <View style={s.center}><ActivityIndicator color="#791A27" /></View>;
  if (!course) return <View style={s.center}><Text>{error || 'Course not found.'}</Text></View>;
  return <ScrollView style={s.page} contentContainerStyle={s.content}>
    <TouchableOpacity onPress={() => router.back()}><Text style={s.link}>← Back</Text></TouchableOpacity>
    {course.exam_thumbnail_url ? <Image source={{ uri: course.exam_thumbnail_url }} style={s.banner} resizeMode="cover" /> : null}
    <Text style={s.eyebrow}>COURSE ACTIVATION</Text><Text style={s.title}>{course.name}</Text>
    <View style={s.card}>
      <Text style={s.label}>Exam</Text><Text style={s.value}>{course.exam_title}</Text>
      <Text style={s.label}>Duration</Text><Text style={s.value}>{course.duration}</Text>
      <Text style={s.label}>Price</Text><Text style={s.price}>{Number(course.price) === 0 ? 'FREE' : `₹${course.price}`}</Text>
      <Text style={s.label}>Faculty</Text><Text style={s.value}>{course.faculty_name || 'Academy Faculty'}</Text>
      <Text style={s.label}>What you will cover</Text><Text style={s.body}>{course.description}</Text>
      <Text style={s.label}>Schedule</Text><Text style={s.value}>{course.schedule}</Text>
    </View>
    <View style={s.actions}>
      <TouchableOpacity style={s.buy} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]/payment', params: { courseId } })}><Text style={s.buyText}>Proceed to Payment</Text></TouchableOpacity>
      <TouchableOpacity style={s.demo} onPress={() => router.push({ pathname: '/(student)/courses/[courseId]/demo', params: { courseId } })}><Text style={s.demoText}>Demo</Text></TouchableOpacity>
    </View>
    <Text style={s.note}>Demo mode: no payment is collected. Tapping Buy creates a confirmed demo purchase.</Text>
  </ScrollView>;
}
const s = StyleSheet.create({
  page:{flex:1,backgroundColor:'#F5F5F5'},content:{padding:20},center:{flex:1,justifyContent:'center',alignItems:'center'},
  link:{color:'#791A27',fontWeight:'800',marginBottom:20},banner:{width:'100%',height:175,borderRadius:12,marginBottom:18,backgroundColor:'#791A27'},eyebrow:{color:'#791A27',fontWeight:'900',fontSize:12},title:{fontSize:27,fontWeight:'900',color:'#222',marginTop:7},
  card:{backgroundColor:'#FFF',padding:18,borderRadius:12,marginTop:20,gap:6},label:{color:'#888',fontSize:12,marginTop:10},value:{color:'#222',fontWeight:'700',fontSize:15},
  price:{color:'#791A27',fontWeight:'900',fontSize:23},body:{color:'#555',fontSize:14,lineHeight:22},
  actions:{flexDirection:'row',gap:12,marginTop:18},buy:{flex:1,backgroundColor:'#791A27',padding:16,borderRadius:9,alignItems:'center'},buyText:{color:'#FFF',fontWeight:'900'},
  demo:{flex:1,borderWidth:1,borderColor:'#791A27',padding:15,borderRadius:9,alignItems:'center'},demoText:{color:'#791A27',fontWeight:'800'},
  note:{color:'#888',fontSize:12,lineHeight:18,marginTop:14,textAlign:'center'},
});
