import React, { useMemo, useState } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { SubmenuModulo } from '../types/modulos';
import {
  formatCPF,
  formatDataBR,
  formatMoedaBRL,
  formatTelefone,
  isEmailValido,
  formatHora,
  formatInteiro,
  sanitizeEmail,
} from '../utils/masks';

interface TutorItem {
  id: string;
  nome: string;
  cpf: string;
  telefone: string;
  email: string;
}

interface PetItem {
  id: string;
  tutorId: string;
  tutorNome: string;
  nome: string;
  especie: string;
  raca: string;
}

interface ServicoFixo {
  id: string;
  nome: string;
  preco: number;
}

interface EstoqueItem {
  id: string;
  nome: string;
  qtd: number;
  custo: number;
  venda: number;
  status: string;
}

interface LancamentoFinanceiro {
  id: string;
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
  isDemo?: boolean;
  onAgendarServico?: (novo: {
    id: string;
    titulo: string;
    subtitulo: string;
    status: string;
    valor: string;
  }) => void;
}

type AbaCadastro = 'tutor' | 'pet' | 'agendar' | 'despesa';
type SubAbaGerenciar = 'servicos' | 'tutores' | 'pets';
type SubAbaFinanceiro = 'entradas' | 'saidas';

function formatBRL(valor: number): string {
  return `R$ ${valor.toFixed(2).replace('.', ',')}`;
}

function parseMoeda(texto: string): number {
  const digitos = texto.replace(/\D/g, '');
  if (!digitos) return 0;
  const valor = parseInt(digitos, 10) / 100;
  return Number.isFinite(valor) && valor >= 0 ? valor : 0;
}

export function PetShopModulosView({
  submenu,
  isDemo = true,
  onAgendarServico,
}: PetShopModulosViewProps) {
  const [feedback, setFeedback] = useState<string>('');

  const [tutores, setTutores] = useState<TutorItem[]>(isDemo ? [
    {
      id: '1',
      nome: 'Carlos Silva',
      cpf: '',
      telefone: '(27) 99988-1122',
      email: 'carlos@exemplo.com',
    },
  ] : []);

  const [pets, setPets] = useState<PetItem[]>(isDemo ? [
    {
      id: '1',
      tutorId: '1',
      tutorNome: 'Carlos Silva',
      nome: 'Rex',
      especie: 'Cão',
      raca: 'Pastor Alemão',
    },
  ] : []);

  const [servicos, setServicos] = useState<ServicoFixo[]>(isDemo ? [
    { id: '1', nome: 'Banho Simples', preco: 50 },
    { id: '2', nome: 'Banho e Tosa', preco: 80 },
    { id: '3', nome: 'Consulta Veterinária', preco: 120 },
    { id: '4', nome: 'Tosa Higiênica', preco: 40 },
  ] : []);

  const [estoque, setEstoque] = useState<EstoqueItem[]>(isDemo ? [
    {
      id: '1',
      nome: 'Shampoo Neutro 5L',
      qtd: 2,
      custo: 45,
      venda: 65,
      status: 'Estoque Crítico',
    },
  ] : []);
  const [estoqueSelecionadoId, setEstoqueSelecionadoId] = useState<string | null>(
    isDemo ? '1' : null
  );

  const [lancamentos, setLancamentos] = useState<LancamentoFinanceiro[]>(isDemo ? [
    {
      id: '1',
      tipo: 'entrada',
      clientePet: 'Rex',
      descricao: 'Banho e Tosa',
      data: '2026-12-18',
      valor: 90,
    },
    {
      id: '2',
      tipo: 'entrada',
      clientePet: 'Rex',
      descricao: 'Consulta Veterinária',
      data: '2026-12-19',
      valor: 150,
    },
    {
      id: '3',
      tipo: 'entrada',
      clientePet: 'Rex',
      descricao: 'Banho e Tosa',
      data: '2026-12-25',
      valor: 90,
    },
    {
      id: '4',
      tipo: 'saida',
      clientePet: 'Loja / Clínica',
      descricao: 'Despesas e reposição inicial',
      data: '2026-12-18',
      valor: 240,
    },
  ] : []);
  const [lancamentoSelecionadoId, setLancamentoSelecionadoId] = useState<
    string | null
  >(null);

  const [abaCadastro, setAbaCadastro] = useState<AbaCadastro>('tutor');
  const [subAbaGerenciar, setSubAbaGerenciar] =
    useState<SubAbaGerenciar>('servicos');
  const [subAbaFinanceiro, setSubAbaFinanceiro] =
    useState<SubAbaFinanceiro>('entradas');

  const [tutorNome, setTutorNome] = useState('');
  const [tutorCpf, setTutorCpf] = useState('');
  const [tutorTelefone, setTutorTelefone] = useState('');
  const [tutorEmail, setTutorEmail] = useState('');

  const [petNome, setPetNome] = useState('');
  const [petEspecie, setPetEspecie] = useState('');
  const [petRaca, setPetRaca] = useState('');
  const [petTutorId, setPetTutorId] = useState('1');

  const [agendaPetId, setAgendaPetId] = useState('1');
  const [agendaServico, setAgendaServico] = useState('Banho Simples');
  const [agendaData, setAgendaData] = useState('18/12/2026');
  const [agendaHora, setAgendaHora] = useState('16:00');
  const [agendaPreco, setAgendaPreco] = useState('R$ 50,00');

  const [despesaDesc, setDespesaDesc] = useState('');
  const [despesaValor, setDespesaValor] = useState('R$ 0,00');
  const [despesaData, setDespesaData] = useState('18/12/2026');

  const [novoServicoNome, setNovoServicoNome] = useState('');
  const [novoServicoPreco, setNovoServicoPreco] = useState('R$ 60,00');

  const [estNome, setEstNome] = useState('');
  const [estQtd, setEstQtd] = useState('1');
  const [estCusto, setEstCusto] = useState('R$ 0,00');
  const [estVenda, setEstVenda] = useState('R$ 0,00');

  const totaisFinanceiros = useMemo(() => {
    const bruto = lancamentos
      .filter((l) => l.tipo === 'entrada')
      .reduce((acc, l) => acc + l.valor, 0);
    const despesas = lancamentos
      .filter((l) => l.tipo === 'saida')
      .reduce((acc, l) => acc + l.valor, 0);
    return {
      bruto,
      despesas,
      liquido: bruto - despesas,
    };
  }, [lancamentos]);

  const salvarTutor = () => {
    if (!tutorNome.trim()) {
      setFeedback('Informe o nome do tutor.');
      return;
    }
    const novo: TutorItem = {
      id: String(Date.now()),
      nome: tutorNome.trim(),
      cpf: tutorCpf.trim(),
      telefone: tutorTelefone.trim(),
      email: tutorEmail.trim(),
    };
    setTutores((prev) => [...prev, novo]);
    setPetTutorId(novo.id);
    setTutorNome('');
    setTutorCpf('');
    setTutorTelefone('');
    setTutorEmail('');
    setFeedback(`Tutor "${novo.nome}" cadastrado.`);
  };

  const salvarPet = () => {
    if (!petNome.trim()) {
      setFeedback('Informe o nome do paciente/pet.');
      return;
    }
    const tutor = tutores.find((t) => t.id === petTutorId) ?? tutores[0];
    const novo: PetItem = {
      id: String(Date.now()),
      tutorId: tutor?.id ?? '1',
      tutorNome: tutor?.nome ?? 'Sem tutor',
      nome: petNome.trim(),
      especie: petEspecie.trim() || 'Cão',
      raca: petRaca.trim() || 'SRD',
    };
    setPets((prev) => [...prev, novo]);
    setAgendaPetId(novo.id);
    setPetNome('');
    setPetEspecie('');
    setPetRaca('');
    setFeedback(`Pet "${novo.nome}" vinculado a ${novo.tutorNome}.`);
  };

  const confirmarAgendamento = () => {
  const pet = pets.find((p) => p.id === agendaPetId) ?? pets[0];
  const valorNum = parseMoeda(agendaPreco);
  const dataFormatada = formatDataBR(agendaData) || '18/12/2026';
  const id = String(Date.now());

  setLancamentos((prev) => [
    {
      id,
      tipo: 'entrada',
      clientePet: pet?.nome ?? 'Paciente',
      descricao: agendaServico.trim() || 'Serviço',
      data: dataFormatada,
      valor: valorNum,
    },
    ...prev,
  ]);

  onAgendarServico?.({
    id,
    titulo: `${pet?.tutorNome ?? 'Tutor'} • ${pet?.nome ?? 'Pet'}`,
    subtitulo: `${agendaServico} • ${dataFormatada} às ${agendaHora}`,
    status: 'Agendado',
    valor: formatBRL(valorNum),
  });

  setFeedback(`Agendamento confirmado para ${pet?.nome ?? 'Pet'}.`);
};

const registrarDespesa = () => {
  if (!despesaDesc.trim()) {
    setFeedback('Informe a descrição do gasto ou equipamento.');
    return;
  }

  const valorNum = parseMoeda(despesaValor);
  const dataFormatada = formatDataBR(despesaData) || '18/12/2026';

  setLancamentos((prev) => [
    {
      id: String(Date.now()),
      tipo: 'saida',
      clientePet: 'Despesa',
      descricao: despesaDesc.trim(),
      data: dataFormatada,
      valor: valorNum,
    },
    ...prev,
  ]);

  setDespesaDesc('');
  setDespesaValor(formatMoedaBRL('0'));
  setFeedback('Despesa registrada no fluxo financeiro.');
};

const adicionarServico = () => {
  if (!novoServicoNome.trim()) {
    setFeedback('Informe o nome do serviço.');
    return;
  }

  const preco = parseMoeda(novoServicoPreco);

  setServicos((prev) => [
    ...prev,
    { id: String(Date.now()), nome: novoServicoNome.trim(), preco },
  ]);

  setNovoServicoNome('');
  setNovoServicoPreco(formatMoedaBRL('6000'));
  setFeedback('Serviço adicionado à tabela de preços fixos.');
};

const registrarEstoque = () => {
  if (!estNome.trim()) {
    setFeedback('Informe o nome do produto.');
    return;
  }

  const qtd = Math.max(1, parseInt(estQtd, 10) || 1);
  const custo = parseMoeda(estCusto);
  const venda = parseMoeda(estVenda);

  const novo: EstoqueItem = {
    id: String(Date.now()),
    nome: estNome.trim(),
    qtd,
    custo,
    venda,
    status: qtd <= 3 ? 'Estoque Crítico' : 'OK',
  };

  setEstoque((prev) => [...prev, novo]);
  setEstoqueSelecionadoId(novo.id);
  setEstNome('');
  setEstQtd('1');
  setEstCusto(formatMoedaBRL('0'));
  setEstVenda(formatMoedaBRL('0'));
  setFeedback(`Produto "${novo.nome}" registrado no estoque.`);
};

  const excluirEstoque = () => {
    if (!estoqueSelecionadoId) return;
    setEstoque((prev) => prev.filter((item) => item.id !== estoqueSelecionadoId));
    setEstoqueSelecionadoId(null);
    setFeedback('Item removido do estoque.');
  };

  const excluirLancamento = () => {
    if (!lancamentoSelecionadoId) return;
    setLancamentos((prev) =>
      prev.filter((item) => item.id !== lancamentoSelecionadoId)
    );
    setLancamentoSelecionadoId(null);
    setFeedback('Lançamento removido.');
  };

  return (
    <View style={styles.wrapper}>
      {feedback ? (
        <View style={styles.feedbackBox}>
          <Text style={styles.feedbackTexto}>
            {feedback} {isDemo ? '(estado local da demo)' : ''}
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
              <TouchableOpacity style={styles.btnPrimario} onPress={salvarTutor}>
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
                {tutores.map((t) => (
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
                ))}
              </View>
              <TouchableOpacity style={styles.btnPrimario} onPress={salvarPet}>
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
                {pets.map((p) => (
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
                ))}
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
                style={styles.btnPrimario}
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
                style={styles.btnPrimario}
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
                ['servicos', 'Serviços Preços Fixos'],
                ['tutores', 'Tutores'],
                ['pets', 'Pets'],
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
                  onPress={adicionarServico}
                >
                  <Text style={styles.btnSecundarioTexto}>+ Adicionar</Text>
                </TouchableOpacity>
              </View>
              {servicos.map((s) => (
                <View key={s.id} style={styles.linha}>
                  <Text style={styles.linhaTitulo}>
                    #{s.id} • {s.nome}
                  </Text>
                  <Text style={styles.linhaValor}>{formatBRL(s.preco)}</Text>
                </View>
              ))}
            </>
          )}

          {subAbaGerenciar === 'tutores' &&
            tutores.map((t) => (
              <View key={t.id} style={styles.linha}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{t.nome}</Text>
                  <Text style={styles.linhaSub}>
                    {t.telefone || 'Sem telefone'} • {t.email || 'Sem e-mail'}
                  </Text>
                </View>
                <Text style={styles.linhaStatus}>{t.cpf || 'CPF pendente'}</Text>
              </View>
            ))}

          {subAbaGerenciar === 'pets' &&
            pets.map((p) => (
              <View key={p.id} style={styles.linha}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{p.nome}</Text>
                  <Text style={styles.linhaSub}>
                    {p.especie} • {p.raca} • Tutor: {p.tutorNome}
                  </Text>
                </View>
                <Text style={styles.linhaStatus}>ID {p.id}</Text>
              </View>
            ))}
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
                <Text style={styles.label}>Quantidade Inicial:</Text>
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
              style={styles.btnPrimario}
              onPress={registrarEstoque}
            >
              <Text style={styles.btnPrimarioTexto}>Registrar no Estoque</Text>
            </TouchableOpacity>
          </View>

          {estoque.map((item) => {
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
          })}

          <TouchableOpacity
            style={[
              styles.btnPerigo,
              !estoqueSelecionadoId && styles.btnDesabilitado,
            ]}
            disabled={!estoqueSelecionadoId}
            onPress={excluirEstoque}
          >
            <Text style={styles.btnPerigoTexto}>
              Excluir Item Selecionado do Estoque
            </Text>
          </TouchableOpacity>
        </View>
      )}

      {submenu === 'financeiro' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>
            Fluxo de Caixa e Indicadores Financeiros
          </Text>

          <View style={styles.resumoRow}>
            <View style={styles.resumoCard}>
              <Text style={styles.resumoLabel}>FATURAMENTO BRUTO</Text>
              <Text style={[styles.resumoValor, { color: '#2E7D32' }]}>
                {formatBRL(totaisFinanceiros.bruto)}
              </Text>
            </View>
            <View style={styles.resumoCard}>
              <Text style={styles.resumoLabel}>DESPESAS TOTAIS</Text>
              <Text style={[styles.resumoValor, { color: '#BA3C2A' }]}>
                {formatBRL(totaisFinanceiros.despesas)}
              </Text>
            </View>
            <View style={styles.resumoCard}>
              <Text style={styles.resumoLabel}>LUCRO LÍQUIDO</Text>
              <Text style={[styles.resumoValor, { color: '#B7791F' }]}>
                {formatBRL(totaisFinanceiros.liquido)}
              </Text>
            </View>
          </View>

          <View style={styles.tabsRow}>
            <TouchableOpacity
              style={[
                styles.tab,
                subAbaFinanceiro === 'entradas' && styles.tabAtiva,
              ]}
              onPress={() => setSubAbaFinanceiro('entradas')}
            >
              <Text
                style={[
                  styles.tabTexto,
                  subAbaFinanceiro === 'entradas' && styles.tabTextoAtivo,
                ]}
              >
                Entradas (Serviços)
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[
                styles.tab,
                subAbaFinanceiro === 'saidas' && styles.tabAtiva,
              ]}
              onPress={() => setSubAbaFinanceiro('saidas')}
            >
              <Text
                style={[
                  styles.tabTexto,
                  subAbaFinanceiro === 'saidas' && styles.tabTextoAtivo,
                ]}
              >
                Saídas (Despesas / Estoque)
              </Text>
            </TouchableOpacity>
          </View>

          {lancamentos
            .filter((l) =>
              subAbaFinanceiro === 'entradas'
                ? l.tipo === 'entrada'
                : l.tipo === 'saida'
            )
            .map((l) => {
              const selecionado = l.id === lancamentoSelecionadoId;
              return (
                <TouchableOpacity
                  key={l.id}
                  style={[styles.linha, selecionado && styles.linhaSelecionada]}
                  onPress={() => setLancamentoSelecionadoId(l.id)}
                >
                  <View style={{ flex: 1 }}>
                    <Text style={styles.linhaTitulo}>
                      {l.clientePet} • {l.descricao}
                    </Text>
                    <Text style={styles.linhaSub}>Data: {l.data}</Text>
                  </View>
                  <Text
                    style={[
                      styles.linhaValor,
                      { color: l.tipo === 'entrada' ? '#2E7D32' : '#BA3C2A' },
                    ]}
                  >
                    {l.tipo === 'entrada' ? '' : '- '}
                    {formatBRL(l.valor)}
                  </Text>
                </TouchableOpacity>
              );
            })}

          <TouchableOpacity
            style={[
              styles.btnPerigo,
              !lancamentoSelecionadoId && styles.btnDesabilitado,
            ]}
            disabled={!lancamentoSelecionadoId}
            onPress={excluirLancamento}
          >
            <Text style={styles.btnPerigoTexto}>Excluir Entrada Selecionada</Text>
          </TouchableOpacity>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: 12 },
  feedbackBox: {
    backgroundColor: '#E8EFE6',
    borderWidth: 1,
    borderColor: '#8CA485',
    borderRadius: 8,
    padding: 10,
  },
  feedbackTexto: { color: '#262320', fontSize: 13, fontWeight: '600' },
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#D1C7BD',
    padding: 16,
  },
  titulo: {
    fontSize: 16,
    fontWeight: '700',
    color: '#3A3530',
    marginBottom: 12,
  },
  tabsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 14 },
  tab: {
    backgroundColor: '#F3EFE6',
    borderWidth: 1,
    borderColor: '#D1C7BD',
    borderRadius: 6,
    paddingVertical: 8,
    paddingHorizontal: 12,
  },
  tabAtiva: { backgroundColor: '#8CA485', borderColor: '#8CA485' },
  tabTexto: { color: '#3A3530', fontSize: 12, fontWeight: '600' },
  tabTextoAtivo: { color: '#262320', fontWeight: '700' },
  form: { gap: 8, marginBottom: 14 },
  inlineForm: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    alignItems: 'center',
    marginBottom: 12,
  },
  label: { fontSize: 12, fontWeight: '700', color: '#5C534E' },
  input: {
    backgroundColor: '#FAF8F4',
    borderWidth: 1,
    borderColor: '#D1C7BD',
    borderRadius: 6,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: '#3A3530',
    marginBottom: 4,
  },
  chipsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginBottom: 6 },
  chip: {
    backgroundColor: '#F3EFE6',
    borderRadius: 6,
    paddingVertical: 6,
    paddingHorizontal: 10,
    borderWidth: 1,
    borderColor: '#D1C7BD',
  },
  chipAtivo: { backgroundColor: '#3A3530', borderColor: '#3A3530' },
  chipTexto: { fontSize: 12, color: '#3A3530' },
  chipTextoAtivo: { color: '#F3EFE6', fontWeight: '700' },
  btnPrimario: {
    backgroundColor: '#C9C0B1',
    borderRadius: 6,
    paddingVertical: 12,
    alignItems: 'center',
    marginTop: 6,
  },
  btnPrimarioTexto: { color: '#2F2D29', fontWeight: '700', fontSize: 14 },
  btnSecundario: {
    backgroundColor: '#8CA485',
    borderRadius: 6,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  btnSecundarioTexto: { color: '#262320', fontWeight: '700', fontSize: 13 },
  btnPerigo: {
    backgroundColor: '#BA3C2A',
    borderRadius: 6,
    paddingVertical: 11,
    alignItems: 'center',
    marginTop: 12,
  },
  btnPerigoTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 13 },
  btnDesabilitado: { opacity: 0.45 },
  linha: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 11,
    borderTopWidth: 1,
    borderTopColor: '#EAE4DC',
    gap: 10,
  },
  linhaSelecionada: { backgroundColor: '#F3EFE6', paddingHorizontal: 8 },
  linhaTitulo: { color: '#3A3530', fontSize: 14, fontWeight: '700' },
  linhaSub: { color: '#5C534E', fontSize: 12, marginTop: 2 },
  linhaValor: { color: '#2E7D32', fontSize: 14, fontWeight: '700' },
  linhaStatus: { color: '#5C534E', fontSize: 12 },
  resumoRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 10, marginBottom: 14 },
  resumoCard: {
    flex: 1,
    minWidth: 180,
    backgroundColor: '#F3EFE6',
    borderRadius: 8,
    padding: 12,
    borderWidth: 1,
    borderColor: '#D1C7BD',
  },
  resumoLabel: { fontSize: 11, fontWeight: '700', color: '#5C534E' },
  resumoValor: { fontSize: 20, fontWeight: '700', marginTop: 4 },
});