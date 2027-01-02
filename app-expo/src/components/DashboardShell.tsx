import React from "react";
import {
  View,
  Text,
  TouchableOpacity,
  ScrollView,
  StyleSheet,
  useWindowDimensions,
} from "react-native";

export const COLORS = {
  bg: "#f4f1ea",
  surface: "#ffffff",
  sage: "#7d9979",
  sageSoft: "#d7e2d3",
  gold: "#e0be52",
  border: "#ded8cc",
  text: "#222522",
  muted: "#656b63",
  greenBtn: "#2f6f3e",
  oliveBtn: "#7d9179",
  blueBtn: "#2563eb",
  redBtn: "#b93829",
};

interface KpiItem {
  label: string;
  value: string;
  sub?: string;
  accent?: string;
}

interface ShellProps {
  title: string;
  subtitle: string;
  tabs: string[];
  activeTab: string;
  onTabChange: (tab: string) => void;
  onRefresh: () => void;
  headerExtra?: React.ReactNode;
  kpis: KpiItem[];
  leftContent: React.ReactNode;
  rightForm?: React.ReactNode;
  bottomActions?: React.ReactNode;
}

export function DashboardShell({
  title,
  subtitle,
  tabs,
  activeTab,
  onTabChange,
  onRefresh,
  headerExtra,
  kpis,
  leftContent,
  rightForm,
  bottomActions,
}: ShellProps) {
  const { width } = useWindowDimensions();
  const isWide = width >= 960;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.topRow}>
        <View style={[styles.banner, { flex: 1 }]}>
          <Text style={styles.bannerTitle}>● {title}</Text>
          <Text style={styles.bannerSub}>{subtitle}</Text>
        </View>
        {headerExtra}
        <TouchableOpacity style={styles.refreshBtn} onPress={onRefresh}>
          <Text style={styles.refreshText}>↻ Atualizar Dados</Text>
        </TouchableOpacity>
      </View>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.tabsRow}>
        {tabs.map((tab) => {
          const active = tab === activeTab;
          return (
            <TouchableOpacity
              key={tab}
              onPress={() => onTabChange(tab)}
              style={[styles.tab, active && styles.tabActive]}
            >
              <Text style={[styles.tabText, active && styles.tabTextActive]}>{tab}</Text>
            </TouchableOpacity>
          );
        })}
      </ScrollView>

      <View style={styles.kpiGrid}>
        {kpis.map((k) => (
          <View key={k.label} style={styles.kpiCard}>
            <Text style={styles.kpiLabel}>{k.label}</Text>
            <Text style={[styles.kpiValue, k.accent ? { color: k.accent } : null]}>
              {k.value}
            </Text>
            {k.sub ? <Text style={styles.kpiSub}>{k.sub}</Text> : null}
          </View>
        ))}
      </View>

      <View style={[styles.mainSplit, isWide ? styles.mainWide : styles.mainStack]}>
        <View style={[styles.card, isWide && { flex: 1.65 }]}>
          {leftContent}
          {bottomActions ? <View style={styles.bottomBar}>{bottomActions}</View> : null}
        </View>

        {rightForm ? (
          <View style={[styles.card, isWide && { flex: 1, maxWidth: 420 }]}>
            {rightForm}
          </View>
        ) : null}
      </View>
    </ScrollView>
  );
}

export function ActionButton({
  label,
  color,
  onPress,
  disabled,
}: {
  label: string;
  color: string;
  onPress: () => void;
  disabled?: boolean;
}) {
  return (
    <TouchableOpacity
      onPress={onPress}
      disabled={disabled}
      style={[
        styles.actionBtn,
        { backgroundColor: color },
        disabled && { opacity: 0.45 },
      ]}
    >
      <Text style={styles.actionBtnText}>{label}</Text>
    </TouchableOpacity>
  );
}

export const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.bg },
  content: { padding: 16, gap: 14 },
  topRow: { flexDirection: "row", flexWrap: "wrap", gap: 12, alignItems: "stretch" },
  banner: {
    backgroundColor: COLORS.sage,
    borderRadius: 12,
    padding: 16,
    justifyContent: "center",
    minWidth: 260,
  },
  bannerTitle: { color: "#fff", fontSize: 18, fontWeight: "700" },
  bannerSub: { color: "#eef4ed", fontSize: 12, marginTop: 4 },
  refreshBtn: {
    backgroundColor: "#cfc7ba",
    borderRadius: 12,
    paddingHorizontal: 18,
    justifyContent: "center",
    minHeight: 64,
  },
  refreshText: { fontWeight: "700", color: COLORS.text },
  tabsRow: { flexDirection: "row" },
  tab: {
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: 8,
    paddingHorizontal: 14,
    paddingVertical: 9,
    marginRight: 8,
  },
  tabActive: { backgroundColor: "#2b2e2b", borderColor: "#2b2e2b" },
  tabText: { color: COLORS.text, fontWeight: "600", fontSize: 13 },
  tabTextActive: { color: "#fff" },
  kpiGrid: { flexDirection: "row", flexWrap: "wrap", gap: 12 },
  kpiCard: {
    flex: 1,
    minWidth: 190,
    backgroundColor: COLORS.surface,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: COLORS.border,
    padding: 14,
  },
  kpiLabel: { fontSize: 12, color: COLORS.muted, fontWeight: "600" },
  kpiValue: { fontSize: 24, fontWeight: "800", marginTop: 6, color: COLORS.text },
  kpiSub: { fontSize: 12, color: COLORS.muted, marginTop: 4 },
  mainSplit: { gap: 14 },
  mainWide: { flexDirection: "row", alignItems: "flex-start" },
  mainStack: { flexDirection: "column" },
  card: {
    backgroundColor: COLORS.surface,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: COLORS.border,
    padding: 14,
    gap: 10,
  },
  sectionTitle: { fontSize: 16, fontWeight: "700", color: COLORS.text, marginBottom: 4 },
  rowItem: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: 10,
    padding: 12,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 10,
  },
  rowSelected: { borderColor: COLORS.sage, backgroundColor: "#eef5ec" },
  rowTitle: { fontWeight: "700", color: COLORS.text, fontSize: 14 },
  rowMeta: { color: COLORS.muted, fontSize: 12, marginTop: 2 },
  rowRight: { alignItems: "flex-end" },
  rowPrice: { fontWeight: "800", color: COLORS.greenBtn },
  rowStatus: { fontSize: 12, color: COLORS.muted },
  bottomBar: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 8 },
  actionBtn: {
    flex: 1,
    minWidth: 160,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  actionBtnText: { color: "#fff", fontWeight: "700", fontSize: 13 },
  fieldGroup: { gap: 4 },
  fieldLabel: { fontSize: 12, fontWeight: "700", color: COLORS.text },
  input: {
    borderWidth: 1,
    borderColor: "#cfc9bd",
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 9,
    backgroundColor: "#faf9f6",
    color: COLORS.text,
  },
  checkboxRow: { flexDirection: "row", alignItems: "center", gap: 8, paddingVertical: 4 },
  checkboxBox: {
    width: 20,
    height: 20,
    borderRadius: 4,
    borderWidth: 1.5,
    borderColor: COLORS.sage,
    alignItems: "center",
    justifyContent: "center",
  },
  checkboxChecked: { backgroundColor: COLORS.sage },
});