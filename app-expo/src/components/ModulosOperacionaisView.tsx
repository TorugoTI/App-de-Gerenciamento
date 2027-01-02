import React, { useMemo, useState } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { excluirSyncItem, salvarSyncItem } from '../services/syncItemsService';
import { ModuloId, SubmenuModulo, SyncItem } from '../types/modulos';
import {
  formatDataBR,
  formatDiaVencimento,
  formatInteiro,
  formatMoedaBRL,
  formatTelefone,
  isEmailValido,
  parseMoeda,
  sanitizeEmail,
} from '../utils/masks';

interface MensalidadeItem {
  id: string;
  itemIdOriginal: string;
  alunoId?: string;
  aluno: string;
  modalidade: string;
  competencia: string;
  vencimento: string;
  valor: number;
  status: 'Pago' | 'Pendente';
  formaPgto: string;
}

interface MatriculaItem {
  id: string;
  itemIdOriginal: string;
  aluno: string;
  telefone: string;
  dataInicio: string;
  modalidade: string;
  tipoAula: string;
  frequencia: string;
  mensalidade: number;
  vencDia: number;
}

interface AnalisandoItem {
  id: string;
  itemIdOriginal: string;
  nome: string;
  telefone: string;
  email: string;
  valorSessao: number;
  frequencia: string;
  notas: string;
}

interface GastoClinicoItem {
  id: string;
  itemIdOriginal: string;
  descricao: string;
  categoria: string;
  data: string;
  valor: number;
}

interface ContaBancariaItem {
  id: string;
  itemIdOriginal: string;
  instituicao: string;
  tipo: string;
  finalConta: string;
  limiteCartao: number;
  saldoAtual: number;
  status: string;
}

interface GastoMensalItem {
  id: string;
  itemIdOriginal: string;
  descricao: string;
  categoria: string;
  valor: number;
  diaVencimento: number;
  competencia: string;
  status: 'Pago' | 'Pendente';
  formaPagamento: string;
}

const ATALHOS_GASTO_MENSAL: { nome: string; categoria: string }[] = [
  { nome: 'Aluguel', categoria: 'Moradia' },
  { nome: 'Água', categoria: 'Água / Luz / Internet' },
  { nome: 'Luz', categoria: 'Água / Luz / Internet' },
  { nome: 'Comida / Mercado', categoria: 'Alimentação / Comida' },
  { nome: 'Internet', categoria: 'Água / Luz / Internet' },
  { nome: 'Gás', categoria: 'Água / Luz / Internet' },
];

const CATEGORIAS_GASTO_MENSAL = [
  'Moradia',
  'Água / Luz / Internet',
  'Alimentação / Comida',
  'Transporte',
  'Saúde',
  'Educação',
  'Lazer',
  'Outros',
] as const;

const FORMAS_PGTO_MENSAL = [
  'Pix / Débito',
  'Boleto',
  'Cartão de Crédito',
  'Débito Automático',
  'Dinheiro',
] as const;

interface ModulosOperacionaisViewProps {
  modulo: Extract<ModuloId, 'pilates' | 'psicanalise' | 'pessoal'>;
  submenu: SubmenuModulo;
  uid: string;
  idToken?: string;
  itens: SyncItem[];
  isDemo?: boolean;
  onDadosAlterados: () => void | Promise<void>;
}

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

export function ModulosOperacionaisView({
  modulo,
  submenu,
  uid,
  idToken,
  itens,
  isDemo = false,
  onDadosAlterados,
}: ModulosOperacionaisViewProps) {
  const [feedback, setFeedback] = useState('');
  const [salvando, setSalvando] = useState(false);

  const matriculas = useMemo<MatriculaItem[]>(() => {
    return itens
      .filter(
        (i) =>
          !i.excluido &&
          (i.tipo === 'aluno_pilates' || i.tipo === 'aluno' || i.tipo === 'matricula')
      )
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          aluno: String(i.cliente || extra.nome || 'Aluno'),
          telefone: String(extra.telefone || ''),
          dataInicio: String(extra.data_inicio || i.data || ''),
          modalidade: String(extra.tipo_modalidade || i.pet || 'Pilates Clássico'),
          tipoAula: String(extra.tipo_aula || i.servico || 'Aparelho'),
          frequencia: String(extra.plano_frequencia || '2x na semana'),
          mensalidade: Number(extra.valor_mensalidade ?? i.valor ?? 0),
          vencDia: Number(extra.dia_vencimento ?? 10),
        };
      });
  }, [itens]);

  const mensalidades = useMemo<MensalidadeItem[]>(() => {
    const mapaAlunos = new Map(matriculas.map((m) => [m.itemIdOriginal, m]));
    return itens
      .filter(
        (i) =>
          !i.excluido &&
          (i.tipo === 'mensalidade_pilates' || i.tipo === 'mensalidade')
      )
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        const aId = String(extra.aluno_id || '');
        const alunoRef = mapaAlunos.get(aId);
        const stLower = String(i.status || '').toLowerCase();
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          alunoId: aId || undefined,
          aluno: String(i.cliente || extra.aluno_nome || alunoRef?.aluno || 'Aluno'),
          modalidade: String(extra.tipo_modalidade || i.pet || alunoRef?.modalidade || 'Pilates'),
          competencia: String(extra.competencia || (i.data || '').slice(0, 7) || new Date().toISOString().slice(0, 7)),
          vencimento: String(extra.data_vencimento || i.data || ''),
          valor: Number(i.valor || 0),
          status: stLower === 'pago' ? 'Pago' : 'Pendente',
          formaPgto: String(i.pagamento || i.pgto || extra.forma_pagamento || ''),
        };
      });
  }, [itens, matriculas]);

  const analisandos = useMemo<AnalisandoItem[]>(() => {
    return itens
      .filter(
        (i) =>
          !i.excluido &&
          (i.tipo === 'paciente_psicanalise' || i.tipo === 'paciente' || i.tipo === 'analisando')
      )
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          nome: String(i.cliente || extra.nome || 'Analisando'),
          telefone: String(extra.telefone || ''),
          email: String(extra.email || ''),
          valorSessao: Number(extra.valor_sessao ?? i.valor ?? 150),
          frequencia: String(extra.frequencia || 'Semanal'),
          notas: String(extra.observacoes_clinicas || i.observacao || ''),
        };
      });
  }, [itens]);

  const gastos = useMemo<GastoClinicoItem[]>(() => {
    return itens
      .filter((i) => !i.excluido && (i.tipo === 'gasto' || i.tipo === 'financeiro'))
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          descricao: String(extra.descricao || i.servico || i.cliente || 'Despesa'),
          categoria: String(extra.categoria || 'Consultório / Sala'),
          data: String(extra.data_gasto || i.data || ''),
          valor: Math.abs(Number(i.valor || 0)),
        };
      });
  }, [itens]);

  const contas = useMemo<ContaBancariaItem[]>(() => {
    return itens
      .filter(
        (i) =>
          !i.excluido &&
          (i.tipo === 'conta_bancaria' || i.tipo === 'conta' || i.tipo === 'conexao_bancaria')
      )
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          instituicao: String(extra.instituicao || i.cliente || 'Banco'),
          tipo: String(extra.tipo_conta || i.pet || 'Conta Corrente'),
          finalConta: String(extra.ultimos_digitos || extra.final_conta || '0000'),
          limiteCartao: Number(extra.limite_cartao ?? 0),
          saldoAtual: Number(extra.saldo_atual ?? i.valor ?? 0),
          status: String(extra.status_conexao || i.status || 'Conectado'),
        };
      });
  }, [itens]);

  const mesPadrao = new Date().toISOString().slice(0, 7);
  const [compFiltro, setCompFiltro] = useState(mesPadrao);
  const [mensalSelId, setMensalSelId] = useState<string | null>(null);
  const [mensalDesc, setMensalDesc] = useState('');
  const [mensalCategoria, setMensalCategoria] = useState('Moradia');
  const [mensalValor, setMensalValor] = useState('R$ 0,00');
  const [mensalDia, setMensalDia] = useState('10');
  const [mensalFormaPgto, setMensalFormaPgto] = useState('Pix / Débito');
  const [mensalStatusInicial, setMensalStatusInicial] = useState<'Pendente' | 'Pago'>('Pendente');

  const gastosMensaisTodos = useMemo<GastoMensalItem[]>(() => {
    return itens
      .filter(
        (i) =>
          !i.excluido &&
          (i.tipo === 'gasto_mensal_pessoal' ||
            i.tipo === 'gasto_mensal' ||
            i.tipo === 'despesa_mensal')
      )
      .map((i) => {
        const extra = (i.extra || {}) as Record<string, any>;
        const stLower = String(extra.status || i.status || 'Pendente').toLowerCase();
        const comp = String(extra.competencia || (i.data || '').slice(0, 7) || mesPadrao);
        return {
          id: i.id,
          itemIdOriginal: String(i.itemIdOriginal || extra.id || i.id),
          descricao: String(extra.descricao || i.servico || i.cliente || 'Gasto Mensal'),
          categoria: String(extra.categoria || 'Moradia'),
          valor: Math.abs(Number(extra.valor_previsto ?? i.valor ?? 0)),
          diaVencimento: Number(extra.dia_vencimento ?? 10),
          competencia: comp,
          status: (stLower === 'pago' ? 'Pago' : 'Pendente') as 'Pago' | 'Pendente',
          formaPagamento: String(extra.forma_pagamento || i.pagamento || i.pgto || 'Pix / Débito'),
        };
      })
      .sort((a, b) => a.diaVencimento - b.diaVencimento);
  }, [itens, mesPadrao]);

  const gastosMensaisDoMes = useMemo(() => {
    const comp = compFiltro.trim() || mesPadrao;
    return gastosMensaisTodos.filter((g) => g.competencia === comp);
  }, [gastosMensaisTodos, compFiltro, mesPadrao]);

  const resumoOrcamentoMensal = useMemo(() => {
    const comp = compFiltro.trim() || mesPadrao;
    const movs = itens.filter(
      (i) =>
        !i.excluido &&
        (String(i.tipo || '').includes('movimentacao') || String(i.tipo || '') === 'financeiro')
    );
    let entradasMes = 0;
    let saidasMovMes = 0;
    let entradasTotal = 0;
    let saidasMovTotal = 0;
    for (const m of movs) {
      const val = Math.abs(Number(m.valor || 0));
      const isEnt = String(m.status || '').trim().toLowerCase() === 'entrada';
      const noMes = String(m.data || '').startsWith(comp);
      if (isEnt) {
        entradasTotal += val;
        if (noMes) entradasMes += val;
      } else {
        saidasMovTotal += val;
        if (noMes) saidasMovMes += val;
      }
    }
    const temMovNoMes = entradasMes > 0 || saidasMovMes > 0;
    const totalEntra = temMovNoMes ? entradasMes : entradasTotal;
    const outrasSaidas = temMovNoMes ? saidasMovMes : saidasMovTotal;
    const totalFixos = gastosMensaisDoMes.reduce((s, g) => s + g.valor, 0);
    const fixosPagos = gastosMensaisDoMes
      .filter((g) => g.status === 'Pago')
      .reduce((s, g) => s + g.valor, 0);
    const fixosPendentes = totalFixos - fixosPagos;
    const totalSai = totalFixos + outrasSaidas;
    const balanco = totalEntra - totalSai;
    return {
      comp,
      totalEntra,
      totalFixos,
      fixosPagos,
      fixosPendentes,
      outrasSaidas,
      totalSai,
      balanco,
    };
  }, [itens, gastosMensaisDoMes, compFiltro, mesPadrao]);

  const [mensalidadeSelId, setMensalidadeSelId] = useState<string | null>(null);
  const [matriculaSelId, setMatriculaSelId] = useState<string | null>(null);
  const [analisandoSelId, setAnalisandoSelId] = useState<string | null>(null);
  const [gastoSelId, setGastoSelId] = useState<string | null>(null);
  const [contaSelId, setContaSelId] = useState<string | null>(null);

  const [matAluno, setMatAluno] = useState('');
  const [matTelefone, setMatTelefone] = useState('');
  const [matDataInicio, setMatDataInicio] = useState(hojeBR());
  const [matModalidade, setMatModalidade] = useState('Pilates Clássico');
  const [matTipoAula, setMatTipoAula] = useState('Aparelho');
  const [matFrequencia, setMatFrequencia] = useState('2x na semana');
  const [matMensalidade, setMatMensalidade] = useState('R$ 300,00');
  const [matVencDia, setMatVencDia] = useState('10');

  const [anaNome, setAnaNome] = useState('');
  const [anaTelefone, setAnaTelefone] = useState('');
  const [anaEmail, setAnaEmail] = useState('');
  const [anaValor, setAnaValor] = useState('R$ 150,00');
  const [anaFrequencia, setAnaFrequencia] = useState('Semanal');
  const [anaNotas, setAnaNotas] = useState('');

  const [gastoDesc, setGastoDesc] = useState('');
  const [gastoCategoria, setGastoCategoria] = useState('Consultório / Sala');
  const [gastoValor, setGastoValor] = useState('R$ 0,00');
  const [gastoData, setGastoData] = useState(hojeBR());

  const [instituicao, setInstituicao] = useState('');
  const [tipoConta, setTipoConta] = useState('Conta Corrente + Cartão');
  const [finalConta, setFinalConta] = useState('');
  const [limiteCartao, setLimiteCartao] = useState('R$ 0,00');
  const [saldoInicial, setSaldoInicial] = useState('R$ 0,00');

  const confirmarPagamentoMensal = async () => {
    const sel = mensalidades.find((m) => m.id === mensalidadeSelId);
    if (!sel) return;
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'pilates',
        {
          id: sel.id,
          itemIdOriginal: sel.itemIdOriginal,
          tipo: 'mensalidade_pilates',
          aba: 'mensalidades',
          cliente: sel.aluno,
          pet: sel.modalidade,
          data: sel.vencimento,
          valor: sel.valor,
          pagamento: sel.formaPgto || 'Pix',
          status: 'Pago',
          extra: {
            aluno_id: sel.alunoId,
            aluno_nome: sel.aluno,
            competencia: sel.competencia,
            data_vencimento: sel.vencimento,
            data_pagamento: new Date().toISOString().slice(0, 10),
          },
        },
        idToken
      );
      setFeedback('Pagamento mensal confirmado e sincronizado.');
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const gerarMensalidadesMes = async () => {
    const mesAtual = new Date().toISOString().slice(0, 7);
    const existentes = new Set(
      mensalidades.filter((m) => m.competencia === mesAtual).map((m) => m.aluno.toLowerCase())
    );
    const faltantes = matriculas.filter((mat) => !existentes.has(mat.aluno.toLowerCase()));
    if (faltantes.length === 0) {
      setFeedback(`Mensalidades de ${mesAtual} já geradas para todos os alunos ativos.`);
      return;
    }
    setSalvando(true);
    try {
      for (let i = 0; i < faltantes.length; i += 1) {
        const mat = faltantes[i];
        const venc = `${mesAtual}-${String(mat.vencDia).padStart(2, '0')}`;
        await salvarSyncItem(
          uid,
          'pilates',
          {
            id: `mensalidade_pilates_${Date.now()}_${i}`,
            tipo: 'mensalidade_pilates',
            aba: 'mensalidades',
            cliente: mat.aluno,
            pet: mat.modalidade,
            data: venc,
            valor: mat.mensalidade,
            pagamento: '',
            status: 'Pendente',
            extra: {
              aluno_id: mat.itemIdOriginal,
              aluno_nome: mat.aluno,
              competencia: mesAtual,
              data_vencimento: venc,
            },
          },
          idToken
        );
      }
      setFeedback(`${faltantes.length} mensalidade(s) gerada(s) e sincronizada(s).`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const concluirMatricula = async () => {
    if (!matAluno.trim()) {
      setFeedback('Informe o nome completo do aluno.');
      return;
    }
    const valorNum = parseMoeda(matMensalidade);
    const vencDia = Math.min(28, Math.max(1, parseInt(matVencDia, 10) || 10));
    const dataIso = dataBRparaISO(matDataInicio);
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'pilates',
        {
          id: `aluno_pilates_${Date.now()}`,
          tipo: 'aluno_pilates',
          aba: 'matriculas',
          cliente: matAluno.trim(),
          pet: matModalidade,
          servico: matTipoAula,
          data: dataIso,
          valor: valorNum,
          status: 'Ativo',
          extra: {
            nome: matAluno.trim(),
            telefone: formatTelefone(matTelefone),
            data_inicio: dataIso,
            tipo_modalidade: matModalidade,
            tipo_aula: matTipoAula,
            plano_frequencia: matFrequencia,
            valor_mensalidade: valorNum,
            dia_vencimento: vencDia,
            ativo: 1,
          },
        },
        idToken
      );
      setMatAluno('');
      setMatTelefone('');
      setMatMensalidade('R$ 300,00');
      setFeedback(`Matrícula de "${matAluno.trim()}" salva e sincronizada.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const cadastrarAnalisando = async () => {
    if (!anaNome.trim()) {
      setFeedback('Informe o nome do analisando.');
      return;
    }
    const emailLimpo = anaEmail.trim().toLowerCase();
    if (emailLimpo && !isEmailValido(emailLimpo)) {
      setFeedback('Informe um e-mail válido para o analisando (ex.: nome@dominio.com).');
      return;
    }
    const valorNum = parseMoeda(anaValor);
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'psicanalise',
        {
          id: `paciente_psicanalise_${Date.now()}`,
          tipo: 'paciente_psicanalise',
          aba: 'analisandos',
          cliente: anaNome.trim(),
          valor: valorNum,
          status: 'Ativo',
          observacao: anaNotas.trim(),
          extra: {
            nome: anaNome.trim(),
            telefone: formatTelefone(anaTelefone),
            email: emailLimpo,
            valor_sessao: valorNum,
            frequencia: anaFrequencia,
            observacoes_clinicas: anaNotas.trim(),
          },
        },
        idToken
      );
      setAnaNome('');
      setAnaTelefone('');
      setAnaEmail('');
      setAnaNotas('');
      setFeedback(`Analisando "${anaNome.trim()}" salvo e sincronizado.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const registrarGastoClinico = async () => {
    if (!gastoDesc.trim()) {
      setFeedback('Informe a descrição do gasto.');
      return;
    }
    const dataIso = dataBRparaISO(gastoData);
    const valorNum = parseMoeda(gastoValor);
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'psicanalise',
        {
          id: `gasto_${Date.now()}`,
          tipo: 'gasto',
          aba: 'gastos',
          servico: gastoDesc.trim(),
          data: dataIso,
          valor: valorNum,
          status: 'Saída',
          extra: {
            descricao: gastoDesc.trim(),
            categoria: gastoCategoria,
            data_gasto: dataIso,
          },
        },
        idToken
      );
      setGastoDesc('');
      setGastoValor('R$ 0,00');
      setFeedback('Gasto clínico salvo e sincronizado.');
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const conectarConta = async () => {
    if (!instituicao.trim()) {
      setFeedback('Informe a instituição financeira.');
      return;
    }
    const finalLimpo = finalConta.replace(/\D/g, '').slice(0, 4) || '0000';
    const saldoNum = parseMoeda(saldoInicial);
    const limiteNum = parseMoeda(limiteCartao);
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'pessoal',
        {
          id: `conta_bancaria_${Date.now()}`,
          tipo: 'conta_bancaria',
          aba: 'conexoes',
          cliente: instituicao.trim(),
          pet: tipoConta,
          valor: saldoNum,
          status: 'Conectado (Local)',
          extra: {
            instituicao: instituicao.trim(),
            tipo_conta: tipoConta,
            ultimos_digitos: finalLimpo,
            limite_cartao: limiteNum,
            saldo_atual: saldoNum,
            status_conexao: 'Conectado (Local)',
          },
        },
        idToken
      );
      setInstituicao('');
      setFinalConta('');
      setLimiteCartao('R$ 0,00');
      setSaldoInicial('R$ 0,00');
      setFeedback(`Conta "${instituicao.trim()}" salva e sincronizada.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const salvarGastoMensal = async () => {
    if (!mensalDesc.trim()) {
      setFeedback('Informe o nome do gasto mensal (ex: Aluguel, Água, Luz, Comida).');
      return;
    }
    const valorNum = parseMoeda(mensalValor);
    if (valorNum <= 0) {
      setFeedback('Informe um valor mensal maior que zero.');
      return;
    }
    const dia = Math.max(1, Math.min(31, Number(mensalDia) || 10));
    const comp = /^\d{4}-\d{2}$/.test(compFiltro.trim()) ? compFiltro.trim() : mesPadrao;
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'pessoal',
        {
          id: `gasto_mensal_pessoal_${Date.now()}`,
          tipo: 'gasto_mensal_pessoal',
          aba: 'gastos_mensais',
          servico: mensalDesc.trim(),
          data: `${comp}-${String(dia).padStart(2, '0')}`,
          valor: valorNum,
          pagamento: mensalFormaPgto,
          pgto: mensalFormaPgto,
          status: mensalStatusInicial,
          extra: {
            descricao: mensalDesc.trim(),
            categoria: mensalCategoria,
            valor_previsto: valorNum,
            dia_vencimento: dia,
            competencia: comp,
            status: mensalStatusInicial,
            forma_pagamento: mensalFormaPgto,
          },
        },
        idToken
      );
      setMensalDesc('');
      setMensalValor('R$ 0,00');
      setFeedback(`Gasto mensal "${mensalDesc.trim()}" salvo e sincronizado.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const alterarStatusGastoMensal = async (novoStatus: 'Pago' | 'Pendente') => {
    const sel = gastosMensaisDoMes.find((g) => g.id === mensalSelId);
    if (!sel) return;
    setSalvando(true);
    try {
      await salvarSyncItem(
        uid,
        'pessoal',
        {
          id: sel.id,
          itemIdOriginal: sel.itemIdOriginal,
          tipo: 'gasto_mensal_pessoal',
          aba: 'gastos_mensais',
          servico: sel.descricao,
          data: `${sel.competencia}-${String(sel.diaVencimento).padStart(2, '0')}`,
          valor: sel.valor,
          pagamento: sel.formaPagamento,
          pgto: sel.formaPagamento,
          status: novoStatus,
          extra: {
            descricao: sel.descricao,
            categoria: sel.categoria,
            valor_previsto: sel.valor,
            dia_vencimento: sel.diaVencimento,
            competencia: sel.competencia,
            status: novoStatus,
            forma_pagamento: sel.formaPagamento,
          },
        },
        idToken
      );
      setFeedback(`"${sel.descricao}" marcado como ${novoStatus} e sincronizado.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const copiarGastosMesAnterior = async () => {
    const comp = /^\d{4}-\d{2}$/.test(compFiltro.trim()) ? compFiltro.trim() : mesPadrao;
    const [anoStr, mesStr] = comp.split('-');
    const ano = Number(anoStr);
    const mes = Number(mesStr);
    const anoAnt = mes === 1 ? ano - 1 : ano;
    const mesAnt = mes === 1 ? 12 : mes - 1;
    const compAnt = `${String(anoAnt).padStart(4, '0')}-${String(mesAnt).padStart(2, '0')}`;

    const anteriores = gastosMensaisTodos.filter((g) => g.competencia === compAnt);
    if (anteriores.length === 0) {
      setFeedback(`Nenhum gasto mensal encontrado em ${compAnt} para copiar.`);
      return;
    }
    const existentes = new Set(gastosMensaisDoMes.map((g) => g.descricao.trim().toLowerCase()));
    setSalvando(true);
    try {
      let copiados = 0;
      for (const g of anteriores) {
        if (existentes.has(g.descricao.trim().toLowerCase())) continue;
        await salvarSyncItem(
          uid,
          'pessoal',
          {
            id: `gasto_mensal_pessoal_${Date.now()}_${copiados}`,
            tipo: 'gasto_mensal_pessoal',
            aba: 'gastos_mensais',
            servico: g.descricao,
            data: `${comp}-${String(g.diaVencimento).padStart(2, '0')}`,
            valor: g.valor,
            pagamento: g.formaPagamento,
            pgto: g.formaPagamento,
            status: 'Pendente',
            extra: {
              descricao: g.descricao,
              categoria: g.categoria,
              valor_previsto: g.valor,
              dia_vencimento: g.diaVencimento,
              competencia: comp,
              status: 'Pendente',
              forma_pagamento: g.formaPagamento,
            },
          },
          idToken
        );
        copiados += 1;
      }
      setFeedback(`${copiados} gasto(s) copiado(s) de ${compAnt} para ${comp}.`);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  const excluirRegistro = async (tipo: string, id: string | null, msg: string) => {
    if (!id) return;
    setSalvando(true);
    try {
      await excluirSyncItem(uid, modulo, tipo, id, idToken);
      setFeedback(msg);
      await onDadosAlterados();
    } finally {
      setSalvando(false);
    }
  };

  return (
    <View style={styles.wrapper}>
      {feedback ? (
        <View style={styles.feedbackBox}>
          <Text style={styles.feedbackTexto}>
            {feedback} {isDemo ? '(salvo localmente na demo)' : ''}
          </Text>
        </View>
      ) : null}

      {modulo === 'pilates' && submenu === 'mensalidades' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Pagamento Mensal — Pilates</Text>
          <View style={styles.actionsRow}>
            <TouchableOpacity
              style={styles.btnNeutro}
              disabled={salvando}
              onPress={gerarMensalidadesMes}
            >
              <Text style={styles.btnNeutroTexto}>
                Gerar Mensalidades do Mês Atual para Todos Ativos
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.btnVerde, !mensalidadeSelId && styles.disabled]}
              disabled={!mensalidadeSelId || salvando}
              onPress={confirmarPagamentoMensal}
            >
              <Text style={styles.btnBrancoTexto}>
                Confirmar Pagamento Mensal Selecionado
              </Text>
            </TouchableOpacity>
          </View>

          {mensalidades.length === 0 ? (
            <Text style={styles.linhaSub}>Nenhuma mensalidade encontrada.</Text>
          ) : (
            mensalidades.map((m) => {
              const sel = m.id === mensalidadeSelId;
              return (
                <TouchableOpacity
                  key={m.id}
                  style={[styles.linha, sel && styles.linhaSel]}
                  onPress={() => setMensalidadeSelId(m.id)}
                >
                  <View style={{ flex: 1 }}>
                    <Text style={styles.linhaTitulo}>
                      {m.aluno} • {m.modalidade}
                    </Text>
                    <Text style={styles.linhaSub}>
                      Comp.: {m.competencia} • Venc.: {m.vencimento} •{' '}
                      {m.formaPgto || 'Sem pgto'}
                    </Text>
                  </View>
                  <View style={{ alignItems: 'flex-end' }}>
                    <Text style={styles.linhaValor}>{formatBRL(m.valor)}</Text>
                    <Text
                      style={[
                        styles.linhaStatus,
                        { color: m.status === 'Pago' ? '#2E7D32' : '#BA3C2A' },
                      ]}
                    >
                      {m.status}
                    </Text>
                  </View>
                </TouchableOpacity>
              );
            })
          )}
        </View>
      )}

      {modulo === 'pilates' && submenu === 'matriculas' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Matrículas & Modalidades</Text>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Nova Matrícula de Pilates</Text>
            <TextInput
              style={styles.input}
              placeholder="Nome completo do aluno"
              value={matAluno}
              onChangeText={setMatAluno}
            />
            <TextInput
              style={styles.input}
              placeholder="(00) 00000-0000"
              value={matTelefone}
              onChangeText={(text) => setMatTelefone(formatTelefone(text))}
              keyboardType="phone-pad"
            />
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                value={matDataInicio}
                onChangeText={(text) => setMatDataInicio(formatDataBR(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                value={matMensalidade}
                onChangeText={(text) => setMatMensalidade(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 80 }]}
                value={matVencDia}
                onChangeText={(text) => setMatVencDia(formatDiaVencimento(text))}
                keyboardType="numeric"
              />
            </View>
            <View style={styles.chips}>
              {['Pilates Clássico', 'Condicionamento'].map((mod) => (
                <TouchableOpacity
                  key={mod}
                  style={[styles.chip, matModalidade === mod && styles.chipAtivo]}
                  onPress={() => setMatModalidade(mod)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      matModalidade === mod && styles.chipTextoAtivo,
                    ]}
                  >
                    {mod}
                  </Text>
                </TouchableOpacity>
              ))}
              {['Aparelho', 'Solo'].map((tipo) => (
                <TouchableOpacity
                  key={tipo}
                  style={[styles.chip, matTipoAula === tipo && styles.chipAtivo]}
                  onPress={() => setMatTipoAula(tipo)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      matTipoAula === tipo && styles.chipTextoAtivo,
                    ]}
                  >
                    {tipo}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
            <View style={styles.chips}>
              {['1x na semana', '2x na semana', '3x na semana'].map((freq) => (
                <TouchableOpacity
                  key={freq}
                  style={[styles.chip, matFrequencia === freq && styles.chipAtivo]}
                  onPress={() => setMatFrequencia(freq)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      matFrequencia === freq && styles.chipTextoAtivo,
                    ]}
                  >
                    {freq}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
            <TouchableOpacity
              style={[styles.btnPrimario, salvando && styles.disabled]}
              disabled={salvando}
              onPress={concluirMatricula}
            >
              <Text style={styles.btnPrimarioTexto}>Concluir Matrícula</Text>
            </TouchableOpacity>
          </View>

          {matriculas.map((m) => {
            const sel = m.id === matriculaSelId;
            return (
              <TouchableOpacity
                key={m.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setMatriculaSelId(m.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{m.aluno}</Text>
                  <Text style={styles.linhaSub}>
                    {m.modalidade} • {m.tipoAula} • {m.frequencia} • Venc. dia {m.vencDia}
                  </Text>
                </View>
                <Text style={styles.linhaValor}>{formatBRL(m.mensalidade)}</Text>
              </TouchableOpacity>
            );
          })}

          <TouchableOpacity
            style={[styles.btnPerigo, !matriculaSelId && styles.disabled]}
            disabled={!matriculaSelId || salvando}
            onPress={() => {
              const id = matriculaSelId;
              setMatriculaSelId(null);
              void excluirRegistro('aluno_pilates', id, 'Matrícula excluída e sincronizada.');
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Matrícula</Text>
          </TouchableOpacity>
        </View>
      )}

      {modulo === 'psicanalise' && submenu === 'analisandos' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Analisandos / Pacientes</Text>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Novo Analisando</Text>
            <TextInput
              style={styles.input}
              placeholder="Nome completo"
              value={anaNome}
              onChangeText={setAnaNome}
            />
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                placeholder="(00) 00000-0000"
                value={anaTelefone}
                onChangeText={(text) => setAnaTelefone(formatTelefone(text))}
                keyboardType="phone-pad"
                maxLength={15}
              />
              <TextInput
                style={[styles.input, { flex: 1 }]}
                placeholder="email@exemplo.com"
                value={anaEmail}
                onChangeText={(text) => setAnaEmail(sanitizeEmail(text))}
                keyboardType="email-address"
                autoCapitalize="none"
              />
            </View>
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { width: 130 }]}
                value={anaValor}
                onChangeText={(text) => setAnaValor(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              {['Semanal', 'Quinzenal'].map((freq) => (
                <TouchableOpacity
                  key={freq}
                  style={[styles.chip, anaFrequencia === freq && styles.chipAtivo]}
                  onPress={() => setAnaFrequencia(freq)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      anaFrequencia === freq && styles.chipTextoAtivo,
                    ]}
                  >
                    {freq}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
            <TextInput
              style={styles.input}
              placeholder="Observações iniciais"
              value={anaNotas}
              onChangeText={setAnaNotas}
            />
            <TouchableOpacity
              style={[styles.btnPrimario, salvando && styles.disabled]}
              disabled={salvando}
              onPress={cadastrarAnalisando}
            >
              <Text style={styles.btnPrimarioTexto}>Cadastrar Analisando</Text>
            </TouchableOpacity>
          </View>

          {analisandos.map((a) => {
            const sel = a.id === analisandoSelId;
            return (
              <TouchableOpacity
                key={a.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setAnalisandoSelId(a.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{a.nome}</Text>
                  <Text style={styles.linhaSub}>
                    {a.frequencia} • {a.telefone || 'Sem tel.'} • {a.email || 'Sem e-mail'}
                  </Text>
                </View>
                <Text style={styles.linhaValor}>{formatBRL(a.valorSessao)}</Text>
              </TouchableOpacity>
            );
          })}

          <TouchableOpacity
            style={[styles.btnPerigo, !analisandoSelId && styles.disabled]}
            disabled={!analisandoSelId || salvando}
            onPress={() => {
              const id = analisandoSelId;
              setAnalisandoSelId(null);
              void excluirRegistro(
                'paciente_psicanalise',
                id,
                'Analisando excluído e sincronizado.'
              );
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Analisando</Text>
          </TouchableOpacity>
        </View>
      )}

      {modulo === 'psicanalise' && submenu === 'gastos' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Financeiro & Gastos</Text>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Registrar Gasto Clínico</Text>
            <TextInput
              style={styles.input}
              placeholder="Ex: Aluguel sala, Supervisão"
              value={gastoDesc}
              onChangeText={setGastoDesc}
            />
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                value={gastoCategoria}
                onChangeText={setGastoCategoria}
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                value={gastoValor}
                onChangeText={(text) => setGastoValor(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                value={gastoData}
                onChangeText={(text) => setGastoData(formatDataBR(text))}
                keyboardType="numeric"
              />
            </View>
            <TouchableOpacity
              style={[styles.btnPrimario, salvando && styles.disabled]}
              disabled={salvando}
              onPress={registrarGastoClinico}
            >
              <Text style={styles.btnPrimarioTexto}>Registrar Gasto</Text>
            </TouchableOpacity>
          </View>

          {gastos.map((g) => {
            const sel = g.id === gastoSelId;
            return (
              <TouchableOpacity
                key={g.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setGastoSelId(g.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{g.descricao}</Text>
                  <Text style={styles.linhaSub}>
                    {g.categoria} • {g.data}
                  </Text>
                </View>
                <Text style={[styles.linhaValor, { color: '#BA3C2A' }]}>
                  {formatBRL(g.valor)}
                </Text>
              </TouchableOpacity>
            );
          })}

          <TouchableOpacity
            style={[styles.btnPerigo, !gastoSelId && styles.disabled]}
            disabled={!gastoSelId || salvando}
            onPress={() => {
              const id = gastoSelId;
              setGastoSelId(null);
              void excluirRegistro('gasto', id, 'Gasto excluído e sincronizado.');
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Gasto</Text>
          </TouchableOpacity>
        </View>
      )}

      {modulo === 'pessoal' && submenu === 'gastos_mensais' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>📅 Gastos Mensais Fixos (Aluguel, Água, Luz, Comida)</Text>

          <View style={styles.inline}>
            <Text style={styles.subtituloForm}>Mês (AAAA-MM):</Text>
            <TextInput
              style={[styles.input, { width: 115 }]}
              value={compFiltro}
              onChangeText={setCompFiltro}
              placeholder="2027-01"
            />
            <TouchableOpacity
              style={[styles.btnNeutro, { flex: 0, minWidth: 160 }]}
              disabled={salvando}
              onPress={copiarGastosMesAnterior}
            >
              <Text style={styles.btnNeutroTexto}>📋 Copiar Mês Anterior</Text>
            </TouchableOpacity>
          </View>

          <View
            style={[
              styles.balancoBox,
              resumoOrcamentoMensal.balanco >= 0
                ? styles.balancoPositivo
                : styles.balancoNegativo,
            ]}
          >
            <Text style={styles.balancoTitulo}>
              {resumoOrcamentoMensal.balanco >= 0
                ? `✅ SOBRA ${formatBRL(resumoOrcamentoMensal.balanco)} no mês ${resumoOrcamentoMensal.comp}`
                : `⚠️ FALTA ${formatBRL(Math.abs(resumoOrcamentoMensal.balanco))} no mês ${resumoOrcamentoMensal.comp}`}
            </Text>
            <Text style={styles.balancoDetalhe}>
              🟢 Entra: {formatBRL(resumoOrcamentoMensal.totalEntra)}  •  🏠 Fixos:{' '}
              {formatBRL(resumoOrcamentoMensal.totalFixos)} (Pago:{' '}
              {formatBRL(resumoOrcamentoMensal.fixosPagos)} | Pendente:{' '}
              {formatBRL(resumoOrcamentoMensal.fixosPendentes)})  •  💳 Outras Saídas:{' '}
              {formatBRL(resumoOrcamentoMensal.outrasSaidas)}  •  🔴 Total Sai:{' '}
              {formatBRL(resumoOrcamentoMensal.totalSai)}
            </Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Adicionar Gasto Mensal (Atalhos Rápidos)</Text>
            <View style={styles.chips}>
              {ATALHOS_GASTO_MENSAL.map((at) => (
                <TouchableOpacity
                  key={at.nome}
                  style={[
                    styles.chip,
                    mensalDesc === at.nome && styles.chipAtivo,
                  ]}
                  onPress={() => {
                    setMensalDesc(at.nome);
                    setMensalCategoria(at.categoria);
                  }}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      mensalDesc === at.nome && styles.chipTextoAtivo,
                    ]}
                  >
                    {at.nome}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <TextInput
              style={styles.input}
              placeholder="Ex: Aluguel, Água, Luz, Comida, Internet..."
              value={mensalDesc}
              onChangeText={setMensalDesc}
            />

            <View style={styles.chips}>
              {CATEGORIAS_GASTO_MENSAL.map((cat) => (
                <TouchableOpacity
                  key={cat}
                  style={[styles.chip, mensalCategoria === cat && styles.chipAtivo]}
                  onPress={() => setMensalCategoria(cat)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      mensalCategoria === cat && styles.chipTextoAtivo,
                    ]}
                  >
                    {cat}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1, minWidth: 120 }]}
                placeholder="Valor mensal"
                value={mensalValor}
                onChangeText={(text) => setMensalValor(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 95 }]}
                placeholder="Dia venc."
                value={mensalDia}
                onChangeText={(text) => setMensalDia(formatDiaVencimento(text))}
                keyboardType="numeric"
              />
            </View>

            <View style={styles.chips}>
              {FORMAS_PGTO_MENSAL.map((fp) => (
                <TouchableOpacity
                  key={fp}
                  style={[styles.chip, mensalFormaPgto === fp && styles.chipAtivo]}
                  onPress={() => setMensalFormaPgto(fp)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      mensalFormaPgto === fp && styles.chipTextoAtivo,
                    ]}
                  >
                    {fp}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <View style={styles.chips}>
              {(['Pendente', 'Pago'] as const).map((st) => (
                <TouchableOpacity
                  key={st}
                  style={[styles.chip, mensalStatusInicial === st && styles.chipAtivo]}
                  onPress={() => setMensalStatusInicial(st)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      mensalStatusInicial === st && styles.chipTextoAtivo,
                    ]}
                  >
                    {st}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <TouchableOpacity
              style={[styles.btnPrimario, salvando && styles.disabled]}
              disabled={salvando}
              onPress={salvarGastoMensal}
            >
              <Text style={styles.btnPrimarioTexto}>+ Adicionar Gasto Mensal</Text>
            </TouchableOpacity>
          </View>

          {gastosMensaisDoMes.length === 0 ? (
            <Text style={styles.linhaSub}>
              Nenhum gasto mensal cadastrado para {resumoOrcamentoMensal.comp}. Adicione Aluguel, Água, Luz ou Comida acima.
            </Text>
          ) : (
            gastosMensaisDoMes.map((g) => {
              const sel = g.id === mensalSelId;
              return (
                <TouchableOpacity
                  key={g.id}
                  style={[styles.linha, sel && styles.linhaSel]}
                  onPress={() => setMensalSelId(g.id)}
                >
                  <View style={{ flex: 1 }}>
                    <Text style={styles.linhaTitulo}>
                      {sel ? '▸ ' : ''}
                      {g.descricao}
                    </Text>
                    <Text style={styles.linhaSub}>
                      {g.categoria} • Venc. dia {String(g.diaVencimento).padStart(2, '0')} • {g.formaPagamento}
                    </Text>
                  </View>
                  <View style={{ alignItems: 'flex-end' }}>
                    <Text style={[styles.linhaValor, { color: '#BA3C2A' }]}>
                      {formatBRL(g.valor)}
                    </Text>
                    <Text
                      style={[
                        styles.linhaStatus,
                        { color: g.status === 'Pago' ? '#059669' : '#D97706' },
                      ]}
                    >
                      {g.status}
                    </Text>
                  </View>
                </TouchableOpacity>
              );
            })
          )}

          <View style={styles.actionsRow}>
            <TouchableOpacity
              style={[styles.btnVerde, !mensalSelId && styles.disabled]}
              disabled={!mensalSelId || salvando}
              onPress={() => alterarStatusGastoMensal('Pago')}
            >
              <Text style={styles.btnBrancoTexto}>✓ Marcar como Pago</Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.btnNeutro, !mensalSelId && styles.disabled]}
              disabled={!mensalSelId || salvando}
              onPress={() => alterarStatusGastoMensal('Pendente')}
            >
              <Text style={styles.btnNeutroTexto}>⏳ Marcar Pendente</Text>
            </TouchableOpacity>
          </View>

          <TouchableOpacity
            style={[styles.btnPerigo, !mensalSelId && styles.disabled]}
            disabled={!mensalSelId || salvando}
            onPress={() => {
              const id = mensalSelId;
              setMensalSelId(null);
              void excluirRegistro(
                'gasto_mensal_pessoal',
                id,
                'Gasto mensal excluído e sincronizado.'
              );
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Gasto Mensal Selecionado</Text>
          </TouchableOpacity>
        </View>
      )}

      {modulo === 'pessoal' && submenu === 'conexoes' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Conexões Bancárias & Cartões</Text>
          <View style={styles.segurancaBox}>
            <Text style={styles.segurancaTexto}>
              Segurança Bancária: credenciais e tokens ficam apenas no dispositivo local e nunca são enviados para a nuvem.
            </Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Adicionar Conta / Cartão</Text>
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                placeholder="Ex: Nubank, Itaú, Inter"
                value={instituicao}
                onChangeText={setInstituicao}
              />
              <TextInput
                style={[styles.input, { width: 100 }]}
                placeholder="Final"
                value={finalConta}
                onChangeText={(text) => setFinalConta(formatInteiro(text, 4))}
                keyboardType="numeric"
              />
            </View>
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                value={tipoConta}
                onChangeText={setTipoConta}
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                placeholder="Limite"
                value={limiteCartao}
                onChangeText={(text) => setLimiteCartao(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                placeholder="Saldo"
                value={saldoInicial}
                onChangeText={(text) => setSaldoInicial(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
            </View>
            <TouchableOpacity
              style={[styles.btnPrimario, salvando && styles.disabled]}
              disabled={salvando}
              onPress={conectarConta}
            >
              <Text style={styles.btnPrimarioTexto}>Conectar Conta</Text>
            </TouchableOpacity>
          </View>

          {contas.map((c) => {
            const sel = c.id === contaSelId;
            return (
              <TouchableOpacity
                key={c.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setContaSelId(c.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>
                    {c.instituicao} • Final {c.finalConta}
                  </Text>
                  <Text style={styles.linhaSub}>
                    {c.tipo} • Limite: {formatBRL(c.limiteCartao)} • {c.status}
                  </Text>
                </View>
                <Text style={styles.linhaValor}>{formatBRL(c.saldoAtual)}</Text>
              </TouchableOpacity>
            );
          })}

          <TouchableOpacity
            style={[styles.btnPerigo, !contaSelId && styles.disabled]}
            disabled={!contaSelId || salvando}
            onPress={() => {
              const id = contaSelId;
              setContaSelId(null);
              void excluirRegistro('conta_bancaria', id, 'Conta removida e sincronizada.');
            }}
          >
            <Text style={styles.btnBrancoTexto}>Remover Conta Selecionada</Text>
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
  subtituloForm: { fontSize: 13, fontWeight: '700', color: '#0F172A', marginBottom: 4 },
  form: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 10,
    padding: 12,
    gap: 8,
  },
  inline: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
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
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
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
  actionsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  btnNeutro: {
    flex: 1,
    minWidth: 180,
    backgroundColor: '#E2E8F0',
    borderRadius: 8,
    paddingVertical: 10,
    paddingHorizontal: 12,
    alignItems: 'center',
  },
  btnNeutroTexto: { color: '#0F172A', fontWeight: '700', fontSize: 12, textAlign: 'center' },
  btnVerde: {
    flex: 1,
    minWidth: 180,
    backgroundColor: '#059669',
    borderRadius: 8,
    paddingVertical: 10,
    paddingHorizontal: 12,
    alignItems: 'center',
  },
  btnPrimario: {
    backgroundColor: '#0D9488',
    borderRadius: 8,
    paddingVertical: 11,
    alignItems: 'center',
    marginTop: 4,
  },
  btnPrimarioTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 13 },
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
  linhaSel: { borderColor: '#0D9488', backgroundColor: '#F0FDFA' },
  linhaTitulo: { fontSize: 13, fontWeight: '700', color: '#0F172A' },
  linhaSub: { fontSize: 12, color: '#64748B', marginTop: 2 },
  linhaValor: { fontSize: 13, fontWeight: '700', color: '#059669' },
  linhaStatus: { fontSize: 12, fontWeight: '700' },
  segurancaBox: {
    backgroundColor: '#CCFBF1',
    borderWidth: 1,
    borderColor: '#0D9488',
    borderRadius: 8,
    padding: 10,
  },
  segurancaTexto: { fontSize: 12, color: '#115E59', fontWeight: '600' },
  balancoBox: {
    borderWidth: 1,
    borderRadius: 10,
    padding: 12,
    gap: 4,
  },
  balancoPositivo: {
    backgroundColor: '#ECFDF5',
    borderColor: '#10B981',
  },
  balancoNegativo: {
    backgroundColor: '#FEF2F2',
    borderColor: '#EF4444',
  },
  balancoTitulo: {
    fontSize: 15,
    fontWeight: '800',
    color: '#0F172A',
  },
  balancoDetalhe: {
    fontSize: 12,
    color: '#334155',
    lineHeight: 18,
  },
});
