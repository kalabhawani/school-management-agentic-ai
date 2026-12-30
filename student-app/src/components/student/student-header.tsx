import { useState } from 'react';
import { Alert, Image, Modal, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { useAuth } from '@/contexts/auth-context';

export function StudentHeader() {
  const { student, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [search, setSearch] = useState('');
  return <>
    <View style={s.header}>
      <View style={s.leftGroup}>
        <TouchableOpacity style={s.iconButton} onPress={() => setMenuOpen(true)}><Text style={s.menu}>☰</Text></TouchableOpacity>
        <Image source={require('../../../assets/brand/logo.png')} resizeMode="contain" style={s.brandLogo} />
      </View>
      <View style={s.rightGroup}>
        <TouchableOpacity style={s.iconButton} onPress={() => setSearchOpen(v => !v)}><Text style={s.icon}>🔍</Text></TouchableOpacity>
        <TouchableOpacity style={s.iconButton} onPress={() => Alert.alert('Notifications', 'You are all caught up!')}><Text style={s.icon}>🔔</Text><View style={s.badge}><Text style={s.badgeText}>4</Text></View></TouchableOpacity>
      </View>
    </View>
    {searchOpen && <View style={s.search}><TextInput value={search} onChangeText={setSearch} placeholder="Search exams and courses" style={s.input}/></View>}
    <Modal visible={menuOpen} transparent animationType="fade" onRequestClose={() => setMenuOpen(false)}>
      <View style={s.modal}><TouchableOpacity style={s.scrim} onPress={() => setMenuOpen(false)}/><View style={s.drawer}>
        <Image source={require('../../../assets/brand/logo.png')} resizeMode="contain" style={s.drawerLogo} /><Text style={s.name}>{student?.full_name ?? 'Student'}</Text><Text style={s.email}>{student?.email ?? ''}</Text><View style={s.rule}/>
        <TouchableOpacity style={s.item} onPress={() => {setMenuOpen(false);Alert.alert('Profile','Student profile');}}><Text style={s.itemText}>👤  My Profile</Text></TouchableOpacity>
        <TouchableOpacity style={s.item} onPress={() => {setMenuOpen(false);void logout();}}><Text style={[s.itemText,{color:'#A51D32'}]}>↪  Logout</Text></TouchableOpacity>
      </View></View>
    </Modal>
  </>;
}
const s=StyleSheet.create({header:{height:64,backgroundColor:'#FFF',flexDirection:'row',alignItems:'center',justifyContent:'space-between',paddingHorizontal:10,borderBottomWidth:1,borderBottomColor:'#E8E8E8',elevation:2},leftGroup:{flexDirection:'row',alignItems:'center',justifyContent:'flex-start'},rightGroup:{flexDirection:'row',alignItems:'center',justifyContent:'flex-end'},iconButton:{width:42,height:48,alignItems:'center',justifyContent:'center',position:'relative'},menu:{fontSize:29,color:'#111'},icon:{fontSize:29,color:'#111827'},brandLogo:{width:145,height:46,marginLeft:2},badge:{position:'absolute',right:0,top:2,backgroundColor:'#D92D4B',borderRadius:12,minWidth:19,height:19,alignItems:'center',justifyContent:'center'},badgeText:{color:'#FFF',fontSize:11,fontWeight:'700'},search:{backgroundColor:'#FFF',paddingHorizontal:16,paddingBottom:10},input:{height:42,borderWidth:1,borderColor:'#DDD',borderRadius:10,paddingHorizontal:12},modal:{flex:1,flexDirection:'row',backgroundColor:'rgba(0,0,0,0.35)'},scrim:{flex:1},drawer:{width:290,backgroundColor:'#FFF',paddingTop:64,paddingHorizontal:22},drawerLogo:{width:160,height:72,marginBottom:10},name:{fontSize:17,fontWeight:'700',marginTop:28,color:'#222'},email:{fontSize:13,color:'#777',marginTop:5},rule:{height:1,backgroundColor:'#EEE',marginVertical:22},item:{paddingVertical:16},itemText:{fontSize:16,color:'#222',fontWeight:'600'}});
