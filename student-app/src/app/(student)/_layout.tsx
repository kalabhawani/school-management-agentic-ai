import { Redirect, Tabs, type Href } from 'expo-router';
import { Text } from 'react-native';
import { useAuth } from '@/contexts/auth-context';
const icons:Record<string,string>={index:'⌂','my-courses':'▤',live:'▣',downloads:'⇩',chat:'▱'};
export default function StudentLayout(){
 const {isAuthenticated,isLoading}=useAuth();
 if(isLoading)return null;
 if(!isAuthenticated){const loginRoute:Href='/login';return <Redirect href={loginRoute}/>;}
 return <Tabs screenOptions={({route})=>({headerShown:false,tabBarActiveTintColor:'#791A27',tabBarInactiveTintColor:'#777',tabBarStyle:{height:66,paddingTop:6,paddingBottom:7,backgroundColor:'#FFF',borderTopColor:'#E6E6E6'},tabBarLabelStyle:{fontSize:11,fontWeight:'600'},tabBarIcon:({color})=><Text style={{color,fontSize:25,lineHeight:28}}>{icons[route.name]??'•'}</Text>})}>
 <Tabs.Screen name="index" options={{title:'Home'}}/><Tabs.Screen name="my-courses" options={{title:'My Courses'}}/><Tabs.Screen name="live" options={{title:'Live'}}/><Tabs.Screen name="downloads" options={{title:'Downloads'}}/><Tabs.Screen name="chat" options={{title:'Chat'}}/><Tabs.Screen name="courses" options={{href:null}}/><Tabs.Screen name="my-learning" options={{href:null}}/>
 </Tabs>;
}