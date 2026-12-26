import { StyleSheet, Text, View } from 'react-native';
import { StudentHeader } from './student-header';
export function StudentComingSoon({title,icon,description}:{title:string;icon:string;description:string}) {
 return <View style={s.page}><StudentHeader/><View style={s.content}><View style={s.circle}><Text style={s.icon}>{icon}</Text></View><Text style={s.title}>{title}</Text><Text style={s.desc}>{description}</Text><View style={s.pill}><Text style={s.pillText}>COMING SOON</Text></View></View></View>;
}
const s=StyleSheet.create({page:{flex:1,backgroundColor:'#F2F2F2'},content:{flex:1,alignItems:'center',justifyContent:'center',padding:28},circle:{width:104,height:104,borderRadius:52,backgroundColor:'#F4E6E8',alignItems:'center',justifyContent:'center'},icon:{fontSize:46},title:{fontSize:25,fontWeight:'800',color:'#222',marginTop:24},desc:{fontSize:15,color:'#777',textAlign:'center',lineHeight:23,marginTop:10,maxWidth:290},pill:{marginTop:24,backgroundColor:'#791A27',paddingHorizontal:22,paddingVertical:10,borderRadius:22},pillText:{color:'#FFF',fontWeight:'800',letterSpacing:1,fontSize:12}});
