import { useEffect, useState } from 'react';
import { router, useLocalSearchParams } from 'expo-router';
import {
  ActivityIndicator, Alert, ScrollView, StyleSheet, Text, TouchableOpacity, View,
} from 'react-native';
import { studentCourseService } from '@/services/course.service';
import type { StudentCourseDetail } from '@/types/course';

export default function DemoPaymentScreen() {
  const { courseId } = useLocalSearchParams<{ courseId: string }>();
  const [course, setCourse] = useState<StudentCourseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [paying, setPaying] = useState(false);
  const [online, setOnline] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    const load = async () => {
      const cached = await studentCourseService.getCachedCourseDetail(courseId);
      if (active && cached) { setCourse(cached); setLoading(false); }
      try {
        const latest = await studentCourseService.getCourseDetailOnline(courseId);
        if (active) { setCourse(latest); setOnline(true); setError(''); }
      } catch (e) {
        if (active) {
          setOnline(false);
          if (!cached) setError(e instanceof Error ? e.message : 'Unable to load Course.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => { active = false; };
  }, [courseId]);

  const confirmPayment = async () => {
    try {
      if (!online) {
        Alert.alert('Internet connection required', 'Checkout details are available offline, but payment and purchase confirmation require a connection to the Training Academy server.');
        return;
      }
      setPaying(true);
      await studentCourseService.purchaseCourse(courseId);
      Alert.alert('Payment successful', 'Your demo payment is complete and the Course is now active.', [
        { text: 'Open My Courses', onPress: () => router.replace('/my-courses') },
      ]);
    } catch (e) {
      Alert.alert('Payment failed', e instanceof Error ? e.message : 'Please try again.');
    } finally {
      setPaying(false);
    }
  };

  if (loading) return <View style={s.center}><ActivityIndicator color="#791A27" /></View>;
  if (!course) return <View style={s.center}><Text>{error || 'Course not found.'}</Text></View>;

  return (
    <ScrollView style={s.page} contentContainerStyle={s.content}>
      <TouchableOpacity onPress={() => router.back()}><Text style={s.back}>← Back to Course</Text></TouchableOpacity>
      <Text style={s.eyebrow}>SECURE CHECKOUT · DEMO ONLY</Text>
      <Text style={s.title}>Payment</Text>
      <View style={s.summary}>
        <Text style={s.courseName}>{course.name}</Text>
        <Text style={s.amount}>{Number(course.price) === 0 ? 'FREE' : `₹${course.price}`}</Text>
      </View>
      <View style={s.notice}>
        <Text style={s.noticeTitle}>Demo payment gateway</Text>
        <Text style={s.noticeText}>These sample card details are prefilled for demonstration. No real card is charged and no card details are stored or sent.</Text>
      </View>
      <View style={s.card}>
        <Text style={s.cardHeading}>Card details</Text>
        <Text style={s.label}>Cardholder name</Text>
        <View style={s.field}><Text style={s.fieldText}>DEMO STUDENT</Text></View>
        <Text style={s.label}>Card number</Text>
        <View style={s.field}><Text style={s.fieldText}>4242 4242 4242 4242</Text></View>
        <View style={s.inline}>
          <View style={s.half}>
            <Text style={s.label}>Expiry date</Text>
            <View style={s.field}><Text style={s.fieldText}>12/30</Text></View>
          </View>
          <View style={s.half}>
            <Text style={s.label}>CVV</Text>
            <View style={s.field}><Text style={s.fieldText}>123</Text></View>
          </View>
        </View>
      </View>
      {!online && <View style={s.offlineNotice}><Text style={s.offlineText}>Offline mode: checkout is available to view. Reconnect to continue with payment.</Text></View>}
      <TouchableOpacity style={[s.payButton, (!online || paying) && s.disabled]} disabled={!online || paying} onPress={() => void confirmPayment()}>
        <Text style={s.payText}>{paying ? 'Processing…' : `Pay ${Number(course.price) === 0 ? '₹0' : `₹${course.price}`}`}</Text>
      </TouchableOpacity>
      <Text style={s.footer}>Simulation only · Actual payment integration will be added later.</Text>
    </ScrollView>
  );
}

const s = StyleSheet.create({
  page:{flex:1,backgroundColor:'#F5F5F5'},content:{padding:20,paddingBottom:35},center:{flex:1,justifyContent:'center',alignItems:'center'},
  back:{color:'#791A27',fontWeight:'800',marginBottom:22},eyebrow:{color:'#791A27',fontWeight:'900',fontSize:11,letterSpacing:0.8},
  title:{fontSize:28,fontWeight:'900',color:'#222',marginTop:7},summary:{backgroundColor:'#FFF',padding:17,borderRadius:12,marginTop:18,flexDirection:'row',justifyContent:'space-between',alignItems:'center',gap:12},
  courseName:{flex:1,color:'#222',fontWeight:'800',fontSize:15},amount:{color:'#791A27',fontSize:20,fontWeight:'900'},
  notice:{backgroundColor:'#FFF4D6',padding:14,borderRadius:10,marginTop:16},noticeTitle:{color:'#795500',fontWeight:'900'},noticeText:{color:'#765F2B',fontSize:12,lineHeight:18,marginTop:5},
  card:{backgroundColor:'#FFF',padding:17,borderRadius:12,marginTop:16},cardHeading:{fontSize:17,fontWeight:'900',color:'#222',marginBottom:8},
  label:{color:'#777',fontSize:12,fontWeight:'700',marginTop:12},field:{borderWidth:1,borderColor:'#E1E1E1',backgroundColor:'#FAFAFA',borderRadius:8,padding:13,marginTop:6},fieldText:{color:'#222',fontSize:15,fontWeight:'700',letterSpacing:0.5},
  inline:{flexDirection:'row',gap:12},half:{flex:1},payButton:{backgroundColor:'#791A27',padding:17,borderRadius:10,alignItems:'center',marginTop:20},payText:{color:'#FFF',fontWeight:'900',fontSize:16},disabled:{opacity:0.6},
  footer:{color:'#888',fontSize:11,textAlign:'center',marginTop:13,lineHeight:17},offlineNotice:{backgroundColor:'#FFF4D6',padding:12,borderRadius:9,marginTop:16},offlineText:{color:'#765F2B',fontSize:12,lineHeight:18},
});
