import { useCallback, useMemo, useState } from 'react';
import { useFocusEffect } from 'expo-router';
import {
  ActivityIndicator,
  FlatList,
  Linking,
  Modal,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { StudentHeader } from '@/components/student/student-header';
import { examUpdatesService } from '@/services/exam-updates.service';
import type { GovernmentExamUpdate } from '@/types/exam-update';

const burgundy = '#791A27';
const STATES = [
  'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
  'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka',
  'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram',
  'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu',
  'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
  'Andaman and Nicobar Islands', 'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu',
  'Delhi', 'Jammu and Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry',
];

function formatDate(value: string | null): string {
  if (!value) return 'Awaited';
  const parsed = new Date(`${value}T00:00:00`);
  return Number.isNaN(parsed.getTime())
    ? 'Awaited'
    : parsed.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}

function statusLabel(status: GovernmentExamUpdate['status']): string {
  switch (status) {
    case 'UPCOMING': return 'Upcoming';
    case 'APPLICATION_OPEN': return 'Applications Open';
    case 'APPLICATION_CLOSED': return 'Applications Closed';
    default: return 'Dates Awaited';
  }
}

export default function ExamUpdatesScreen() {
  const [state, setState] = useState('Rajasthan');
  const [statePickerOpen, setStatePickerOpen] = useState(false);
  const [updates, setUpdates] = useState<GovernmentExamUpdate[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (selectedState: string, refresh = false) => {
    try {
      if (refresh) setRefreshing(true);
      setError(null);
      const rows = await examUpdatesService.getUpdates(selectedState);
      setUpdates(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load exam updates.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // Tab screens can stay mounted while the student navigates elsewhere.
  // Reload the saved state and its notifications every time this tab receives focus.
  useFocusEffect(useCallback(() => {
    let active = true;
    void (async () => {
      const savedState = await examUpdatesService.getSelectedState();
      if (!active) return;
      setState(savedState);
      await load(savedState);
    })();
    return () => { active = false; };
  }, [load]));

  const centralUpdates = useMemo(
    () => updates.filter((item) => item.recruitment_level === 'CENTRAL'),
    [updates],
  );
  const stateUpdates = useMemo(
    () => updates.filter((item) => item.recruitment_level === 'STATE'),
    [updates],
  );

  const chooseState = async (nextState: string) => {
    setState(nextState);
    setStatePickerOpen(false);
    await examUpdatesService.setSelectedState(nextState);
    await load(nextState);
  };

  const renderUpdate = ({ item }: { item: GovernmentExamUpdate }) => (
    <View style={s.card}>
      <View style={s.cardTop}>
        <Text style={s.authority}>{item.authority}</Text>
        <Text style={[
          s.status,
          item.status === 'APPLICATION_OPEN' ? s.open : item.status === 'APPLICATION_CLOSED' ? s.closed : s.upcoming,
        ]}>{statusLabel(item.status)}</Text>
      </View>
      <Text style={s.examTitle}>{item.title}</Text>
      {!!item.qualification && <Text style={s.meta}>Qualification: {item.qualification}</Text>}
      <View style={s.dates}>
        <DateLine label="Notification" value={item.notification_date} />
        <DateLine label="Apply from" value={item.application_start_date} />
        <DateLine label="Last date" value={item.application_end_date} />
        <DateLine label="Fee deadline" value={item.fee_payment_last_date} />
        <DateLine label="Exam date" value={item.exam_date} />
      </View>
      <Text style={s.verified}>Official source {item.verified_at ? `· Verified ${formatDate(item.verified_at.slice(0, 10))}` : '· Verification pending'}</Text>
      <View style={s.actions}>
        {!!item.notification_url && <Text onPress={() => void Linking.openURL(item.notification_url!)} style={s.link}>Notification PDF ↗</Text>}
        {!!item.application_url && <Text onPress={() => void Linking.openURL(item.application_url!)} style={s.link}>Apply online ↗</Text>}
        <Text onPress={() => void Linking.openURL(item.source_url)} style={s.link}>Official source ↗</Text>
      </View>
    </View>
  );

  return (
    <View style={s.page}>
      <StudentHeader />
      <View style={s.heading}>
        <Text style={s.title}>Government Exam Updates</Text>
        <Text style={s.subtitle}>Recruitment notifications from official government sources.</Text>
      </View>
      <View style={s.filterRow}>
        <View style={{ flex: 1 }}>
          <Text style={s.filterLabel}>STATE GOVERNMENT UPDATES</Text>
          <Text style={s.stateName}>{state}</Text>
        </View>
        <TouchableOpacity style={s.changeButton} onPress={() => setStatePickerOpen(true)}>
          <Text style={s.changeText}>Change state⌄</Text>
        </TouchableOpacity>
      </View>
      {loading ? <ActivityIndicator color={burgundy} size="large" style={{ marginTop: 32 }} /> : (
        <FlatList
          data={stateUpdates}
          keyExtractor={(item) => item.id}
          contentContainerStyle={s.list}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void load(state, true)} />}
          ListHeaderComponent={<>
            <SectionTitle title="Central Government" count={centralUpdates.length} />
            {centralUpdates.length === 0 && <Text style={s.emptyInline}>No central notifications published yet.</Text>}
            {centralUpdates.map((item) => <View key={item.id}>{renderUpdate({ item })}</View>)}
            <SectionTitle title={`${state} Government`} count={stateUpdates.length} />
            {stateUpdates.length === 0 && <Text style={s.emptyInline}>No {state} notifications published yet.</Text>}
          </>}
          renderItem={renderUpdate}
          ListEmptyComponent={error ? <Text style={s.error}>{error}</Text> : null}
          ListFooterComponent={error && updates.length > 0 ? <Text style={s.error}>Showing saved updates. Latest refresh failed: {error}</Text> : null}
        />
      )}
      <Modal visible={statePickerOpen} transparent animationType="slide" onRequestClose={() => setStatePickerOpen(false)}>
        <View style={s.modalBackdrop}>
          <View style={s.modalSheet}>
            <View style={s.modalHeader}>
              <Text style={s.modalTitle}>Select your state</Text>
              <TouchableOpacity onPress={() => setStatePickerOpen(false)}><Text style={s.close}>Close</Text></TouchableOpacity>
            </View>
            <ScrollView>
              {STATES.map((name) => (
                <TouchableOpacity key={name} style={s.stateOption} onPress={() => void chooseState(name)}>
                  <Text style={[s.stateOptionText, name === state && s.selected]}>{name}</Text>
                  {name === state && <Text style={s.selected}>✓</Text>}
                </TouchableOpacity>
              ))}
            </ScrollView>
          </View>
        </View>
      </Modal>
    </View>
  );
}

function DateLine({ label, value }: { label: string; value: string | null }) {
  return <View style={s.dateLine}><Text style={s.dateLabel}>{label}</Text><Text style={s.dateValue}>{formatDate(value)}</Text></View>;
}

function SectionTitle({ title, count }: { title: string; count: number }) {
  return <View style={s.section}><Text style={s.sectionTitle}>{title}</Text><Text style={s.count}>{count}</Text></View>;
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#F3F3F3' },
  heading: { paddingHorizontal: 17, paddingTop: 17, paddingBottom: 12 },
  title: { fontSize: 23, fontWeight: '800', color: '#202020' },
  subtitle: { fontSize: 12, color: '#777', marginTop: 5 },
  filterRow: { marginHorizontal: 16, marginBottom: 8, padding: 13, backgroundColor: '#FFF', borderRadius: 10, flexDirection: 'row', alignItems: 'center', borderWidth: 1, borderColor: '#E9E1E2' },
  filterLabel: { fontSize: 9, fontWeight: '800', color: '#888', letterSpacing: 0.7 },
  stateName: { color: '#222', fontSize: 16, fontWeight: '800', marginTop: 3 },
  changeButton: { backgroundColor: '#F8EEF0', borderRadius: 7, paddingHorizontal: 11, paddingVertical: 9 },
  changeText: { color: burgundy, fontSize: 12, fontWeight: '800' },
  list: { paddingHorizontal: 16, paddingBottom: 25 },
  section: { flexDirection: 'row', alignItems: 'center', marginTop: 17, marginBottom: 10 },
  sectionTitle: { fontSize: 17, fontWeight: '800', color: '#222', flex: 1 },
  count: { backgroundColor: '#E9E9E9', color: '#555', fontSize: 11, fontWeight: '800', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 12, overflow: 'hidden' },
  card: { backgroundColor: '#FFF', borderRadius: 10, padding: 14, marginBottom: 11, borderWidth: 1, borderColor: '#E8E2E3' },
  cardTop: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8 },
  authority: { flex: 1, color: '#777', fontSize: 11, fontWeight: '700' },
  status: { fontSize: 10, fontWeight: '800', paddingHorizontal: 8, paddingVertical: 5, borderRadius: 12, overflow: 'hidden' },
  open: { color: '#176B3A', backgroundColor: '#E6F4EB' },
  closed: { color: '#8A2831', backgroundColor: '#F8E8EA' },
  upcoming: { color: '#805A13', backgroundColor: '#FFF3D6' },
  examTitle: { fontSize: 16, color: '#202020', fontWeight: '800', marginTop: 10 },
  meta: { color: '#666', fontSize: 12, marginTop: 6 },
  dates: { marginTop: 12, borderTopWidth: 1, borderTopColor: '#EEE', paddingTop: 8 },
  dateLine: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 4 },
  dateLabel: { fontSize: 11, color: '#777' },
  dateValue: { fontSize: 11, color: '#333', fontWeight: '700' },
  verified: { color: '#888', fontSize: 10, marginTop: 8 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: 14, marginTop: 12 },
  link: { color: burgundy, fontSize: 11, fontWeight: '800' },
  emptyInline: { color: '#888', fontSize: 12, marginBottom: 8 },
  error: { color: '#A51D32', padding: 12, textAlign: 'center' },
  modalBackdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: 'rgba(0,0,0,0.4)' },
  modalSheet: { maxHeight: '75%', backgroundColor: '#FFF', borderTopLeftRadius: 18, borderTopRightRadius: 18, paddingHorizontal: 18, paddingTop: 18, paddingBottom: 30 },
  modalHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingBottom: 12 },
  modalTitle: { fontSize: 18, fontWeight: '800', color: '#222' },
  close: { color: burgundy, fontWeight: '800' },
  stateOption: { minHeight: 45, borderTopWidth: 1, borderTopColor: '#F0F0F0', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  stateOptionText: { color: '#333', fontSize: 14 },
  selected: { color: burgundy, fontWeight: '800' },
});
