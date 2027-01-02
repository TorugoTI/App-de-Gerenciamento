import React, { useState } from "react";
import { View, Text, TextInput, TouchableOpacity } from "react-native";
import {
  DashboardShell,
  ActionButton,
  COLORS,
  styles,
} from "../components/DashboardShell";

export function PetShopDashboard({
  items,
  onComplete,
  onTogglePayment,
  onDelete,
  onRefresh,
}: any) {
  const [tab, setTab] = useState("Início & Agenda");
  const [selectedId, setSelectedId] = useState<string | number | null>(items[0]?.id ?? null);

  return (
    <DashboardShell
      title="Pet Shop & Clínica"
      subtitle="Sincronizado com ações do .exe (Concluir, Pagamento e Exclusão)"
      tabs={["Início & Agenda", "Novo Cadastro", "Gerenciar Cadastros", "Estoque & Produtos", "Financeiro & Gastos"]}
      activeTab={tab}
      onTabChange={setTab}
      onRefresh={onRefresh}
      kpis={[
        { label: "Faturamento Previsto (Futuro)", value: "R$ 160,00", sub: "2 pendente(s)", accent: COLORS.greenBtn },
        { label: "Concluídos", value: "R$ 0,00", sub: "0 finalizado(s)", accent: COLORS.blueBtn },
        { label: "Total de registros", value: String(items.length), sub: "Tutores: Aloisio Silva • Pets: 1" },
      ]}
      leftContent={
        <>
          <Text style={styles.sectionTitle}>{tab} (toque para selecionar)</Text>
          {items.map((item: any) => (
            <TouchableOpacity
              key={item.id}
              onPress={() => setSelectedId(item.id)}
              style={[styles.rowItem, selectedId === item.id && styles.rowSelected]}
            >
              <View>
                <Text style={styles.rowTitle}>#{item.id} • {item.servico} — {item.pet}</Text>
                <Text style={styles.rowMeta}>
                  {item.cliente} • {item.data} {item.hora} • Pgto: {item.pgto || "Pendente"}
                </Text>
              </View>
              <View style={styles.rowRight}>
                <Text style={styles.rowPrice}>{item.valor}</Text>
                <Text style={styles.rowStatus}>{item.status || "Agendado"}</Text>
              </View>
            </TouchableOpacity>
          ))}
        </>
      }
      bottomActions={
        <>
          <ActionButton label="✓ Concluir Atendimento" color={COLORS.greenBtn} disabled={!selectedId} onPress={() => onComplete(selectedId)} />
          <ActionButton label="💳 Incluir/Alterar Pagamento" color={COLORS.oliveBtn} disabled={!selectedId} onPress={() => onTogglePayment(selectedId)} />
          <ActionButton label="🗑 Excluir Atendimento" color={COLORS.redBtn} disabled={!selectedId} onPress={() => onDelete(selectedId)} />
        </>
      }
    />
  );
}

export function PilatesDashboard({
  records,
  students,
  onRegisterAttendance,
  onScheduleMakeup,
  onDeleteRecord,
  onRefresh,
}: any) {
  const [tab, setTab] = useState("Presença & Reposição");
  const [selectedId, setSelectedId] = useState<string | number | null>(records[0]?.id ?? null);

  const [aluno, setAluno] = useState(students[0] ?? "Aloisio Carlos (Aparelho)");
  const [dataAula, setDataAula] = useState("22/12/2026");
  const [horario, setHorario] = useState("08:00");
  const [tipoAula, setTipoAula] = useState("Aparelho");
  const [frequencia, setFrequencia] = useState("Presente");
  const [isReposicao, setIsReposicao] = useState(false);
  const [observacao, setObservacao] = useState("");

  return (
    <DashboardShell
      title="Estúdio de Pilates"
      subtitle="Matrículas, Mensalidades, Presença & Reposições"
      tabs={["Presença & Reposição", "Pagamento Mensal", "Matrículas & Modalidades"]}
      activeTab={tab}
      onTabChange={setTab}
      onRefresh={onRefresh}
      kpis={[
        { label: "Alunos Ativos", value: "1", sub: "Alunos: Aloisio Carlos", accent: COLORS.greenBtn },
        { label: "Mensalidades Pagas (Mês)", value: "R$ 0,00", sub: "0 pagas", accent: COLORS.blueBtn },
        { label: "Mensalidades em Aberto", value: "R$ 300,00", sub: "1 pendentes", accent: "#c99212" },
        { label: "Reposições Pendentes", value: "0 aula(s)", sub: "Sync ativo" },
      ]}
      leftContent={
        <>
          <Text style={styles.sectionTitle}>Chamadas e Reposições</Text>
          {records.map((r: any) => (
            <TouchableOpacity
              key={r.id}
              onPress={() => setSelectedId(r.id)}
              style={[styles.rowItem, selectedId === r.id && styles.rowSelected]}
            >
              <View>
                <Text style={styles.rowTitle}>#{r.id} • {r.aluno} — {r.tipoAula}</Text>
                <Text style={styles.rowMeta}>
                  {r.data} {r.horario} • Reposição: {r.reposicao ? "Sim" : "Não"} {r.obs ? `• ${r.obs}` : ""}
                </Text>
              </View>
              <Text style={styles.rowStatus}>{r.status}</Text>
            </TouchableOpacity>
          ))}
        </>
      }
      rightForm={
        <>
          <Text style={styles.sectionTitle}>📋 Registrar Chamada / Reposição</Text>
          <Field label="Aluno" value={aluno} onChangeText={setAluno} />
          <Field label="Data da Aula" value={dataAula} onChangeText={setDataAula} />
          <Field label="Horário" value={horario} onChangeText={setHorario} />
          <Field label="Tipo de Aula" value={tipoAula} onChangeText={setTipoAula} />
          <Field label="Frequência" value={frequencia} onChangeText={setFrequencia} />
          <TouchableOpacity style={styles.checkboxRow} onPress={() => setIsReposicao((v) => !v)}>
            <View style={[styles.checkboxBox, isReposicao && styles.checkboxChecked]}>
              {isReposicao ? <Text style={{ color: "#fff", fontSize: 12 }}>✓</Text> : null}
            </View>
            <Text style={styles.fieldLabel}>Esta aula é uma reposição</Text>
          </TouchableOpacity>
          <Field label="Observação" value={observacao} onChangeText={setObservacao} placeholder="Ex: Reformer / Reposição..." />
          <ActionButton
            label="Registrar Presença"
            color="#8a8275"
            onPress={() =>
              onRegisterAttendance({ aluno, dataAula, horario, tipoAula, frequencia, isReposicao, observacao })
            }
          />
        </>
      }
      bottomActions={
        <>
          <ActionButton label="↻ Agendar Reposição para Falta Selecionada" color={COLORS.blueBtn} disabled={!selectedId} onPress={() => onScheduleMakeup(selectedId)} />
          <ActionButton label="🗑 Excluir Registro" color={COLORS.redBtn} disabled={!selectedId} onPress={() => onDeleteRecord(selectedId)} />
        </>
      }
    />
  );
}

export function PsicanaliseDashboard({
  sessions,
  onSaveSession,
  onAttachReceipt,
  onOpenReceipt,
  onMarkDone,
  onDeleteSession,
  onRefresh,
}: any) {
  const [tab, setTab] = useState("Agenda & Comprovantes");
  const [selectedId, setSelectedId] = useState<string | number | null>(sessions[0]?.id ?? null);

  const [analisando, setAnalisando] = useState("Aloisio Carlos");
  const [data, setData] = useState("22/12/2026");
  const [horario, setHorario] = useState("14:00");
  const [modalidade, setModalidade] = useState("Presencial");
  const [valor, setValor] = useState("R$ 150,00");
  const [formaPgto, setFormaPgto] = useState("Pix");
  const [statusPgto, setStatusPgto] = useState("Pendente");
  const [arquivo, setArquivo] = useState("Nenhum arquivo anexado");

  return (
    <DashboardShell
      title="Clínica de Psicanálise"
      subtitle="Agenda, Pacientes & Financeiro"
      tabs={["Agenda & Comprovantes", "Analisandos / Pacientes", "Financeiro & Gastos"]}
      activeTab={tab}
      onTabChange={setTab}
      onRefresh={onRefresh}
      kpis={[
        { label: "Ganhos Verificados", value: "R$ 150,00", sub: "Analisandos: Aloisio Carlos", accent: COLORS.greenBtn },
        { label: "Aguardando Comprovante", value: "R$ 0,00", sub: "0 pendentes", accent: "#c99212" },
        { label: "Gastos da Clínica", value: "R$ 0,00", sub: "0 lançamentos" },
        { label: "Saldo Líquido", value: "R$ 150,00", accent: COLORS.blueBtn },
      ]}
      leftContent={
        <>
          <Text style={styles.sectionTitle}>Sessões Agendadas</Text>
          {sessions.map((s: any) => (
            <TouchableOpacity
              key={s.id}
              onPress={() => setSelectedId(s.id)}
              style={[styles.rowItem, selectedId === s.id && styles.rowSelected]}
            >
              <View>
                <Text style={styles.rowTitle}>#{s.id} • {s.analisando} — {s.modalidade}</Text>
                <Text style={styles.rowMeta}>
                  {s.data} {s.horario} • {s.formaPgto} • Pgto: {s.statusPgto}
                </Text>
              </View>
              <View style={styles.rowRight}>
                <Text style={styles.rowPrice}>{s.valor}</Text>
                <Text style={styles.rowStatus}>{s.sessaoStatus || "Agendada"}</Text>
              </View>
            </TouchableOpacity>
          ))}
        </>
      }
      rightForm={
        <>
          <Text style={styles.sectionTitle}>📅 Agendar Nova Sessão</Text>
          <Field label="Analisando" value={analisando} onChangeText={setAnalisando} />
          <Field label="Data" value={data} onChangeText={setData} />
          <Field label="Horário" value={horario} onChangeText={setHorario} />
          <Field label="Modalidade" value={modalidade} onChangeText={setModalidade} />
          <Field label="Valor" value={valor} onChangeText={setValor} />
          <Field label="Forma Pgto" value={formaPgto} onChangeText={setFormaPgto} />
          <Field label="Status Pgto" value={statusPgto} onChangeText={setStatusPgto} />
          <Field label="Comprovante" value={arquivo} onChangeText={setArquivo} />
          <ActionButton
            label="Salvar Sessão"
            color="#8a8275"
            onPress={() =>
              onSaveSession({ analisando, data, horario, modalidade, valor, formaPgto, statusPgto, arquivo })
            }
          />
        </>
      }
      bottomActions={
        <>
          <ActionButton label="📎 Anexar / Verificar Comprovante" color={COLORS.greenBtn} disabled={!selectedId} onPress={() => onAttachReceipt(selectedId)} />
          <ActionButton label="🔍 Abrir Comprovante" color={COLORS.blueBtn} disabled={!selectedId} onPress={() => onOpenReceipt(selectedId)} />
          <ActionButton label="✓ Marcar Sessão Realizada" color={COLORS.oliveBtn} disabled={!selectedId} onPress={() => onMarkDone(selectedId)} />
          <ActionButton label="🗑 Excluir" color={COLORS.redBtn} disabled={!selectedId} onPress={() => onDeleteSession(selectedId)} />
        </>
      }
    />
  );
}

export function ContadorPessoalDashboard({
  entries,
  onCreateEntry,
  onDeleteEntry,
  onImportCsv,
  onRefresh,
}: any) {
  const [tab, setTab] = useState("Movimentações");
  const [selectedId, setSelectedId] = useState<string | number | null>(entries[0]?.id ?? null);

  const [banco, setBanco] = useState("Inter (2996)");
  const [tipo, setTipo] = useState("Saída");
  const [meio, setMeio] = useState("Cartão de Crédito");
  const [categoria, setCategoria] = useState("Alimentação");
  const [descricao, setDescricao] = useState("");
  const [valor, setValor] = useState("R$ 0,00");
  const [data, setData] = useState("22/12/2026");
  const [parcelas, setParcelas] = useState("1");

  return (
    <DashboardShell
      title="Contador Pessoal"
      subtitle="Fluxo Bancário, Cartão & Organização Financeira"
      tabs={["Movimentações", "Conexões Bancárias & Cartões"]}
      activeTab={tab}
      onTabChange={setTab}
      onRefresh={onRefresh}
      headerExtra={
        <ActionButton label="📄 Importar Extrato Bancário (CSV)" color={COLORS.blueBtn} onPress={onImportCsv} />
      }
      kpis={[
        { label: "Entradas (Banco / Pix)", value: "R$ 0,00", sub: "0 entradas", accent: COLORS.greenBtn },
        { label: "Saídas (Conta / Débito)", value: "R$ 2.000,00", sub: "1 saídas", accent: COLORS.redBtn },
        { label: "Fatura Cartão Crédito", value: "R$ 2.000,00", accent: "#c99212" },
        { label: "Saldo Consolidado", value: "R$ 650,00", sub: "Bancos: Inter", accent: COLORS.blueBtn },
      ]}
      leftContent={
        <>
          <Text style={styles.sectionTitle}>Movimentações (Banco / Cartão)</Text>
          {entries.map((e: any) => (
            <TouchableOpacity
              key={e.id}
              onPress={() => setSelectedId(e.id)}
              style={[styles.rowItem, selectedId === e.id && styles.rowSelected]}
            >
              <View>
                <Text style={styles.rowTitle}>#{e.id} • {e.descricao} ({e.parcelas})</Text>
                <Text style={styles.rowMeta}>
                  {e.data} • {e.banco} • {e.meio} • {e.categoria}
                </Text>
              </View>
              <View style={styles.rowRight}>
                <Text style={[styles.rowPrice, e.tipo === "Saída" && { color: COLORS.redBtn }]}>
                  {e.valor}
                </Text>
                <Text style={styles.rowStatus}>{e.tipo}</Text>
              </View>
            </TouchableOpacity>
          ))}
        </>
      }
      rightForm={
        <>
          <Text style={styles.sectionTitle}>+ Novo Lançamento Pessoal</Text>
          <Field label="Banco / Conta" value={banco} onChangeText={setBanco} />
          <Field label="Tipo" value={tipo} onChangeText={setTipo} />
          <Field label="Meio" value={meio} onChangeText={setMeio} />
          <Field label="Categoria" value={categoria} onChangeText={setCategoria} />
          <Field label="Descrição" value={descricao} onChangeText={setDescricao} placeholder="Ex: Mercado, Fatura..." />
          <Field label="Valor" value={valor} onChangeText={setValor} />
          <Field label="Data" value={data} onChangeText={setData} />
          <Field label="Parcelas" value={parcelas} onChangeText={setParcelas} />
          <ActionButton
            label="Lançar Movimentação"
            color="#8a8275"
            onPress={() =>
              onCreateEntry({ banco, tipo, meio, categoria, descricao, valor, data, parcelas })
            }
          />
        </>
      }
      bottomActions={
        <ActionButton label="🗑 Excluir Lançamento" color={COLORS.redBtn} disabled={!selectedId} onPress={() => onDeleteEntry(selectedId)} />
      }
    />
  );
}

function Field({
  label,
  value,
  onChangeText,
  placeholder,
}: {
  label: string;
  value: string;
  onChangeText: (t: string) => void;
  placeholder?: string;
}) {
  return (
    <View style={styles.fieldGroup}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <TextInput
        value={value}
        onChangeText={onChangeText}
        placeholder={placeholder}
        placeholderTextColor="#9a958b"
        style={styles.input}
      />
    </View>
  );
}