import React, { useEffect, useMemo, useState } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { excluirSyncItem, salvarSyncItem } from '../services/syncItemsService';
import { SubmenuModulo, SyncItem } from '../types/modulos';
import {
  formatCPF,
  formatDataBR,
  formatHora,
  formatInteiro,
  formatMoedaBRL,
  formatTelefone,
  isEmailValido,
  parseMoeda,
  sanitizeEmail,
} from '../utils/masks';

interface TutorItem {
  id: string;
  itemIdOriginal: string;
  nome: string;
  cpf: string;
  telefone: string;
  email: string;
}

interface PetItem {
  id: string;
  itemIdOriginal: string;
  tutorId: string;
  tutorNome: string;
  nome: string;
  especie: string;
  raca: string;
}

interface ServicoFixo {
  id: string;
  itemIdOriginal: string;
  nome: string;
  preco: number;
}

interface EstoqueItem {
  id: string;
  itemIdOriginal: string;
  nome: string;
  qtd: number;
  custo: number;
  venda: number;
  status: string;
}

interface LancamentoFinanceiro {
  id: string;
  itemIdOriginal: string;
  tipoItem: string;
  tipo: 'entrada' | 'saida';
  clientePet: string;
  descricao: string;
  data: string;
  valor: number;
}

interface PetShopModulosViewProps {
  submenu: Extract<
    SubmenuModulo,
    'novo_cadastro' | 'cadastros' | 'estoque' | 'financeiro'
  >;
  uid: string;
  idToken?: string;
  itens: SyncItem[];
  isDemo?: boolean;
  onDadosAlterados: () => void | Promise<void>;
}

type AbaCadastro = 'tutor' | 'pet' | 'agendar' | 'despesa';
type SubAbaGerenciar = 'servicos' | 'tutores' | 'pets';
type SubAbaFinanceiro = 'entradas' | 'saidas';

function formatBRL(valor: number): string {
  return `R$ ${valor.toFixed(2).replace('.', ',')}`;
}

function hojeBR(): string {
  const d = new Date();
  return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`;
}

function dataBRparaISO(dataTexto: string): string {
  const iso = dataTexto.match(/\d{4}-\d{2}-\d{2}/);
  if (iso) return iso[0];
  const br = dataTexto.match(/(\d{2})\/(\d{2})\/(\d{4})/);
  if (br) return `${br[3]}-${br[2]}-${br[1]}`;
  return new Date().toISOString().slice(0, 10);
}

export function PetShopModulosView({
  submenu,
  uid,
  idToken,
  itens,
  isDemo = false,
  onDadosAlterados,
}: PetShopModulosViewProps) {
  const [feedback, setFeedback] = useState<string>('');
  const [salvando, setSalvando] = useState<boolean>(false);

  const tutores = useMemo<TutorItem[]>(() => {
    return itens
      .filter((i) => !i.excluido && i.tipo === 'tutor')
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          nome: String(i.cliente || extra.nome || 'Tutor'),
          cpf: String(extra.cpf || ''),
          telefone: String(extra.telefone || ''),
          email: String(extra.email || ''),
        };
      });
  }, [itens]);

  const pets = useMemo<PetItem[]>(() => {
    const mapaTutores = new Map(tutores.map((t) => [t.itemIdOriginal, t.nome]));
    return itens
      .filter((i) => !i.excluido && i.tipo === 'pet')
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        const tutorId = String(extra.tutor_id || '');
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          tutorId,
          tutorNome: String(
            i.cliente || extra.tutor_nome || mapaTutores.get(tutorId) || 'Sem tutor'
          ),
          nome: String(i.pet || extra.nome || 'Pet'),
          especie: String(extra.especie || 'Cão'),
          raca: String(extra.raca || 'SRD'),
        };
      });
  }, [itens, tutores]);

  const servicos = useMemo<ServicoFixo[]>(() => {
    return itens
      .filter((i) => !i.excluido && i.tipo === 'servico')
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          nome: String(i.servico || extra.nome || 'Serviço'),
          preco: Number(extra.preco ?? i.valor ?? 0),
        };
      });
  }, [itens]);

  const estoque = useMemo<EstoqueItem[]>(() => {
    return itens
      .filter((i) => !i.excluido && (i.tipo === 'estoque' || i.tipo === 'produto'))
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        const qtd = Number(extra.quantidade ?? extra.qtd ?? 1);
        const custo = Number(extra.preco_custo ?? extra.custo ?? 0);
        const venda = Number(extra.preco_venda ?? extra.venda ?? i.valor ?? 0);
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          nome: String(extra.nome || i.servico || i.cliente || 'Produto'),
          qtd,
          custo,
          venda,
          status: qtd <= 3 ? 'Estoque Crítico' : 'OK',
        };
      });
  }, [itens]);

  const lancamentos = useMemo<LancamentoFinanceiro[]>(() => {
    const entradas: LancamentoFinanceiro[] = itens
      .filter((i) => {
        if (i.excluido || i.tipo !== 'atendimento') return false;
        const st = String(i.status || '').trim().toLowerCase();
        return st === 'concluído' || st === 'concluido';
      })
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          tipoItem: 'atendimento',
          tipo: 'entrada',
          clientePet: [i.cliente, i.pet].filter(Boolean).join(' • ') || 'Atendimento',
          descricao: `${i.servico || 'Serviço'}${i.pagamento ? ` • ${i.pagamento}` : ''}`,
          data: i.data || '',
          valor: Math.abs(Number(i.valor || 0)),
        };
      });

    const saidas: LancamentoFinanceiro[] = itens
      .filter((i) => !i.excluido && (i.tipo === 'gasto' || i.tipo === 'financeiro'))
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          tipoItem: i.tipo,
          tipo: 'saida',
          clientePet: String(extra.categoria || 'Despesa'),
          descricao: String(extra.descricao || i.servico || i.cliente || 'Gasto'),
          data: i.data || String(extra.data_gasto || ''),
          valor: Math.abs(Number(i.valor || 0)),
        };
      });

    return [...entradas, ...saidas];
  }, [itens]);

  const [estoqueSelecionadoId, setEstoqueSelecionadoId] = useState<string | null>(null);
  const [lancamentoSelecionadoId, setLancamentoSelecionadoId] = useState<string | null>(null);
  const [servicoSelecionadoId, setServicoSelecionadoId] = useState<string | null>(null);
  const [tutorSelecionadoId, setTutorSelecionadoId] = useState<string | null>(null);
  const [petSelecionadoId, setPetSelecionadoId] = useState<string | null>(null);

  const [abaCadastro, setAbaCadastro] = useState<AbaCadastro>('tutor');
  const [subAbaGerenciar, setSubAbaGerenciar] = useState<SubAbaGerenciar>('servicos');
  const [subAbaFinanceiro, setSubAbaFinanceiro] = useState<SubAbaFinanceiro>('entradas');

  const [tutorNome, setTutorNome] = useState('');
  const [tutorCpf, setTutorCpf] = useState('');
  const [tutorTelefone, setTutorTelefone] = useState('');
  const [tutorEmail, setTutorEmail] = useState('');

  const [petNome, setPetNome] = useState('');
  const [petEspecie, setPetEspecie] = useState('');
  const [petRaca, setPetRaca] = useState('');
  const [petTutorId, setPetTutorId] = useState('');

  const [agendaPetId, setAgendaPetId] = useState('');
  const [agendaServico, setAgendaServico] = useState('Banho Simples');
  const [agendaData, setAgendaData] = useState(hojeBR());
  const [agendaHora, setAgendaHora] = useState('14:00');
  const [agendaPreco, setAgendaPreco] = useState('R$ 50,00');

  const [despesaDesc, setDespesaDesc] = useState('');
  const [despesaValor, setDespesaValor] = useState('R$ 0,00');
  const [despesaData, setDespesaData] = useState(hojeBR());

  const [novoServicoNome, setNovoServicoNome] = useState('');
  const [novoServicoPreco, setNovoServicoPreco] = useState('R$ 60,00');

  const [estNome, setEstNome] = useState('');
  const [estQtd, setEstQtd] = useState('1');
  const [estCusto, setEstCusto] = useState('R$ 0,00');
  const [estVenda, setEstVenda] = useState('R$ 0,00');

  useEffect(() => {
    if (!petTutorId && tutores.length > 0) setPetTutorId(tutores[0].id);
  }, [tutores, petTutorId]);

  useEffect(() => {
    if (!agendaPetId && pets.length > 0) setAgendaPetId(pets[0].id);
  }, [pets, agendaPetId]);

  const totaisFinanceiros = useMemo(() => {
    const bruto = lancamentos
      .filter((l) => l.tipo === 'entrada')
      .reduce((acc, l) => acc + l.valor, 0);
    const despesas = lancamentos
      .filter((l) => l.tipo === 'saida')
      .reduce((acc, l) => acc + l.valor, 0);
    return { bruto, despesas, liquido: bruto - despesas };
  }, [lancamentos]);

  const salvarTutor = async () => {
    if (!tutorNome.trim()) {
      setFeedback('Informe o nome do tutor.');
      return;
    }
    if (tutorEmail.trim() && !isEmailValido(tutorEmail.trim())) {
      setFeedback('Informe um e-mail válido.');
      return;
    }
    setSalvando(true);
    try {
      const id = `tutor_${Date.now()}`;
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id,
          tipo: 'tutor',
          aba: 'cadastros',
          cliente: tutorNome.trim(),
          valor: 0,
          status: 'Ativo',
          extra: {
            nome: tutorNome.trim(),
            cpf: tutorCpf.trim(),
            telefone: tutorTelefone.trim(),
            email: tutorEmail.trim(),
          },
        },
        idToken
      );
      setPetTutorId(id);
      setTutorNome('');
      setTutorCpf('');
      setTutorTelefone('');
      setTutorEmail('');
      setFeedback(`Tutor "${tutorNome.trim()}" salvo e sincronizado.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const salvarPet = async () => {
    if (!petNome.trim()) {
      setFeedback('Informe o nome do paciente/pet.');
      return;
    }
    const tutor = tutores.find((t) => t.id === petTutorId) ?? tutores[0];
    setSalvando(true);
    try {
      const id = `pet_${Date.now()}`;
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id,
          tipo: 'pet',
          aba: 'cadastros',
          cliente: tutor?.nome ?? '',
          pet: petNome.trim(),
          valor: 0,
          status: 'Ativo',
          extra: {
            tutor_id: tutor?.itemIdOriginal,
            tutor_nome: tutor?.nome ?? '',
            nome: petNome.trim(),
            especie: petEspecie.trim() || 'Cão',
            raca: petRaca.trim() || 'SRD',
          },
        },
        idToken
      );
      setAgendaPetId(id);
      setPetNome('');
      setPetEspecie('');
      setPetRaca('');
      setFeedback(`Pet "${petNome.trim()}" salvo e sincronizado.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const confirmarAgendamento = async () => {
    const pet = pets.find((p) => p.id === agendaPetId) ?? pets[0];
    const valorNum = parseMoeda(agendaPreco);
    const dataISO = dataBRparaISO(agendaData);
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id: `atendimento_${Date.now()}`,
          tipo: 'atendimento',
          aba: 'agenda',
          cliente: pet?.tutorNome ?? 'Cliente',
          pet: pet?.nome ?? 'Pet',
          servico: agendaServico.trim() || 'Serviço',
          data: dataISO,
          hora: agendaHora.trim() || '14:00',
          valor: valorNum,
          pagamento: '',
          status: 'Agendado',
          extra: {
            pet_id: pet?.itemIdOriginal,
            pet_nome: pet?.nome ?? '',
            tutor_nome: pet?.tutorNome ?? '',
          },
        },
        idToken
      );
      setFeedback(`Agendamento confirmado para ${pet?.nome ?? 'Pet'} e sincronizado.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const registrarDespesa = async () => {
    if (!despesaDesc.trim()) {
      setFeedback('Informe a descrição do gasto ou equipamento.');
      return;
    }
    const valorNum = parseMoeda(despesaValor);
    const dataISO = dataBRparaISO(despesaData);
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id: `gasto_${Date.now()}`,
          tipo: 'gasto',
          aba: 'financeiro',
          servico: despesaDesc.trim(),
          data: dataISO,
          valor: valorNum,
          status: 'Saída',
          extra: {
            descricao: despesaDesc.trim(),
            categoria: 'Operacional',
            data_gasto: dataISO,
          },
        },
        idToken
      );
      setDespesaDesc('');
      setDespesaValor(formatMoedaBRL('0'));
      setFeedback('Despesa registrada e sincronizada.');
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const adicionarServico = async () => {
    if (!novoServicoNome.trim()) {
      setFeedback('Informe o nome do serviço.');
      return;
    }
    const preco = parseMoeda(novoServicoPreco);
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id: `servico_${Date.now()}`,
          tipo: 'servico',
          aba: 'cadastros',
          servico: novoServicoNome.trim(),
          valor: preco,
          status: 'Ativo',
          extra: { nome: novoServicoNome.trim(), preco },
        },
        idToken
      );
      setNovoServicoNome('');
      setNovoServicoPreco(formatMoedaBRL('6000'));
      setFeedback('Serviço adicionado e sincronizado.');
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const registrarEstoque = async () => {
    if (!estNome.trim()) {
      setFeedback('Informe o nome do produto.');
      return;
    }
    const qtd = Math.max(1, parseInt(estQtd, 10) || 1);
    const custo = parseMoeda(estCusto);
    const venda = parseMoeda(estVenda);
    setSalvando(true);
    try {
      const id = `estoque_${Date.now()}`;
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id,
          tipo: 'estoque',
          aba: 'estoque',
          servico: estNome.trim(),
          valor: venda,
          status: qtd <= 3 ? 'Estoque Crítico' : 'OK',
          extra: {
            nome: estNome.trim(),
            quantidade: qtd,
            preco_custo: custo,
            preco_venda: venda,
          },
        },
        idToken
      );
      setEstoqueSelecionadoId(id);
      setEstNome('');
      setEstQtd('1');
      setEstCusto(formatMoedaBRL('0'));
      setEstVenda(formatMoedaBRL('0'));
      setFeedback(`Produto "${estNome.trim()}" salvo no estoque e sincronizado.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const excluirItemLista = async (tipo: string, id: string | null, msg: string) => {
    if (!id) return;
    setSalvando(true);
    try {
      await excluirSyncItem(uid, 'petshop', tipo, id, idToken);
      setFeedback(msg);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const lancamentosFiltrados = lancamentos.filter((l) =>
    subAbaFinanceiro === 'entradas' ? l.tipo === 'entrada' : l.tipo === 'saida'
  );

  return (
    <View style={styles.wrapper}>
      {feedback ? (
        <View style={styles.feedbackBox}>
          <Text style={styles.feedbackTexto}>
            {feedback} {isDemo ? '(salvo localmente na demo)' : ''}
          </Text>
        </View>
      ) : null}

      {submenu === 'novo_cadastro' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Central de Cadastros e Registros</Text>

          <View style={styles.tabsRow}>
            {(
              [
                ['tutor', 'Cadastrar Tutor'],
                ['pet', 'Cadastrar Pet'],
                ['agendar', 'Agendar Serviço'],
                ['despesa', 'Registrar Despesa / Estoque'],
              ] as [AbaCadastro, string][]
            ).map(([key, label]) => (
              <TouchableOpacity
                key={key}
                style={[styles.tab, abaCadastro === key && styles.tabAtiva]}
                onPress={() => {
                  setAbaCadastro(key);
                  setFeedback('');
                }}
              >
                <Text
                  style={[
                    styles.tabTexto,
                    abaCadastro === key && styles.tabTextoAtivo,
                  ]}
                >
                  {label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>

          {abaCadastro === 'tutor' && (
            <View style={styles.form}>
              <Text style={styles.label}>Nome do Tutor:</Text>
              <TextInput
                style={styles.input}
                placeholder="Nome Completo do Tutor"
                value={tutorNome}
                onChangeText={setTutorNome}
              />
              <Text style={styles.label}>CPF:</Text>
              <TextInput
                style={styles.input}
                placeholder="000.000.000-00"
                value={tutorCpf}
                onChangeText={(text) => setTutorCpf(formatCPF(text))}
                keyboardType="numeric"
                maxLength={14}
              />
              <Text style={styles.label}>Telefone:</Text>
              <TextInput
                style={styles.input}
                placeholder="(00) 00000-0000"
                value={tutorTelefone}
                onChangeText={(text) => setTutorTelefone(formatTelefone(text))}
                keyboardType="phone-pad"
                maxLength={15}
              />
              <Text style={styles.label}>E-mail:</Text>
              <TextInput
                style={styles.input}
                placeholder="exemplo@email.com"
                value={tutorEmail}
                onChangeText={(text) => setTutorEmail(sanitizeEmail(text))}
                keyboardType="email-address"
                autoCapitalize="none"
              />
              <TouchableOpacity
                style={[styles.btnPrimario, salvando && styles.disabled]}
                disabled={salvando}
                onPress={salvarTutor}
              >
                <Text style={styles.btnPrimarioTexto}>
                  Concluir Cadastro do Tutor
                </Text>
              </TouchableOpacity>
            </View>
          )}

          {abaCadastro === 'pet' && (
            <View style={styles.form}>
              <Text style={styles.label}>Nome do Paciente:</Text>
              <TextInput
                style={styles.input}
                placeholder="Nome do Pet"
                value={petNome}
                onChangeText={setPetNome}
              />
              <Text style={styles.label}>Espécie:</Text>
              <TextInput
                style={styles.input}
                placeholder="Ex: Cão, Gato"
                value={petEspecie}
                onChangeText={setPetEspecie}
              />
              <Text style={styles.label}>Raça:</Text>
              <TextInput
                style={styles.input}
                placeholder="Raça"
                value={petRaca}
                onChangeText={setPetRaca}
              />
              <Text style={styles.label}>Selecionar Tutor:</Text>
              <View style={styles.chipsRow}>
                {tutores.length === 0 ? (
                  <Text style={styles.linhaSub}>Cadastre um tutor primeiro (opcional).</Text>
                ) : (
                  tutores.map((t) => (
                    <TouchableOpacity
                      key={t.id}
                      style={[
                        styles.chip,
                        petTutorId === t.id && styles.chipAtivo,
                      ]}
                      onPress={() => setPetTutorId(t.id)}
                    >
                      <Text
                        style={[
                          styles.chipTexto,
                          petTutorId === t.id && styles.chipTextoAtivo,
                        ]}
                      >
                        {t.nome}
                      </Text>
                    </TouchableOpacity>
                  ))
                )}
              </View>
              <TouchableOpacity
                style={[styles.btnPrimario, salvando && styles.disabled]}
                disabled={salvando}
                onPress={salvarPet}
              >
                <Text style={styles.btnPrimarioTexto}>
                  Concluir Cadastro do Pet
                </Text>
              </TouchableOpacity>
            </View>
          )}

          {abaCadastro === 'agendar' && (
            <View style={styles.form}>
              <Text style={styles.label}>Selecionar Paciente:</Text>
              <View style={styles.chipsRow}>
                {pets.length === 0 ? (
                  <Text style={styles.linhaSub}>Nenhum pet cadastrado ainda.</Text>
                ) : (
                  pets.map((p) => (
                    <TouchableOpacity
                      key={p.id}
                      style={[
                        styles.chip,
                        agendaPetId === p.id && styles.chipAtivo,
                      ]}
                      onPress={() => setAgendaPetId(p.id)}
                    >
                      <Text
                        style={[
                          styles.chipTexto,
                          agendaPetId === p.id && styles.chipTextoAtivo,
                        ]}
                      >
                        {p.nome}
                      </Text>
                    </TouchableOpacity>
                  ))
                )}
              </View>
              <Text style={styles.label}>Serviço solicitado:</Text>
              <View style={styles.chipsRow}>
                {servicos.map((s) => (
                  <TouchableOpacity
                    key={s.id}
                    style={[
                      styles.chip,
                      agendaServico === s.nome && styles.chipAtivo,
                    ]}
                    onPress={() => {
                      setAgendaServico(s.nome);
                      setAgendaPreco(formatBRL(s.preco));
                    }}
                  >
                    <Text
                      style={[
                        styles.chipTexto,
                        agendaServico === s.nome && styles.chipTextoAtivo,
                      ]}
                    >
                      {s.nome}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
              <TextInput
                style={styles.input}
                placeholder="Nome do serviço"
                value={agendaServico}
                onChangeText={setAgendaServico}
              />
              <Text style={styles.label}>Data da Agenda:</Text>
              <TextInput
                style={styles.input}
                value={agendaData}
                onChangeText={(text) => setAgendaData(formatDataBR(text))}
                keyboardType="numeric"
              />
              <Text style={styles.label}>Horário:</Text>
              <TextInput
                style={styles.input}
                value={agendaHora}
                onChangeText={(text) => setAgendaHora(formatHora(text))}
                keyboardType="numeric"
              />
              <Text style={styles.label}>Preço Cobrado:</Text>
              <TextInput
                style={styles.input}
                value={agendaPreco}
                onChangeText={(text) => setAgendaPreco(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TouchableOpacity
                style={[styles.btnPrimario, salvando && styles.disabled]}
                disabled={salvando}
                onPress={confirmarAgendamento}
              >
                <Text style={styles.btnPrimarioTexto}>
                  Confirmar Agendamento
                </Text>
              </TouchableOpacity>
            </View>
          )}

          {abaCadastro === 'despesa' && (
            <View style={styles.form}>
              <Text style={styles.label}>Descrição do Gasto/Equipamento:</Text>
              <TextInput
                style={styles.input}
                placeholder="Ex: Máquina de Tosa, Aluguel, Shampoos"
                value={despesaDesc}
                onChangeText={setDespesaDesc}
              />
              <Text style={styles.label}>Valor Pago:</Text>
              <TextInput
                style={styles.input}
                value={despesaValor}
                onChangeText={(text) => setDespesaValor(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <Text style={styles.label}>Data do Pagamento:</Text>
              <TextInput
                style={styles.input}
                value={despesaData}
                onChangeText={(text) => setDespesaData(formatDataBR(text))}
                keyboardType="numeric"
              />
              <TouchableOpacity
                style={[styles.btnPrimario, salvando && styles.disabled]}
                disabled={salvando}
                onPress={registrarDespesa}
              >
                <Text style={styles.btnPrimarioTexto}>Registrar Despesa</Text>
              </TouchableOpacity>
            </View>
          )}
        </View>
      )}

      {submenu === 'cadastros' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Gerenciar Cadastros</Text>
          <View style={styles.tabsRow}>
            {(
              [
                ['servicos', `Serviços (${servicos.length})`],
                ['tutores', `Tutores (${tutores.length})`],
                ['pets', `Pets (${pets.length})`],
              ] as [SubAbaGerenciar, string][]
            ).map(([key, label]) => (
              <TouchableOpacity
                key={key}
                style={[
                  styles.tab,
                  subAbaGerenciar === key && styles.tabAtiva,
                ]}
                onPress={() => setSubAbaGerenciar(key)}
              >
                <Text
                  style={[
                    styles.tabTexto,
                    subAbaGerenciar === key && styles.tabTextoAtivo,
                  ]}
                >
                  {label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>

          {subAbaGerenciar === 'servicos' && (
            <>
              <View style={styles.inlineForm}>
                <TextInput
                  style={[styles.input, { flex: 1, marginBottom: 0 }]}
                  placeholder="Novo serviço específico"
                  value={novoServicoNome}
                  onChangeText={setNovoServicoNome}
                />
                <TextInput
                  style={[styles.input, { width: 115, marginBottom: 0 }]}
                  value={novoServicoPreco}
                  onChangeText={(text) => setNovoServicoPreco(formatMoedaBRL(text))}
                  keyboardType="numeric"
                />
                <TouchableOpacity
                  style={styles.btnSecundario}
                  disabled={salvando}
                  onPress={adicionarServico}
                >
                  <Text style={styles.btnSecundarioTexto}>+ Adicionar</Text>
                </TouchableOpacity>
              </View>
              {servicos.map((s) => (
                <TouchableOpacity
                  key={s.id}
                  style={[styles.linha, servicoSelecionadoId === s.id && styles.linhaSelecionada]}
                  onPress={() => setServicoSelecionadoId(s.id)}
                >
                  <Text style={styles.linhaTitulo}>
                    #{s.itemIdOriginal} • {s.nome}
                  </Text>
                  <Text style={styles.linhaValor}>{formatBRL(s.preco)}</Text>
                </TouchableOpacity>
              ))}
              {servicoSelecionadoId ? (
                <TouchableOpacity
                  style={styles.btnPerigo}
                  onPress={() => {
                    const id = servicoSelecionadoId;
                    setServicoSelecionadoId(null);
                    void excluirItemLista('servico', id, 'Serviço removido e sincronizado.');
                  }}
                >
                  <Text style={styles.btnBrancoTexto}>Excluir Serviço Selecionado</Text>
                </TouchableOpacity>
              ) : null}
            </>
          )}

          {subAbaGerenciar === 'tutores' && (
            <>
              {tutores.length === 0 ? (
                <Text style={styles.linhaSub}>Nenhum tutor cadastrado.</Text>
              ) : (
                tutores.map((t) => (
                  <TouchableOpacity
                    key={t.id}
                    style={[styles.linha, tutorSelecionadoId === t.id && styles.linhaSelecionada]}
                    onPress={() => setTutorSelecionadoId(t.id)}
                  >
                    <View style={{ flex: 1 }}>
                      <Text style={styles.linhaTitulo}>{t.nome}</Text>
                      <Text style={styles.linhaSub}>
                        {t.telefone || 'Sem telefone'} • {t.email || 'Sem e-mail'}
                      </Text>
                    </View>
                    <Text style={styles.linhaStatus}>{t.cpf || 'CPF pendente'}</Text>
                  </TouchableOpacity>
                ))
              )}
              {tutorSelecionadoId ? (
                <TouchableOpacity
                  style={styles.btnPerigo}
                  onPress={() => {
                    const id = tutorSelecionadoId;
                    setTutorSelecionadoId(null);
                    void excluirItemLista('tutor', id, 'Tutor removido e sincronizado.');
                  }}
                >
                  <Text style={styles.btnBrancoTexto}>Excluir Tutor Selecionado</Text>
                </TouchableOpacity>
              ) : null}
            </>
          )}

          {subAbaGerenciar === 'pets' && (
            <>
              {pets.length === 0 ? (
                <Text style={styles.linhaSub}>Nenhum pet cadastrado.</Text>
              ) : (
                pets.map((p) => (
                  <TouchableOpacity
                    key={p.id}
                    style={[styles.linha, petSelecionadoId === p.id && styles.linhaSelecionada]}
                    onPress={() => setPetSelecionadoId(p.id)}
                  >
                    <View style={{ flex: 1 }}>
                      <Text style={styles.linhaTitulo}>{p.nome}</Text>
                      <Text style={styles.linhaSub}>
                        {p.especie} • {p.raca} • Tutor: {p.tutorNome}
                      </Text>
                    </View>
                    <Text style={styles.linhaStatus}>ID {p.itemIdOriginal}</Text>
                  </TouchableOpacity>
                ))
              )}
              {petSelecionadoId ? (
                <TouchableOpacity
                  style={styles.btnPerigo}
                  onPress={() => {
                    const id = petSelecionadoId;
                    setPetSelecionadoId(null);
                    void excluirItemLista('pet', id, 'Pet removido e sincronizado.');
                  }}
                >
                  <Text style={styles.btnBrancoTexto}>Excluir Pet Selecionado</Text>
                </TouchableOpacity>
              ) : null}
            </>
          )}
        </View>
      )}

      {submenu === 'estoque' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Controle de Inventário / Estoque</Text>

          <View style={styles.form}>
            <Text style={styles.label}>Nome do Item:</Text>
            <TextInput
              style={styles.input}
              placeholder="Ex: Shampoo Claro"
              value={estNome}
              onChangeText={setEstNome}
            />
            <View style={styles.inlineForm}>
              <View style={{ flex: 1 }}>
                <Text style={styles.label}>Quantidade:</Text>
                <TextInput
                  style={styles.input}
                  value={estQtd}
                  onChangeText={(text) => setEstQtd(formatInteiro(text, 6))}
                  keyboardType="numeric"
                />
              </View>
              <View style={{ flex: 1 }}>
                <Text style={styles.label}>Preço de Custo:</Text>
                <TextInput
                  style={styles.input}
                  value={estCusto}
                  onChangeText={(text) => setEstCusto(formatMoedaBRL(text))}
                  keyboardType="numeric"
                />
              </View>
              <View style={{ flex: 1 }}>
                <Text style={styles.label}>Preço de Venda:</Text>
                <TextInput
                  style={styles.input}
                  value={estVenda}
                  onChangeText={(text) => setEstVenda(formatMoedaBRL(text))}
                  keyboardType="numeric"
                />
              </View>
            </View>
            <TouchableOpacity
              style={[styles.btnPrimario, salvando && styles.disabled]}
              disabled={salvando}
              onPress={registrarEstoque}
            >
              <Text style={styles.btnPrimarioTexto}>Registrar no Estoque</Text>
            </TouchableOpacity>
          </View>

          {estoque.length === 0 ? (
            <Text style={styles.linhaSub}>Nenhum produto cadastrado no estoque.</Text>
          ) : (
            estoque.map((item) => {
              const selecionado = item.id === estoqueSelecionadoId;
              return (
                <TouchableOpacity
                  key={item.id}
                  style={[styles.linha, selecionado && styles.linhaSelecionada]}
                  onPress={() => setEstoqueSelecionadoId(item.id)}
                >
                  <View style={{ flex: 1 }}>
                    <Text style={styles.linhaTitulo}>{item.nome}</Text>
                    <Text style={styles.linhaSub}>
                      Qtd: {item.qtd} • Custo: {formatBRL(item.custo)} • Venda:{' '}
                      {formatBRL(item.venda)}
                    </Text>
                  </View>
                  <Text style={styles.linhaStatus}>{item.status}</Text>
                </TouchableOpacity>
              );
            })
          )}

          <TouchableOpacity
            style={[styles.btnPerigo, !estoqueSelecionadoId && styles.disabled]}
            disabled={!estoqueSelecionadoId || salvando}
            onPress={() => {
              const id = estoqueSelecionadoId;
              setEstoqueSelecionadoId(null);
              void excluirItemLista('estoque', id, 'Item removido do estoque e sincronizado.');
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Item Selecionado</Text>
          </TouchableOpacity>
        </View>
      )}

      {submenu === 'financeiro' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Financeiro & Gastos</Text>

          <View style={styles.kpiRow}>
            <View style={styles.kpiCard}>
              <Text style={styles.kpiLabel}>Receita Bruta</Text>
              <Text style={[styles.kpiVal, { color: '#2E7D32' }]}>
                {formatBRL(totaisFinanceiros.bruto)}
              </Text>
            </View>
            <View style={styles.kpiCard}>
              <Text style={styles.kpiLabel}>Despesas</Text>
              <Text style={[styles.kpiVal, { color: '#BA3C2A' }]}>
                {formatBRL(totaisFinanceiros.despesas)}
              </Text>
            </View>
            <View style={styles.kpiCard}>
              <Text style={styles.kpiLabel}>Saldo Líquido</Text>
              <Text style={[styles.kpiVal, { color: '#2980B9' }]}>
                {formatBRL(totaisFinanceiros.liquido)}
              </Text>
            </View>
          </View>

          <View style={styles.tabsRow}>
            <TouchableOpacity
              style={[styles.tab, subAbaFinanceiro === 'entradas' && styles.tabAtiva]}
              onPress={() => setSubAbaFinanceiro('entradas')}
            >
              <Text
                style={[
                  styles.tabTexto,
                  subAbaFinanceiro === 'entradas' && styles.tabTextoAtivo,
                ]}
              >
                Entradas / Serviços
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.tab, subAbaFinanceiro === 'saidas' && styles.tabAtiva]}
              onPress={() => setSubAbaFinanceiro('saidas')}
            >
              <Text
                style={[
                  styles.tabTexto,
                  subAbaFinanceiro === 'saidas' && styles.tabTextoAtivo,
                ]}
              >
                Saídas / Despesas
              </Text>
            </TouchableOpacity>
          </View>

          {lancamentosFiltrados.length === 0 ? (
            <Text style={styles.linhaSub}>Nenhum lançamento nesta aba.</Text>
          ) : (
            lancamentosFiltrados.map((l) => {
              const sel = l.id === lancamentoSelecionadoId;
              return (
                <TouchableOpacity
                  key={l.id}
                  style={[styles.linha, sel && styles.linhaSelecionada]}
                  onPress={() => setLancamentoSelecionadoId(l.id)}
                >
                  <View style={{ flex: 1 }}>
                    <Text style={styles.linhaTitulo}>{l.descricao}</Text>
                    <Text style={styles.linhaSub}>
                      {l.clientePet} • {l.data}
                    </Text>
                  </View>
                  <Text
                    style={[
                      styles.linhaValor,
                      { color: l.tipo === 'entrada' ? '#2E7D32' : '#BA3C2A' },
                    ]}
                  >
                    {l.tipo === 'entrada' ? '+' : '-'} {formatBRL(l.valor)}
                  </Text>
                </TouchableOpacity>
              );
            })
          )}

          <TouchableOpacity
            style={[styles.btnPerigo, !lancamentoSelecionadoId && styles.disabled]}
            disabled={!lancamentoSelecionadoId || salvando}
            onPress={() => {
              const item = lancamentos.find((l) => l.id === lancamentoSelecionadoId);
              if (!item) return;
              setLancamentoSelecionadoId(null);
              void excluirItemLista(
                item.tipoItem,
                item.id,
                'Lançamento excluído e sincronizado.'
              );
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Lançamento Selecionado</Text>
          </TouchableOpacity>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: 12 },
  feedbackBox: {
    backgroundColor: '#CCFBF1',
    borderWidth: 1,
    borderColor: '#0D9488',
    borderRadius: 8,
    padding: 10,
  },
  feedbackTexto: { color: '#115E59', fontSize: 13, fontWeight: '600' },
  card: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    borderRadius: 10,
    padding: 16,
    gap: 12,
  },
  titulo: { fontSize: 16, fontWeight: '700', color: '#0F172A' },
  tabsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  tab: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  tabAtiva: { backgroundColor: '#0F172A', borderColor: '#0F172A' },
  tabTexto: { fontSize: 12, fontWeight: '600', color: '#334155' },
  tabTextoAtivo: { color: '#FFFFFF' },
  form: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 10,
    padding: 12,
    gap: 8,
  },
  inlineForm: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
  label: { fontSize: 12, fontWeight: '700', color: '#334155' },
  input: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 8,
    fontSize: 13,
    color: '#0F172A',
  },
  chipsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 16,
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  chipAtivo: { backgroundColor: '#0D9488', borderColor: '#0D9488' },
  chipTexto: { fontSize: 12, fontWeight: '600', color: '#334155' },
  chipTextoAtivo: { color: '#FFFFFF', fontWeight: '700' },
  btnPrimario: {
    backgroundColor: '#0D9488',
    borderRadius: 8,
    paddingVertical: 11,
    alignItems: 'center',
    marginTop: 4,
  },
  btnPrimarioTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 13 },
  btnSecundario: {
    backgroundColor: '#E2E8F0',
    borderRadius: 8,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  btnSecundarioTexto: { color: '#0F172A', fontWeight: '700', fontSize: 12 },
  btnPerigo: {
    backgroundColor: '#DC2626',
    borderRadius: 8,
    paddingVertical: 10,
    alignItems: 'center',
    marginTop: 6,
  },
  btnBrancoTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 13 },
  disabled: { opacity: 0.45 },
  linha: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    backgroundColor: '#F8FAFC',
    borderRadius: 8,
    padding: 10,
    gap: 10,
  },
  linhaSelecionada: { borderColor: '#0D9488', backgroundColor: '#F0FDFA' },
  linhaTitulo: { fontSize: 13, fontWeight: '700', color: '#0F172A' },
  linhaSub: { fontSize: 12, color: '#64748B', marginTop: 2 },
  linhaValor: { fontSize: 13, fontWeight: '700', color: '#059669' },
  linhaStatus: { fontSize: 12, fontWeight: '600', color: '#475569' },
  kpiRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  kpiCard: {
    flex: 1,
    minWidth: 140,
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 10,
    padding: 10,
  },
  kpiLabel: { fontSize: 11, fontWeight: '700', color: '#64748B' },
  kpiVal: { fontSize: 18, fontWeight: '800', marginTop: 4 },
});
