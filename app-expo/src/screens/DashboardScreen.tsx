import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Alert,
  Image,
  Linking,
  Modal,
  Platform,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
  useWindowDimensions,
} from 'react-native';

const LOGO_APP = require('../../assets/logo.png');
import { ModulosOperacionaisView } from '../components/ModulosOperacionaisView';
import { PerfilModal } from '../components/PerfilModal';
import { PetShopModulosView } from '../components/PetShopModulosView';
import { MODULOS_ORDER } from '../mocks/demoData';
import {
  carregarDadosModulo,
  resetarDadosDemo,
  sincronizarAgoraLocal,
} from '../services/dashboardService';
import {
  InfoBancoLocal,
  inicializarBancoLocal,
  reconectarPastaSalva,
  selecionarPastaBancoLocal,
} from '../services/localDatabaseService';
import { excluirSyncItem, salvarSyncItem } from '../services/syncItemsService';
import { buscarPerfilLicencaUsuario } from '../services/userProfileService';
import {
  DadosModulo,
  ModuloId,
  SUBMENUS_POR_MODULO,
  SubmenuModulo,
  SyncItem,
} from '../types/modulos';

type AtividadeItem = NonNullable<DadosModulo['atividadesRecentes']>[number];

const COR_DESTAQUE: Record<string, string> = {
  verde: '#059669',
  azul: '#2563EB',
  ambar: '#D97706',
  neutro: '#0F172A',
};

const FORMAS_PAGAMENTO = ['Dinheiro', 'Cartão', 'Pix'] as const;
const TIPOS_AULA_PILATES = ['Aparelho', 'Solo', 'Reformer', 'Mat Pilates'] as const;
const FREQUENCIAS_PILATES = ['Presente', 'Falta', 'Falta Justificada'] as const;
const MODALIDADES_PSIC = ['Presencial', 'Online'] as const;
const STATUS_PGTO_PSIC = ['Pendente', 'Pago', 'Verificado'] as const;
const BANCOS_PESSOAIS = ['Inter (2996)', 'Nubank', 'Itaú', 'Caixa', 'Bradesco'] as const;
const TIPOS_MOVIMENTO = ['Saída', 'Entrada'] as const;
const MEIOS_MOVIMENTO = [
  'Cartão de Crédito',
  'Pix',
  'Débito',
  'Dinheiro',
  'Transferência',
] as const;
const CATEGORIAS_MOVIMENTO = [
  'Alimentação',
  'Transporte',
  'Moradia',
  'Saúde',
  'Trabalho',
  'Venda',
  'Lazer',
  'Outros',
] as const;

interface DashboardScreenProps {
  usuarioEmail?: string;
  uid?: string;
  codigoUsuario?: string;
  idToken?: string;
  moduloInicial?: ModuloId;
  modulosHabilitados?: ModuloId[];
  plano?: 'simples' | 'multi';
  maxSistemas?: number;
  onLogout?: () => void;
  onSalvarCodigoUsuario?: (novoCodigo: string) => void;
}

function parseValorNumero(valor?: string | number): number {
  if (typeof valor === 'number') return Number.isFinite(valor) ? Math.abs(valor) : 0;
  const limpo = String(valor || '0')
    .replace(/[^0-9,.-]/g, '')
    .replace(',', '.');
  const num = Number(limpo);
  return Number.isFinite(num) ? Math.abs(num) : 0;
}

function hojeISO(): string {
  return new Date().toISOString().slice(0, 10);
}

function hojeBR(): string {
  const d = new Date();
  const dd = String(d.getDate()).padStart(2, '0');
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  return `${dd}/${mm}/${d.getFullYear()}`;
}

function normalizarDataChave(texto?: string): string {
  if (!texto) return hojeISO();
  const isoMatch = texto.match(/\d{4}-\d{2}-\d{2}/);
  if (isoMatch) return isoMatch[0];
  const brMatch = texto.match(/(\d{2})\/(\d{2})\/(\d{4})/);
  if (brMatch) return `${brMatch[3]}-${brMatch[2]}-${brMatch[1]}`;
  return hojeISO();
}

export function DashboardScreen({
  usuarioEmail = 'usuario@local',
  uid = 'default',
  codigoUsuario = '',
  idToken,
  moduloInicial,
  modulosHabilitados: modulosHabilitadosProp,
  plano: planoProp = 'simples',
  maxSistemas: maxSistemasProp = 1,
  onLogout,
  onSalvarCodigoUsuario,
}: DashboardScreenProps) {
  const isDemo = uid === 'demo' || uid === 'default';

  const [licencaModulos, setLicencaModulos] = useState<ModuloId[]>(() => {
    if (isDemo) return [...MODULOS_ORDER];
    if (modulosHabilitadosProp && modulosHabilitadosProp.length > 0) {
      return MODULOS_ORDER.filter((m) => modulosHabilitadosProp.includes(m));
    }
    return [moduloInicial || 'petshop'];
  });
  const [planoConta, setPlanoConta] = useState<'simples' | 'multi'>(
    isDemo ? 'multi' : planoProp
  );
  const [maxSistemasConta, setMaxSistemasConta] = useState<number>(
    isDemo ? 4 : maxSistemasProp
  );

  const modulosVisiveis = useMemo<ModuloId[]>(() => {
    if (isDemo) return [...MODULOS_ORDER];
    return licencaModulos.length > 0 ? licencaModulos : [moduloInicial || 'petshop'];
  }, [isDemo, licencaModulos, moduloInicial]);

  const primeiroModulo =
    moduloInicial && modulosVisiveis.includes(moduloInicial)
      ? moduloInicial
      : modulosVisiveis[0];

  const [moduloAtivo, setModuloAtivo] = useState<ModuloId>(primeiroModulo);
  const [submenuAtivo, setSubmenuAtivo] = useState<SubmenuModulo>(
    SUBMENUS_POR_MODULO[primeiroModulo][0].id
  );
  const [codigoSync, setCodigoSync] = useState<string>(codigoUsuario);
  const [perfilAberto, setPerfilAberto] = useState<boolean>(false);
  const [dados, setDados] = useState<DadosModulo | null>(null);
  const [carregando, setCarregando] = useState<boolean>(false);
  const [erroCarga, setErroCarga] = useState<string | null>(null);
  const [statusBackend, setStatusBackend] = useState<
    'conectado' | 'sem_conexao' | 'verificando'
  >('sem_conexao');
  const [infoBancoLocal, setInfoBancoLocal] = useState<InfoBancoLocal | null>(null);

  const [itemSelecionadoId, setItemSelecionadoId] = useState<string | null>(null);
  const [feedbackAcao, setFeedbackAcao] = useState<string | null>(null);

  const [modalPgtoAberto, setModalPgtoAberto] = useState<boolean>(false);
  const [formaPgtoEscolhida, setFormaPgtoEscolhida] = useState<string>('Pix');

  const [pilatesAluno, setPilatesAluno] = useState<string>('Fernanda Lima');
  const [pilatesData, setPilatesData] = useState<string>(hojeBR());
  const [pilatesHora, setPilatesHora] = useState<string>('08:00');
  const [pilatesTipoAula, setPilatesTipoAula] = useState<string>('Aparelho');
  const [pilatesFrequencia, setPilatesFrequencia] = useState<string>('Presente');
  const [pilatesReposicao, setPilatesReposicao] = useState<boolean>(false);
  const [pilatesObs, setPilatesObs] = useState<string>('');

  const [modalReposicaoAberto, setModalReposicaoAberto] = useState<boolean>(false);
  const [dataReposicaoISO, setDataReposicaoISO] = useState<string>(hojeISO());

  const [psicAnalisando, setPsicAnalisando] = useState<string>('Mariana Costa');
  const [psicData, setPsicData] = useState<string>(hojeBR());
  const [psicHora, setPsicHora] = useState<string>('14:00');
  const [psicModalidade, setPsicModalidade] = useState<string>('Presencial');
  const [psicValor, setPsicValor] = useState<string>('150.00');
  const [psicFormaPgto, setPsicFormaPgto] = useState<string>('Pix');
  const [psicStatusPgto, setPsicStatusPgto] = useState<string>('Pendente');
  const [psicComprovante, setPsicComprovante] = useState<string>('');
  const [comprovantesPorId, setComprovantesPorId] = useState<Record<string, string>>({});

  const [modalComprovanteAberto, setModalComprovanteAberto] = useState<boolean>(false);
  const [comprovanteDraft, setComprovanteDraft] = useState<string>('');

  const [pessoalBanco, setPessoalBanco] = useState<string>('Nubank');
  const [pessoalTipo, setPessoalTipo] = useState<string>('Saída');
  const [pessoalMeio, setPessoalMeio] = useState<string>('Cartão de Crédito');
  const [pessoalCategoria, setPessoalCategoria] = useState<string>('Alimentação');
  const [pessoalDescricao, setPessoalDescricao] = useState<string>('');
  const [pessoalValor, setPessoalValor] = useState<string>('0.00');
  const [pessoalData, setPessoalData] = useState<string>(hojeBR());
  const [pessoalParcelas, setPessoalParcelas] = useState<string>('1');

  const [modalCsvAberto, setModalCsvAberto] = useState<boolean>(false);
  const [csvTexto, setCsvTexto] = useState<string>('');

  const syncEmAndamentoRef = useRef<boolean>(false);

  const { width } = useWindowDimensions();
  const isWide = width >= 960;

  useEffect(() => {
    setCodigoSync(codigoUsuario);
  }, [codigoUsuario]);

  useEffect(() => {
    if (isDemo) {
      setLicencaModulos([...MODULOS_ORDER]);
      setPlanoConta('multi');
      setMaxSistemasConta(4);
      return;
    }
    if (modulosHabilitadosProp && modulosHabilitadosProp.length > 0) {
      const filtrados = MODULOS_ORDER.filter((m) => modulosHabilitadosProp.includes(m));
      if (filtrados.length > 0) {
        setLicencaModulos(filtrados);
        setPlanoConta(planoProp);
        setMaxSistemasConta(maxSistemasProp);
      }
    }
    if (!idToken) return;
    let ativo = true;
    void buscarPerfilLicencaUsuario(uid, idToken)
      .then((perfil) => {
        if (!ativo) return;
        const filtrados = MODULOS_ORDER.filter((m) => perfil.modulosHabilitados.includes(m));
        if (filtrados.length > 0) {
          setLicencaModulos(filtrados);
          setPlanoConta(perfil.plano);
          setMaxSistemasConta(perfil.maxSistemas);
        }
      })
      .catch(() => {
      });
    return () => {
      ativo = false;
    };
  }, [isDemo, uid, idToken, modulosHabilitadosProp, planoProp, maxSistemasProp]);

  useEffect(() => {
    if (!modulosVisiveis.includes(moduloAtivo)) {
      const permitido = modulosVisiveis[0];
      setModuloAtivo(permitido);
      setSubmenuAtivo(SUBMENUS_POR_MODULO[permitido][0].id);
      setItemSelecionadoId(null);
    }
  }, [modulosVisiveis, moduloAtivo]);

  const buscarDados = useCallback(
    async (modulo: ModuloId, silencioso = false) => {
      if (syncEmAndamentoRef.current && silencioso) return;
      syncEmAndamentoRef.current = true;
      if (!silencioso) {
        setCarregando(true);
        setErroCarga(null);
        setStatusBackend('verificando');
      }
      try {
        const resultado = await carregarDadosModulo(
          modulo,
          uid,
          codigoSync,
          idToken
        );
        setDados(resultado);
        setStatusBackend(
          resultado.origem === 'desktop_local' || resultado.origem === 'nuvem' || resultado.origem === 'demo'
            ? 'conectado'
            : 'sem_conexao'
        );
        setErroCarga(null);
      } catch (err) {
        if (!silencioso) {
          setStatusBackend('sem_conexao');
          setErroCarga(
            err instanceof Error
              ? err.message
              : 'Não foi possível carregar os dados do módulo.'
          );
        }
      } finally {
        syncEmAndamentoRef.current = false;
        if (!silencioso) {
          setCarregando(false);
        }
      }
    },
    [uid, codigoSync, idToken]
  );

  useEffect(() => {
    let ativo = true;
    (async () => {
      const info = await inicializarBancoLocal(uid);
      if (ativo) {
        setInfoBancoLocal(info);
        await buscarDados(moduloAtivo);
      }
    })();
    return () => {
      ativo = false;
    };
  }, [uid, moduloAtivo, buscarDados]);

  useEffect(() => {
    if (isDemo) return;
    const timer = setInterval(() => {
      void buscarDados(moduloAtivo, true);
    }, 4000);
    return () => clearInterval(timer);
  }, [isDemo, moduloAtivo, buscarDados]);

  const handleSelecionarPastaWeb = async () => {
    const res = await selecionarPastaBancoLocal(uid);
    setInfoBancoLocal(res.info);
    setFeedbackAcao(res.mensagem);
    if (res.ok) {
      await buscarDados(moduloAtivo);
    }
  };

  const handleReconectarPastaWeb = async () => {
    const info = await reconectarPastaSalva(uid);
    setInfoBancoLocal(info);
    setFeedbackAcao(
      info.precisaPermissaoPasta
        ? 'Permissão de acesso à pasta não concedida.'
        : `Pasta local "${info.nomePasta}" reconectada.`
    );
    await buscarDados(moduloAtivo);
  };

  const handleResetarDemo = async () => {
    await resetarDadosDemo();
    setItemSelecionadoId(null);
    setFeedbackAcao('Dados de demonstração restaurados para o estado inicial.');
    await buscarDados(moduloAtivo);
  };

  const handleAtualizarManual = async () => {
    if (!isDemo) {
      await sincronizarAgoraLocal(moduloAtivo);
    }
    await buscarDados(moduloAtivo);
  };

  const handleSelecionarModulo = (modulo: ModuloId) => {
    if (!modulosVisiveis.includes(modulo)) return;
    setModuloAtivo(modulo);
    setSubmenuAtivo(SUBMENUS_POR_MODULO[modulo][0].id);
    setItemSelecionadoId(null);
    setFeedbackAcao(null);
  };

  const handleSalvarCodigo = (novoCodigo: string) => {
    setCodigoSync(novoCodigo);
    onSalvarCodigoUsuario?.(novoCodigo);
  };

  const submenusAtuais = SUBMENUS_POR_MODULO[moduloAtivo];
  const submenuLabelAtual =
    submenusAtuais.find((s) => s.id === submenuAtivo)?.label ?? 'Atividades';

  const atividadesFiltradas = useMemo(() => {
    if (!dados) return [];
    const temAbaDefinida = dados.atividadesRecentes.some((item) => item.aba);
    if (!temAbaDefinida) return dados.atividadesRecentes;
    return dados.atividadesRecentes.filter((item) => item.aba === submenuAtivo);
  }, [dados, submenuAtivo]);

  const itemSelecionado: AtividadeItem | null = useMemo(
    () => atividadesFiltradas.find((i) => i.id === itemSelecionadoId) ?? null,
    [atividadesFiltradas, itemSelecionadoId]
  );

  const syncItemSelecionado: SyncItem | null = useMemo(() => {
    if (!itemSelecionado || !dados?.itens) return null;
    return dados.itens.find((i) => i.id === itemSelecionado.id) ?? null;
  }, [itemSelecionado, dados]);

  useEffect(() => {
    if (!itemSelecionadoId && atividadesFiltradas.length > 0) {
      setItemSelecionadoId(atividadesFiltradas[0].id);
    }
  }, [atividadesFiltradas, itemSelecionadoId]);

  const isPetShopOperacional =
    moduloAtivo === 'petshop' && submenuAtivo !== 'agenda';

  const isModuloOperacional =
    (moduloAtivo === 'pilates' &&
      (submenuAtivo === 'mensalidades' || submenuAtivo === 'matriculas')) ||
    (moduloAtivo === 'psicanalise' &&
      (submenuAtivo === 'analisandos' || submenuAtivo === 'gastos')) ||
    (moduloAtivo === 'pessoal' &&
      (submenuAtivo === 'conexoes' || submenuAtivo === 'gastos_mensais'));

  const isPsicanaliseAgenda =
    moduloAtivo === 'psicanalise' && submenuAtivo !== 'gastos';

  const tipoSyncModulo =
    moduloAtivo === 'pessoal'
      ? 'movimentacao_pessoal'
      : moduloAtivo === 'pilates'
        ? 'presenca_pilates'
        : moduloAtivo === 'psicanalise'
          ? 'sessao_psicanalise'
          : 'atendimento';

  const concluirAtendimentoPetShop = async () => {
    if (!itemSelecionado) return;
    const raw = syncItemSelecionado;
    const valorPositivo = raw?.valor ?? parseValorNumero(itemSelecionado.valor);
    try {
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id: raw?.id ?? itemSelecionado.id,
          itemIdOriginal: raw?.itemIdOriginal,
          tipo: 'atendimento',
          cliente: raw?.cliente ?? itemSelecionado.titulo,
          pet: raw?.pet ?? '',
          servico: raw?.servico ?? itemSelecionado.titulo,
          data: raw?.data || normalizarDataChave(itemSelecionado.subtitulo),
          hora: raw?.hora || '14:00',
          valor: valorPositivo,
          pagamento: raw?.pagamento || raw?.pgto || 'Pix',
          status: 'Concluído',
          aba: 'agenda',
          extra: raw?.extra,
        },
        idToken
      );
      setFeedbackAcao(
        `Atendimento concluído (+R$ ${valorPositivo.toFixed(2)}) e sincronizado.`
      );
      await buscarDados('petshop', true);
    } catch {
      setErroCarga('Não foi possível concluir o atendimento.');
    }
  };

  const salvarPagamentoPetShop = async () => {
    if (!itemSelecionado) return;
    const raw = syncItemSelecionado;
    try {
      await salvarSyncItem(
        uid,
        'petshop',
        {
          id: raw?.id ?? itemSelecionado.id,
          itemIdOriginal: raw?.itemIdOriginal,
          tipo: 'atendimento',
          cliente: raw?.cliente ?? itemSelecionado.titulo,
          pet: raw?.pet ?? '',
          servico: raw?.servico ?? itemSelecionado.titulo,
          data: raw?.data || normalizarDataChave(itemSelecionado.subtitulo),
          hora: raw?.hora || '14:00',
          valor: raw?.valor ?? parseValorNumero(itemSelecionado.valor),
          pagamento: formaPgtoEscolhida,
          pgto: formaPgtoEscolhida,
          status: raw?.status || itemSelecionado.status || 'Agendado',
          aba: 'agenda',
          extra: raw?.extra,
        },
        idToken
      );
      setModalPgtoAberto(false);
      setFeedbackAcao(`Pagamento alterado para ${formaPgtoEscolhida} e sincronizado.`);
      await buscarDados('petshop', true);
    } catch {
      setErroCarga('Não foi possível alterar o pagamento.');
    }
  };

  const registrarChamadaPilates = async () => {
    if (!pilatesAluno.trim()) return;
    const id = `presenca_pilates_${Date.now()}`;
    const dataRef = normalizarDataChave(pilatesData);
    const obsTexto = [
      pilatesReposicao ? 'Reposição' : 'Aula regular',
      pilatesObs.trim(),
    ]
      .filter(Boolean)
      .join(' • ');

    try {
      await salvarSyncItem(
        uid,
        'pilates',
        {
          id,
          tipo: 'presenca_pilates',
          cliente: pilatesAluno.trim(),
          servico: pilatesTipoAula,
          data: dataRef,
          hora: pilatesHora.trim() || '08:00',
          valor: 0,
          status: pilatesFrequencia,
          observacao: obsTexto,
          aba: 'presenca',
          extra: {
            aluno_nome: pilatesAluno.trim(),
            tipo_aula: pilatesTipoAula,
            eh_reposicao: pilatesReposicao ? 1 : 0,
            observacao: obsTexto,
          },
        },
        idToken
      );
      setPilatesObs('');
      setPilatesReposicao(false);
      setFeedbackAcao('Chamada / reposição registrada e sincronizada.');
      await buscarDados('pilates', true);
    } catch {
      setErroCarga('Não foi possível registrar a chamada.');
    }
  };

  const confirmarReposicaoFalta = async () => {
    if (!itemSelecionado || !dataReposicaoISO.trim()) return;
    const raw = syncItemSelecionado;
    const dataRef = normalizarDataChave(dataReposicaoISO);
    const dataFaltaOrig = raw?.data || hojeISO();
    try {
      await salvarSyncItem(
        uid,
        'pilates',
        {
          id: `presenca_pilates_${Date.now()}`,
          tipo: 'presenca_pilates',
          cliente: raw?.cliente ?? itemSelecionado.titulo,
          servico: raw?.servico || 'Aparelho',
          data: dataRef,
          hora: raw?.hora || '08:00',
          valor: 0,
          status: 'Reposição Concluída',
          observacao: `Reposição referente à falta de ${dataFaltaOrig}`,
          aba: 'presenca',
          extra: {
            aluno_id: raw?.extra?.aluno_id,
            aluno_nome: raw?.cliente ?? itemSelecionado.titulo,
            tipo_aula: raw?.servico || 'Aparelho',
            eh_reposicao: 1,
            data_referencia_falta: dataFaltaOrig,
            observacao: `Reposição referente à falta de ${dataFaltaOrig}`,
          },
        },
        idToken
      );
      setModalReposicaoAberto(false);
      setFeedbackAcao(`Reposição registrada para ${dataRef} e sincronizada.`);
      await buscarDados('pilates', true);
    } catch {
      setErroCarga('Não foi possível agendar a reposição.');
    }
  };

  const salvarNovaSessaoPsic = async () => {
    if (!psicAnalisando.trim()) return;
    const id = `sessao_psicanalise_${Date.now()}`;
    const dataRef = normalizarDataChave(psicData);
    const valorNum = parseValorNumero(psicValor);

    try {
      await salvarSyncItem(
        uid,
        'psicanalise',
        {
          id,
          tipo: 'sessao_psicanalise',
          cliente: psicAnalisando.trim(),
          servico: psicModalidade,
          data: dataRef,
          hora: psicHora.trim() || '14:00',
          valor: valorNum,
          pagamento: psicFormaPgto,
          pgto: psicFormaPgto,
          status: psicStatusPgto,
          observacao: psicComprovante.trim() ? `Comp: ${psicComprovante.trim()}` : '',
          aba: 'agenda_comprovantes',
          extra: {
            paciente_nome: psicAnalisando.trim(),
            modalidade: psicModalidade,
            status_sessao: 'Agendada',
            status_pagamento: psicStatusPgto,
            caminho_comprovante: psicComprovante.trim(),
          },
        },
        idToken
      );
      if (psicComprovante.trim()) {
        setComprovantesPorId((prev) => ({
          ...prev,
          [id]: psicComprovante.trim(),
        }));
      }
      setPsicComprovante('');
      setFeedbackAcao('Nova sessão salva e sincronizada.');
      await buscarDados('psicanalise', true);
    } catch {
      setErroCarga('Não foi possível salvar a sessão.');
    }
  };

  const salvarComprovanteSessao = async () => {
    if (!itemSelecionado) return;
    const raw = syncItemSelecionado;
    const urlOuRef = comprovanteDraft.trim();
    try {
      await salvarSyncItem(
        uid,
        'psicanalise',
        {
          id: raw?.id ?? itemSelecionado.id,
          itemIdOriginal: raw?.itemIdOriginal,
          tipo: 'sessao_psicanalise',
          cliente: raw?.cliente ?? itemSelecionado.titulo,
          servico: raw?.servico || 'Presencial',
          data: raw?.data || normalizarDataChave(itemSelecionado.subtitulo),
          hora: raw?.hora || '14:00',
          valor: raw?.valor ?? parseValorNumero(itemSelecionado.valor),
          pagamento: raw?.pagamento || raw?.pgto || 'Pix',
          status: urlOuRef ? 'Verificado' : 'Pendente',
          observacao: urlOuRef ? `Comprovante: ${urlOuRef}` : 'Sem comprovante',
          aba: 'agenda_comprovantes',
          extra: {
            ...(raw?.extra || {}),
            status_pagamento: urlOuRef ? 'Verificado' : 'Pendente',
            caminho_comprovante: urlOuRef,
          },
        },
        idToken
      );
      setComprovantesPorId((prev) => ({
        ...prev,
        [itemSelecionado.id]: urlOuRef,
      }));
      setModalComprovanteAberto(false);
      setFeedbackAcao('Comprovante anexado/verificado e sincronizado.');
      await buscarDados('psicanalise', true);
    } catch {
      setErroCarga('Não foi possível salvar o comprovante.');
    }
  };

  const abrirComprovanteSessao = async () => {
    if (!itemSelecionado) return;
    const extraComp = String(syncItemSelecionado?.extra?.caminho_comprovante || '');
    const ref = comprovantesPorId[itemSelecionado.id] || extraComp || '';
    if (!ref) {
      Alert.alert(
        'Comprovante',
        'Nenhum comprovante anexado para esta sessão. Use "Anexar / Verificar Comprovante".'
      );
      return;
    }
    if (ref.startsWith('http://') || ref.startsWith('https://')) {
      await Linking.openURL(ref);
      return;
    }
    Alert.alert('Comprovante anexado', `Referência: ${ref}`);
  };

  const marcarSessaoRealizada = async () => {
    if (!itemSelecionado) return;
    const raw = syncItemSelecionado;
    const valorPositivo = raw?.valor ?? parseValorNumero(itemSelecionado.valor);
    const statusPgtoAtual = String(
      raw?.extra?.status_pagamento || raw?.status || 'Pendente'
    );
    try {
      await salvarSyncItem(
        uid,
        'psicanalise',
        {
          id: raw?.id ?? itemSelecionado.id,
          itemIdOriginal: raw?.itemIdOriginal,
          tipo: 'sessao_psicanalise',
          cliente: raw?.cliente ?? itemSelecionado.titulo,
          servico: raw?.servico || 'Presencial',
          data: raw?.data || normalizarDataChave(itemSelecionado.subtitulo),
          hora: raw?.hora || '14:00',
          valor: valorPositivo,
          pagamento: raw?.pagamento || raw?.pgto || 'Pix',
          status: statusPgtoAtual,
          aba: 'agenda_comprovantes',
          extra: {
            ...(raw?.extra || {}),
            status_sessao: 'Realizada',
            status_pagamento: statusPgtoAtual,
          },
        },
        idToken
      );
      setFeedbackAcao('Sessão marcada como Realizada e sincronizada.');
      await buscarDados('psicanalise', true);
    } catch {
      setErroCarga('Não foi possível marcar a sessão como realizada.');
    }
  };

  const lancarMovimentacaoPessoal = async () => {
    const desc = pessoalDescricao.trim() || 'Movimentação';
    const valorNum = parseValorNumero(pessoalValor);
    const totalParcelas = Math.max(1, parseInt(pessoalParcelas, 10) || 1);
    const dataRef = normalizarDataChave(pessoalData);
    const id = `movimentacao_pessoal_${Date.now()}`;

    try {
      await salvarSyncItem(
        uid,
        'pessoal',
        {
          id,
          tipo: 'movimentacao_pessoal',
          cliente: pessoalBanco,
          servico: desc,
          data: dataRef,
          valor: valorNum,
          pagamento: pessoalMeio,
          pgto: pessoalMeio,
          status: pessoalTipo,
          observacao: `${pessoalBanco} • ${pessoalCategoria} • ${totalParcelas}x`,
          aba: 'movimentacoes',
          extra: {
            banco: pessoalBanco,
            instituicao: pessoalBanco.replace(/\s*\([^)]*\)$/, ''),
            tipo: pessoalTipo,
            meio_pagamento: pessoalMeio,
            categoria: pessoalCategoria,
            descricao: desc,
            parcela_atual: 1,
            total_parcelas: totalParcelas,
          },
        },
        idToken
      );
      setPessoalDescricao('');
      setPessoalValor('0.00');
      setPessoalParcelas('1');
      setFeedbackAcao('Movimentação lançada e sincronizada.');
      await buscarDados('pessoal', true);
    } catch {
      setErroCarga('Não foi possível lançar a movimentação.');
    }
  };

  const importarExtratoCsv = async () => {
    const linhas = csvTexto
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    if (linhas.length === 0) return;

    let importados = 0;
    for (let i = 0; i < linhas.length; i += 1) {
      const cols = linhas[i].split(/[;,]/).map((c) => c.trim());
      if (i === 0 && /data/i.test(cols[0] || '') && /valor/i.test(cols[2] || '')) {
        continue;
      }
      const dataCol = normalizarDataChave(cols[0] || hojeISO());
      const descCol = cols[1] || 'Extrato CSV';
      const rawValor = Number(
        String(cols[2] || '0').replace(/[^0-9,.-]/g, '').replace(',', '.')
      );
      const valorNum = Number.isFinite(rawValor) ? rawValor : 0;
      const tipoCol = valorNum < 0 ? 'Saída' : cols[3] || 'Entrada';

      await salvarSyncItem(
        uid,
        'pessoal',
        {
          id: `movimentacao_pessoal_${Date.now()}_${i}`,
          tipo: 'movimentacao_pessoal',
          cliente: pessoalBanco,
          servico: descCol,
          data: dataCol,
          valor: Math.abs(valorNum),
          pagamento: 'Extrato CSV',
          pgto: 'Extrato CSV',
          status: tipoCol,
          observacao: `${pessoalBanco} • Importado`,
          aba: 'movimentacoes',
          extra: {
            banco: pessoalBanco,
            instituicao: pessoalBanco.replace(/\s*\([^)]*\)$/, ''),
            tipo: tipoCol,
            meio_pagamento: 'Extrato CSV',
            categoria: 'Extrato CSV',
            descricao: descCol,
            parcela_atual: 1,
            total_parcelas: 1,
          },
        },
        idToken
      );
      importados += 1;
    }

    setCsvTexto('');
    setModalCsvAberto(false);
    setFeedbackAcao(`${importados} linha(s) importada(s) do extrato CSV e sincronizadas.`);
    await buscarDados('pessoal', true);
  };

  const excluirSelecionado = async () => {
    if (!itemSelecionado) return;
    const raw = syncItemSelecionado;
    try {
      await excluirSyncItem(
        uid,
        moduloAtivo,
        raw?.tipo || tipoSyncModulo,
        raw?.id || itemSelecionado.id,
        idToken
      );
      setItemSelecionadoId(null);
      setFeedbackAcao('Registro excluído e sincronizado.');
      await buscarDados(moduloAtivo, true);
    } catch {
      setErroCarga('Não foi possível excluir o registro.');
    }
  };

  const renderSelectChips = (
    options: readonly string[],
    value: string,
    onSelect: (v: string) => void
  ) => (
    <View style={styles.chipsRow}>
      {options.map((opt) => {
        const ativa = opt === value;
        return (
          <TouchableOpacity
            key={opt}
            onPress={() => onSelect(opt)}
            style={[styles.chip, ativa && styles.chipAtivo]}
          >
            <Text style={[styles.chipText, ativa && styles.chipTextAtivo]}>
              {opt}
            </Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );

  const opcoesAlunosPilates = useMemo(() => {
    if (!dados?.itens) return [] as string[];
    return dados.itens
      .filter((i) => !i.excluido && (i.tipo === 'aluno_pilates' || i.tipo === 'aluno'))
      .map((i) => String(i.cliente || i.extra?.nome || '').trim())
      .filter(Boolean);
  }, [dados]);

  const opcoesAnalisandosPsic = useMemo(() => {
    if (!dados?.itens) return [] as { nome: string; valor: number }[];
    return dados.itens
      .filter((i) => !i.excluido && (i.tipo === 'paciente_psicanalise' || i.tipo === 'paciente'))
      .map((i) => ({
        nome: String(i.cliente || i.extra?.nome || '').trim(),
        valor: Number(i.extra?.valor_sessao ?? i.valor ?? 150),
      }))
      .filter((p) => Boolean(p.nome));
  }, [dados]);

  const opcoesBancosPessoal = useMemo(() => {
    if (!dados?.itens) return [...BANCOS_PESSOAIS];
    const reais = dados.itens
      .filter((i) => !i.excluido && (i.tipo === 'conta_bancaria' || i.tipo === 'conta'))
      .map((i) => {
        const inst = String(i.extra?.instituicao || i.cliente || '').trim();
        const dig = String(i.extra?.ultimos_digitos || '').trim();
        return dig ? `${inst} (${dig})` : inst;
      })
      .filter(Boolean);
    return reais.length > 0 ? reais : [...BANCOS_PESSOAIS];
  }, [dados]);

  const renderPainelCriacaoLateral = () => {
    if (moduloAtivo === 'pilates' && submenuAtivo === 'presenca') {
      return (
        <View style={styles.sideFormCard}>
          <Text style={styles.sectionTitle}>📋 Registrar Chamada / Reposição</Text>

          <Text style={styles.fieldLabel}>Aluno</Text>
          {opcoesAlunosPilates.length > 0
            ? renderSelectChips(opcoesAlunosPilates, pilatesAluno, setPilatesAluno)
            : null}
          <TextInput
            style={styles.modalInput}
            value={pilatesAluno}
            onChangeText={setPilatesAluno}
            placeholder="Nome do aluno"
          />

          <Text style={styles.fieldLabel}>Data da Aula</Text>
          <TextInput
            style={styles.modalInput}
            value={pilatesData}
            onChangeText={setPilatesData}
            placeholder="DD/MM/AAAA"
          />

          <Text style={styles.fieldLabel}>Horário</Text>
          <TextInput
            style={styles.modalInput}
            value={pilatesHora}
            onChangeText={setPilatesHora}
            placeholder="08:00"
          />

          <Text style={styles.fieldLabel}>Tipo de Aula</Text>
          {renderSelectChips(TIPOS_AULA_PILATES, pilatesTipoAula, setPilatesTipoAula)}

          <Text style={styles.fieldLabel}>Frequência</Text>
          {renderSelectChips(
            FREQUENCIAS_PILATES,
            pilatesFrequencia,
            setPilatesFrequencia
          )}

          <TouchableOpacity
            style={styles.checkboxRow}
            onPress={() => setPilatesReposicao((prev) => !prev)}
          >
            <View
              style={[styles.checkboxBox, pilatesReposicao && styles.checkboxChecked]}
            >
              {pilatesReposicao ? <Text style={styles.checkboxMark}>✓</Text> : null}
            </View>
            <Text style={styles.fieldLabel}>Esta aula é uma reposição</Text>
          </TouchableOpacity>

          <Text style={styles.fieldLabel}>Observação</Text>
          <TextInput
            style={styles.modalInput}
            value={pilatesObs}
            onChangeText={setPilatesObs}
            placeholder="Ex: Reformer / Reposição..."
          />

          <TouchableOpacity
            style={styles.btnSubmitCinza}
            onPress={registrarChamadaPilates}
          >
            <Text style={styles.btnSubmitCinzaTexto}>Registrar Presença</Text>
          </TouchableOpacity>
        </View>
      );
    }

    if (isPsicanaliseAgenda) {
      return (
        <View style={styles.sideFormCard}>
          <Text style={styles.sectionTitle}>📅 Agendar Nova Sessão</Text>

          <Text style={styles.fieldLabel}>Analisando</Text>
          {opcoesAnalisandosPsic.length > 0 ? (
            <View style={styles.chipsRow}>
              {opcoesAnalisandosPsic.map((p) => {
                const ativa = p.nome === psicAnalisando;
                return (
                  <TouchableOpacity
                    key={p.nome}
                    onPress={() => {
                      setPsicAnalisando(p.nome);
                      setPsicValor(p.valor.toFixed(2));
                    }}
                    style={[styles.chip, ativa && styles.chipAtivo]}
                  >
                    <Text style={[styles.chipText, ativa && styles.chipTextAtivo]}>
                      {p.nome}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>
          ) : null}
          <TextInput
            style={styles.modalInput}
            value={psicAnalisando}
            onChangeText={setPsicAnalisando}
            placeholder="Nome do analisando"
          />

          <Text style={styles.fieldLabel}>Data</Text>
          <TextInput
            style={styles.modalInput}
            value={psicData}
            onChangeText={setPsicData}
            placeholder="DD/MM/AAAA"
          />

          <Text style={styles.fieldLabel}>Horário</Text>
          <TextInput
            style={styles.modalInput}
            value={psicHora}
            onChangeText={setPsicHora}
            placeholder="14:00"
          />

          <Text style={styles.fieldLabel}>Modalidade</Text>
          {renderSelectChips(MODALIDADES_PSIC, psicModalidade, setPsicModalidade)}

          <Text style={styles.fieldLabel}>Valor</Text>
          <TextInput
            style={styles.modalInput}
            value={psicValor}
            onChangeText={setPsicValor}
            keyboardType="numeric"
            placeholder="150.00"
          />

          <Text style={styles.fieldLabel}>Forma Pgto</Text>
          {renderSelectChips(FORMAS_PAGAMENTO, psicFormaPgto, setPsicFormaPgto)}

          <Text style={styles.fieldLabel}>Status Pgto</Text>
          {renderSelectChips(STATUS_PGTO_PSIC, psicStatusPgto, setPsicStatusPgto)}

          <Text style={styles.fieldLabel}>Comprovante (URL / arquivo)</Text>
          <TextInput
            style={styles.modalInput}
            value={psicComprovante}
            onChangeText={setPsicComprovante}
            placeholder="Nenhum arquivo anexado"
          />

          <TouchableOpacity
            style={styles.btnSubmitCinza}
            onPress={salvarNovaSessaoPsic}
          >
            <Text style={styles.btnSubmitCinzaTexto}>Salvar Sessão</Text>
          </TouchableOpacity>
        </View>
      );
    }

    if (moduloAtivo === 'pessoal' && submenuAtivo === 'movimentacoes') {
      return (
        <View style={styles.sideFormCard}>
          <Text style={styles.sectionTitle}>+ Novo Lançamento Pessoal</Text>

          <Text style={styles.fieldLabel}>Banco / Conta</Text>
          {renderSelectChips(opcoesBancosPessoal, pessoalBanco, setPessoalBanco)}

          <Text style={styles.fieldLabel}>Tipo</Text>
          {renderSelectChips(TIPOS_MOVIMENTO, pessoalTipo, setPessoalTipo)}

          <Text style={styles.fieldLabel}>Meio</Text>
          {renderSelectChips(MEIOS_MOVIMENTO, pessoalMeio, setPessoalMeio)}

          <Text style={styles.fieldLabel}>Categoria</Text>
          {renderSelectChips(
            CATEGORIAS_MOVIMENTO,
            pessoalCategoria,
            setPessoalCategoria
          )}

          <Text style={styles.fieldLabel}>Descrição</Text>
          <TextInput
            style={styles.modalInput}
            value={pessoalDescricao}
            onChangeText={setPessoalDescricao}
            placeholder="Ex: Mercado, Fatura, Salário..."
          />

          <Text style={styles.fieldLabel}>Valor</Text>
          <TextInput
            style={styles.modalInput}
            value={pessoalValor}
            onChangeText={setPessoalValor}
            keyboardType="numeric"
            placeholder="0.00"
          />

          <Text style={styles.fieldLabel}>Data</Text>
          <TextInput
            style={styles.modalInput}
            value={pessoalData}
            onChangeText={setPessoalData}
            placeholder="DD/MM/AAAA"
          />

          <Text style={styles.fieldLabel}>Parcelas</Text>
          <TextInput
            style={styles.modalInput}
            value={pessoalParcelas}
            onChangeText={setPessoalParcelas}
            keyboardType="numeric"
            placeholder="1"
          />

          <TouchableOpacity
            style={styles.btnSubmitCinza}
            onPress={lancarMovimentacaoPessoal}
          >
            <Text style={styles.btnSubmitCinzaTexto}>Lançar Movimentação</Text>
          </TouchableOpacity>
        </View>
      );
    }

    return null;
  };

  const renderBarraAcoesInferior = () => {
    const disabled = !itemSelecionado;

    if (moduloAtivo === 'petshop' && submenuAtivo === 'agenda') {
      return (
        <View style={styles.bottomActionsRow}>
          <TouchableOpacity
            style={[styles.btnAcaoFull, styles.btnVerde, disabled && styles.btnDisabled]}
            disabled={disabled}
            onPress={concluirAtendimentoPetShop}
          >
            <Text style={styles.btnBrancoTexto}>✓ Concluir Atendimento</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.btnAcaoFull, styles.btnOliva, disabled && styles.btnDisabled]}
            disabled={disabled}
            onPress={() => {
              setFormaPgtoEscolhida('Pix');
              setModalPgtoAberto(true);
            }}
          >
            <Text style={styles.btnBrancoTexto}>💳 Incluir/Alterar Pagamento</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[
              styles.btnAcaoFull,
              styles.btnVermelho,
              disabled && styles.btnDisabled,
            ]}
            disabled={disabled}
            onPress={excluirSelecionado}
          >
            <Text style={styles.btnBrancoTexto}>🗑 Excluir Atendimento</Text>
          </TouchableOpacity>
        </View>
      );
    }

    if (moduloAtivo === 'pilates' && submenuAtivo === 'presenca') {
      return (
        <View style={styles.bottomActionsRow}>
          <TouchableOpacity
            style={[styles.btnAcaoFull, styles.btnAzul, disabled && styles.btnDisabled]}
            disabled={disabled}
            onPress={() => {
              setDataReposicaoISO(hojeISO());
              setModalReposicaoAberto(true);
            }}
          >
            <Text style={styles.btnBrancoTexto}>
              ↻ Agendar Reposição para Falta Selecionada
            </Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[
              styles.btnAcaoFull,
              styles.btnVermelho,
              disabled && styles.btnDisabled,
            ]}
            disabled={disabled}
            onPress={excluirSelecionado}
          >
            <Text style={styles.btnBrancoTexto}>🗑 Excluir Registro</Text>
          </TouchableOpacity>
        </View>
      );
    }

    if (isPsicanaliseAgenda) {
      return (
        <View style={styles.bottomActionsRow}>
          <TouchableOpacity
            style={[styles.btnAcaoFull, styles.btnVerde, disabled && styles.btnDisabled]}
            disabled={disabled}
            onPress={() => {
              setComprovanteDraft(
                itemSelecionado
                  ? comprovantesPorId[itemSelecionado.id] ||
                      String(syncItemSelecionado?.extra?.caminho_comprovante || '')
                  : ''
              );
              setModalComprovanteAberto(true);
            }}
          >
            <Text style={styles.btnBrancoTexto}>📎 Anexar / Verificar Comprovante</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.btnAcaoFull, styles.btnAzul, disabled && styles.btnDisabled]}
            disabled={disabled}
            onPress={abrirComprovanteSessao}
          >
            <Text style={styles.btnBrancoTexto}>🔍 Abrir Comprovante</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.btnAcaoFull, styles.btnOliva, disabled && styles.btnDisabled]}
            disabled={disabled}
            onPress={marcarSessaoRealizada}
          >
            <Text style={styles.btnBrancoTexto}>✓ Marcar Sessão Realizada</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[
              styles.btnAcaoFull,
              styles.btnVermelho,
              disabled && styles.btnDisabled,
            ]}
            disabled={disabled}
            onPress={excluirSelecionado}
          >
            <Text style={styles.btnBrancoTexto}>🗑 Excluir</Text>
          </TouchableOpacity>
        </View>
      );
    }

    if (moduloAtivo === 'pessoal' && submenuAtivo === 'movimentacoes') {
      return (
        <View style={styles.bottomActionsRow}>
          <TouchableOpacity
            style={[
              styles.btnAcaoFull,
              styles.btnVermelho,
              disabled && styles.btnDisabled,
            ]}
            disabled={disabled}
            onPress={excluirSelecionado}
          >
            <Text style={styles.btnBrancoTexto}>🗑 Excluir Lançamento</Text>
          </TouchableOpacity>
        </View>
      );
    }

    return null;
  };

  const painelLateral = renderPainelCriacaoLateral();
  const barraInferior = renderBarraAcoesInferior();

  const renderConteudoPrincipal = () => (
    <ScrollView contentContainerStyle={styles.mainContent}>
      {isDemo ? (
        <View style={styles.demoBanner}>
          <View style={{ flex: 1 }}>
            <Text style={styles.demoBannerTitle}>
              🧪 Modo Demonstração Interativo (Portfólio Online)
            </Text>
            <Text style={styles.demoBannerSub}>
              Explore todos os 4 sistemas (Pet Shop, Pilates, Psicanálise e Contador Pessoal). As alterações ficam salvas localmente na sua sessão.
            </Text>
          </View>
          <View style={styles.demoBannerActions}>
            <TouchableOpacity style={styles.btnDemoReset} onPress={handleResetarDemo}>
              <Text style={styles.btnDemoResetTexto}>🔄 Resetar Demo</Text>
            </TouchableOpacity>
            {onLogout ? (
              <TouchableOpacity style={styles.btnDemoLogin} onPress={onLogout}>
                <Text style={styles.btnDemoLoginTexto}>🔐 Entrar com Conta</Text>
              </TouchableOpacity>
            ) : null}
          </View>
        </View>
      ) : null}

      {Platform.OS === 'web' && !isDemo && infoBancoLocal ? (
        <View style={styles.pastaLocalBar}>
          <View style={{ flex: 1 }}>
            <Text style={styles.pastaLocalTitle}>
              📂 Banco Local: {infoBancoLocal.nomePasta}
            </Text>
            <Text style={styles.pastaLocalSub}>
              {infoBancoLocal.tipo === 'pasta_so'
                ? 'Pasta do dispositivo vinculada e sincronizada em via de mão dupla (.exe ↔ Web/Mobile).'
                : 'Dados salvos automaticamente na pasta local do navegador. Vincule uma pasta do computador ou celular se desejar.'}
            </Text>
          </View>
          {infoBancoLocal.precisaPermissaoPasta ? (
            <TouchableOpacity
              style={styles.btnPastaAcao}
              onPress={handleReconectarPastaWeb}
            >
              <Text style={styles.btnPastaAcaoTexto}>🔓 Reconectar Pasta</Text>
            </TouchableOpacity>
          ) : (
            <TouchableOpacity
              style={styles.btnPastaAcao}
              onPress={handleSelecionarPastaWeb}
            >
              <Text style={styles.btnPastaAcaoTexto}>
                {infoBancoLocal.suportaSeletorPasta
                  ? '📂 Pesquisar Pasta Local'
                  : '📂 Importar Banco Local'}
              </Text>
            </TouchableOpacity>
          )}
        </View>
      ) : null}

      <View style={styles.topBar}>
        <View style={styles.faturamentoCard}>
          <Text style={styles.faturamentoTitulo}>
            {dados ? `🟢 ${dados.nome}` : '🟢 Painel Operacional'}
          </Text>
          <Text style={styles.faturamentoSub}>
            {dados
              ? dados.descricao
              : 'Carregando dados do banco local e sincronização...'}
          </Text>
        </View>

        {moduloAtivo === 'pessoal' ? (
          <TouchableOpacity
            style={styles.btnImportCsv}
            onPress={() => setModalCsvAberto(true)}
          >
            <Text style={styles.btnBrancoTexto}>📄 Importar Extrato Bancário (CSV)</Text>
          </TouchableOpacity>
        ) : null}

        <TouchableOpacity
          style={styles.btnAtualizar}
          onPress={handleAtualizarManual}
        >
          <Text style={styles.btnAtualizarTexto}>
            {carregando ? 'Sincronizando...' : '🔄 Atualizar / Sincronizar'}
          </Text>
        </TouchableOpacity>
      </View>

      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.submenuRow}
      >
        {submenusAtuais.map((sub) => {
          const ativa = sub.id === submenuAtivo;
          return (
            <TouchableOpacity
              key={sub.id}
              onPress={() => {
                setSubmenuAtivo(sub.id);
                setItemSelecionadoId(null);
              }}
              style={[styles.submenuBtn, ativa && styles.submenuBtnAtivo]}
            >
              <Text
                style={[styles.submenuText, ativa && styles.submenuTextAtivo]}
              >
                {sub.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </ScrollView>

      {feedbackAcao ? (
        <View style={styles.feedbackBox}>
          <Text style={styles.feedbackTexto}>{feedbackAcao}</Text>
        </View>
      ) : null}

      {erroCarga ? (
        <View style={styles.avisoBox}>
          <Text style={styles.avisoTitulo}>Aviso de sincronização</Text>
          <Text style={styles.avisoTexto}>{erroCarga}</Text>
        </View>
      ) : null}

      {isPetShopOperacional ? (
        <PetShopModulosView
          submenu={
            submenuAtivo as
              | 'novo_cadastro'
              | 'cadastros'
              | 'estoque'
              | 'financeiro'
          }
          uid={uid}
          idToken={idToken}
          itens={dados?.itens ?? []}
          isDemo={isDemo}
          onDadosAlterados={() => buscarDados('petshop', true)}
        />
      ) : isModuloOperacional ? (
        <ModulosOperacionaisView
          modulo={moduloAtivo as 'pilates' | 'psicanalise' | 'pessoal'}
          submenu={submenuAtivo}
          uid={uid}
          idToken={idToken}
          itens={dados?.itens ?? []}
          isDemo={isDemo}
          onDadosAlterados={() => buscarDados(moduloAtivo, true)}
        />
      ) : (
        dados && (
          <>
            <View style={styles.grid}>
              {dados.indicadores.map((ind) => (
                <View key={ind.label} style={styles.card}>
                  <Text style={styles.cardLabel}>{ind.label}</Text>
                  <Text
                    style={[
                      styles.cardValor,
                      { color: COR_DESTAQUE[ind.destaque || 'neutro'] },
                    ]}
                  >
                    {ind.valor}
                  </Text>
                  <Text style={styles.cardDetalhe}>{ind.detalhe}</Text>
                </View>
              ))}
            </View>

            <View style={[styles.splitRow, isWide && styles.splitRowWide]}>
              <View style={[styles.section, isWide && { flex: 1.65 }]}>
                <Text style={styles.sectionTitle}>{submenuLabelAtual}</Text>

                {atividadesFiltradas.length === 0 ? (
                  <Text style={styles.vazioTexto}>
                    Nenhuma atividade encontrada para esta aba.
                  </Text>
                ) : (
                  atividadesFiltradas.map((item) => {
                    const selecionada = item.id === itemSelecionadoId;
                    return (
                      <TouchableOpacity
                        key={item.id}
                        onPress={() => setItemSelecionadoId(item.id)}
                        style={[
                          styles.listItem,
                          selecionada && styles.listItemSelected,
                        ]}
                      >
                        <View style={{ flex: 1 }}>
                          <Text style={styles.itemTitulo}>
                            {selecionada ? '▸ ' : ''}
                            {item.titulo}
                          </Text>
                          <Text style={styles.itemSubtitulo}>{item.subtitulo}</Text>
                        </View>
                        <View style={{ alignItems: 'flex-end' }}>
                          {item.valor ? (
                            <Text style={styles.itemValor}>{item.valor}</Text>
                          ) : null}
                          <Text style={styles.itemStatus}>{item.status}</Text>
                        </View>
                      </TouchableOpacity>
                    );
                  })
                )}

                {barraInferior}
              </View>

              {painelLateral ? (
                <View style={isWide ? styles.sideColWide : styles.sideColStack}>
                  {painelLateral}
                </View>
              ) : null}
            </View>
          </>
        )
      )}

      <Text style={styles.footer}>
        AppDeGerenciamento v2.1.0 • Desktop (.exe) ↔ Mobile & Web (Expo) • Banco Local + Nuvem
      </Text>
    </ScrollView>
  );

  return (
    <SafeAreaView style={styles.safe}>
      <View style={[styles.shell, isWide && styles.shellWide]}>
        <View
          style={[
            styles.sidebar,
            isWide ? styles.sidebarWide : styles.sidebarMobile,
          ]}
        >
          <View>
            <View style={styles.logoHeader}>
              <Image source={LOGO_APP} style={styles.logoImg} resizeMode="contain" />
              <Text style={styles.logo}>AppDeGerenciamento</Text>
              <View style={styles.versaoBadge}>
                <Text style={styles.versaoBadgeTexto}>v2.1.0</Text>
              </View>
            </View>
            <Text style={styles.usuarioEmail} numberOfLines={1}>
              {usuarioEmail}
            </Text>

            <TouchableOpacity
              style={styles.btnPerfil}
              onPress={() => setPerfilAberto(true)}
            >
              <Text style={styles.btnPerfilTexto}>
                👤 Conta, Pasta Local & Backup
              </Text>
            </TouchableOpacity>

            <ScrollView
              horizontal={!isWide}
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={isWide ? styles.navColumn : styles.navRow}
            >
              {modulosVisiveis.map((id) => {
                const ativo = id === moduloAtivo;
                const label =
                  id === 'petshop'
                    ? 'Pet Shop'
                    : id === 'pilates'
                      ? 'Pilates'
                      : id === 'psicanalise'
                        ? 'Psicanálise'
                        : 'Pessoal';
                return (
                  <TouchableOpacity
                    key={id}
                    onPress={() => handleSelecionarModulo(id)}
                    style={[
                      styles.navBtn,
                      !isWide && styles.navBtnMobile,
                      ativo && styles.navBtnAtivo,
                    ]}
                  >
                    <Text
                      style={[
                        styles.navBtnText,
                        ativo && styles.navBtnTextAtivo,
                      ]}
                    >
                      {label}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </ScrollView>
          </View>

          {onLogout ? (
            <TouchableOpacity style={styles.btnSair} onPress={onLogout}>
              <Text style={styles.btnSairTexto}>
                {isDemo ? '🔐 Ir para Login' : '🚪 Sair do Sistema'}
              </Text>
            </TouchableOpacity>
          ) : null}
        </View>

        <View style={styles.contentArea}>{renderConteudoPrincipal()}</View>
      </View>

      <Modal
        visible={modalPgtoAberto}
        transparent
        animationType="fade"
        onRequestClose={() => setModalPgtoAberto(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <Text style={styles.sectionTitle}>Forma de Pagamento</Text>
            <Text style={styles.itemSubtitulo}>Escolha a forma de pagamento:</Text>
            <View style={{ marginTop: 10 }}>
              {renderSelectChips(
                FORMAS_PAGAMENTO,
                formaPgtoEscolhida,
                setFormaPgtoEscolhida
              )}
            </View>
            <View style={styles.modalAcoes}>
              <TouchableOpacity
                style={styles.btnSecundarioModal}
                onPress={() => setModalPgtoAberto(false)}
              >
                <Text style={styles.btnSecundarioModalTexto}>Cancelar</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.btnVerde, styles.btnModalConfirm]}
                onPress={salvarPagamentoPetShop}
              >
                <Text style={styles.btnBrancoTexto}>Confirmar</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>

      <Modal
        visible={modalReposicaoAberto}
        transparent
        animationType="fade"
        onRequestClose={() => setModalReposicaoAberto(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <Text style={styles.sectionTitle}>Data da Reposição</Text>
            <Text style={styles.itemSubtitulo}>
              Informe a data da aula de reposição (AAAA-MM-DD):
            </Text>
            <TextInput
              style={[styles.modalInput, { marginTop: 10 }]}
              value={dataReposicaoISO}
              onChangeText={setDataReposicaoISO}
              placeholder="2026-12-22"
            />
            <View style={styles.modalAcoes}>
              <TouchableOpacity
                style={styles.btnSecundarioModal}
                onPress={() => setModalReposicaoAberto(false)}
              >
                <Text style={styles.btnSecundarioModalTexto}>Cancelar</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.btnAzul, styles.btnModalConfirm]}
                onPress={confirmarReposicaoFalta}
              >
                <Text style={styles.btnBrancoTexto}>Confirmar</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>

      <Modal
        visible={modalComprovanteAberto}
        transparent
        animationType="fade"
        onRequestClose={() => setModalComprovanteAberto(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <Text style={styles.sectionTitle}>Anexar / Verificar Comprovante</Text>
            <Text style={styles.itemSubtitulo}>
              Informe o link ou nome do arquivo de comprovante:
            </Text>
            <TextInput
              style={[styles.modalInput, { marginTop: 10 }]}
              value={comprovanteDraft}
              onChangeText={setComprovanteDraft}
              placeholder="https://... ou comprovante_pix.png"
            />
            <View style={styles.modalAcoes}>
              <TouchableOpacity
                style={styles.btnSecundarioModal}
                onPress={() => setModalComprovanteAberto(false)}
              >
                <Text style={styles.btnSecundarioModalTexto}>Cancelar</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.btnVerde, styles.btnModalConfirm]}
                onPress={salvarComprovanteSessao}
              >
                <Text style={styles.btnBrancoTexto}>Salvar Comprovante</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>

      <Modal
        visible={modalCsvAberto}
        transparent
        animationType="fade"
        onRequestClose={() => setModalCsvAberto(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <Text style={styles.sectionTitle}>Importar Extrato Bancário (CSV)</Text>
            <Text style={styles.itemSubtitulo}>
              Formato por linha: data;descricao;valor;tipo
            </Text>
            <TextInput
              style={[styles.modalInput, { marginTop: 10, minHeight: 120 }]}
              multiline
              value={csvTexto}
              onChangeText={setCsvTexto}
              placeholder={
                '2026-12-22;Supermercado;-180.00;Saída\n2026-12-22;Pix Cliente;350.00;Entrada'
              }
            />
            <View style={styles.modalAcoes}>
              <TouchableOpacity
                style={styles.btnSecundarioModal}
                onPress={() => setModalCsvAberto(false)}
              >
                <Text style={styles.btnSecundarioModalTexto}>Cancelar</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.btnAzul, styles.btnModalConfirm]}
                onPress={importarExtratoCsv}
              >
                <Text style={styles.btnBrancoTexto}>Importar</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>

      <PerfilModal
        statusBackend={statusBackend}
        infoBancoLocal={infoBancoLocal}
        onBancoLocalAtualizado={(info) => setInfoBancoLocal(info)}
        onSincronizarAgora={handleAtualizarManual}
        onSelecionarModulo={handleSelecionarModulo}
        visivel={perfilAberto}
        usuarioEmail={usuarioEmail}
        uid={uid}
        idToken={idToken}
        moduloAtual={moduloAtivo}
        modulosHabilitados={modulosVisiveis}
        plano={planoConta}
        maxSistemas={maxSistemasConta}
        codigoUsuarioAtual={codigoSync}
        onFechar={() => setPerfilAberto(false)}
        onSalvarCodigo={handleSalvarCodigo}
        onLogout={onLogout}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: '#F1F5F9' },
  shell: { flex: 1, backgroundColor: '#F1F5F9' },
  shellWide: { flexDirection: 'row' },
  sidebar: { backgroundColor: '#FFFFFF', borderColor: '#CBD5E1', padding: 14 },
  sidebarWide: { width: 250, borderRightWidth: 1, justifyContent: 'space-between' },
  sidebarMobile: { borderBottomWidth: 1 },
  logoHeader: { alignItems: 'center', marginBottom: 6 },
  logoImg: { width: 46, height: 46, marginBottom: 6 },
  logo: {
    fontSize: 15,
    fontWeight: '800',
    color: '#0F172A',
    textAlign: 'center',
  },
  versaoBadge: {
    backgroundColor: '#CCFBF1',
    borderRadius: 999,
    paddingHorizontal: 10,
    paddingVertical: 2,
    marginTop: 4,
  },
  versaoBadgeTexto: { color: '#115E59', fontSize: 11, fontWeight: '700' },
  usuarioEmail: { fontSize: 12, color: '#64748B', textAlign: 'center', marginBottom: 10 },
  btnPerfil: {
    backgroundColor: '#F1F5F9',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingVertical: 9,
    paddingHorizontal: 10,
    marginBottom: 12,
    alignItems: 'center',
  },
  btnPerfilTexto: { color: '#0F172A', fontSize: 12, fontWeight: '700' },
  navColumn: { gap: 8 },
  navRow: { gap: 8, paddingVertical: 2 },
  navBtn: { paddingVertical: 11, paddingHorizontal: 14, borderRadius: 8 },
  navBtnMobile: { backgroundColor: '#F1F5F9' },
  navBtnAtivo: { backgroundColor: '#0D9488' },
  navBtnText: { color: '#334155', fontSize: 14, fontWeight: '600' },
  navBtnTextAtivo: { color: '#FFFFFF', fontWeight: '700' },
  btnSair: {
    marginTop: 12,
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: 8,
  },
  btnSairTexto: { color: '#DC2626', fontWeight: '700', fontSize: 13 },
  contentArea: { flex: 1, backgroundColor: '#F1F5F9' },
  mainContent: { padding: 20, maxWidth: 1280, width: '100%', alignSelf: 'center' },
  demoBanner: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
    alignItems: 'center',
    backgroundColor: '#0F172A',
    borderRadius: 12,
    padding: 12,
    marginBottom: 12,
  },
  demoBannerTitle: { color: '#F8FAFC', fontSize: 13, fontWeight: '700' },
  demoBannerSub: { color: '#CBD5E1', fontSize: 12, marginTop: 2 },
  demoBannerActions: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },
  btnDemoReset: {
    backgroundColor: '#0D9488',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  btnDemoResetTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 12 },
  btnDemoLogin: {
    backgroundColor: '#334155',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  btnDemoLoginTexto: { color: '#F8FAFC', fontWeight: '700', fontSize: 12 },
  pastaLocalBar: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 12,
    padding: 12,
    marginBottom: 12,
  },
  pastaLocalTitle: { color: '#0F172A', fontSize: 13, fontWeight: '700' },
  pastaLocalSub: { color: '#64748B', fontSize: 12, marginTop: 2 },
  btnPastaAcao: {
    backgroundColor: '#0D9488',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 9,
  },
  btnPastaAcaoTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 12 },
  topBar: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
    marginBottom: 14,
    alignItems: 'stretch',
  },
  faturamentoCard: {
    flex: 1,
    minWidth: 260,
    backgroundColor: '#0F766E',
    borderRadius: 12,
    padding: 16,
  },
  faturamentoTitulo: { fontSize: 16, fontWeight: '800', color: '#FFFFFF' },
  faturamentoSub: { fontSize: 13, color: '#CCFBF1', marginTop: 4 },
  btnImportCsv: {
    backgroundColor: '#2563EB',
    borderRadius: 10,
    paddingHorizontal: 16,
    justifyContent: 'center',
    alignItems: 'center',
    minHeight: 54,
  },
  btnAtualizar: {
    backgroundColor: '#E2E8F0',
    borderRadius: 10,
    paddingHorizontal: 18,
    justifyContent: 'center',
    alignItems: 'center',
    minHeight: 54,
  },
  btnAtualizarTexto: { color: '#0F172A', fontWeight: '700', fontSize: 13 },
  submenuRow: { gap: 8, marginBottom: 14, paddingVertical: 2 },
  submenuBtn: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingVertical: 8,
    paddingHorizontal: 14,
  },
  submenuBtnAtivo: { backgroundColor: '#0F172A', borderColor: '#0F172A' },
  submenuText: { color: '#334155', fontSize: 12, fontWeight: '600' },
  submenuTextAtivo: { color: '#FFFFFF', fontWeight: '700' },
  feedbackBox: {
    backgroundColor: '#CCFBF1',
    borderWidth: 1,
    borderColor: '#0D9488',
    borderRadius: 8,
    padding: 10,
    marginBottom: 12,
  },
  feedbackTexto: { color: '#115E59', fontSize: 13, fontWeight: '600' },
  avisoBox: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderLeftWidth: 4,
    borderLeftColor: '#DC2626',
    borderRadius: 8,
    padding: 14,
    marginBottom: 14,
  },
  avisoTitulo: { color: '#0F172A', fontWeight: '700', fontSize: 14, marginBottom: 4 },
  avisoTexto: { color: '#475569', fontSize: 13 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12, marginBottom: 16 },
  card: {
    flexGrow: 1,
    minWidth: 190,
    backgroundColor: '#FFFFFF',
    borderRadius: 10,
    padding: 14,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  cardLabel: { color: '#64748B', fontSize: 12, fontWeight: '700' },
  cardValor: { fontSize: 22, fontWeight: '800', marginTop: 6 },
  cardDetalhe: { color: '#64748B', fontSize: 12, marginTop: 4 },
  splitRow: { gap: 14 },
  splitRowWide: { flexDirection: 'row', alignItems: 'flex-start' },
  sideColWide: { flex: 1, maxWidth: 400 },
  sideColStack: { width: '100%' },
  section: {
    backgroundColor: '#FFFFFF',
    borderRadius: 10,
    padding: 16,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  sideFormCard: {
    backgroundColor: '#F8FAFC',
    borderRadius: 10,
    padding: 16,
    borderWidth: 1,
    borderColor: '#CBD5E1',
    gap: 6,
  },
  sectionTitle: {
    color: '#0F172A',
    fontSize: 16,
    fontWeight: '700',
    marginBottom: 8,
  },
  fieldLabel: { fontSize: 12, fontWeight: '700', color: '#475569', marginTop: 2 },
  vazioTexto: { color: '#64748B', fontSize: 13 },
  listItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 11,
    paddingHorizontal: 10,
    borderTopWidth: 1,
    borderTopColor: '#E2E8F0',
    gap: 10,
    borderRadius: 8,
  },
  listItemSelected: {
    backgroundColor: '#F0FDFA',
    borderColor: '#0D9488',
    borderWidth: 1,
  },
  itemTitulo: { color: '#0F172A', fontSize: 14, fontWeight: '700' },
  itemSubtitulo: { color: '#64748B', fontSize: 12, marginTop: 2 },
  itemValor: { color: '#059669', fontSize: 14, fontWeight: '700' },
  itemStatus: { color: '#475569', fontSize: 12, marginTop: 2 },
  bottomActionsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 14 },
  btnAcaoFull: {
    flex: 1,
    minWidth: 170,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 8,
    alignItems: 'center',
  },
  btnVerde: { backgroundColor: '#059669' },
  btnOliva: { backgroundColor: '#0D9488' },
  btnAzul: { backgroundColor: '#2563EB' },
  btnVermelho: { backgroundColor: '#DC2626' },
  btnDisabled: { opacity: 0.45 },
  btnBrancoTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 13 },
  btnSubmitCinza: {
    backgroundColor: '#0D9488',
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: 'center',
    marginTop: 8,
  },
  btnSubmitCinzaTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 14 },
  chipsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginBottom: 4 },
  chip: {
    backgroundColor: '#FFFFFF',
    borderRadius: 8,
    paddingVertical: 6,
    paddingHorizontal: 10,
    borderWidth: 1,
    borderColor: '#CBD5E1',
  },
  chipAtivo: { backgroundColor: '#0F172A', borderColor: '#0F172A' },
  chipText: { fontSize: 12, color: '#334155' },
  chipTextAtivo: { color: '#FFFFFF', fontWeight: '700' },
  checkboxRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginVertical: 4 },
  checkboxBox: {
    width: 20,
    height: 20,
    borderRadius: 4,
    borderWidth: 1.5,
    borderColor: '#0D9488',
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkboxChecked: { backgroundColor: '#0D9488' },
  checkboxMark: { color: '#FFFFFF', fontSize: 12, fontWeight: '700' },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(15,23,42,0.55)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 16,
  },
  modalCard: {
    width: '100%',
    maxWidth: 460,
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#CBD5E1',
    padding: 18,
  },
  modalInput: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 8,
    marginBottom: 4,
    fontSize: 13,
    color: '#0F172A',
  },
  modalAcoes: { flexDirection: 'row', justifyContent: 'flex-end', gap: 8, marginTop: 12 },
  btnSecundarioModal: {
    backgroundColor: '#E2E8F0',
    paddingVertical: 10,
    paddingHorizontal: 14,
    borderRadius: 8,
  },
  btnSecundarioModalTexto: { color: '#0F172A', fontWeight: '700', fontSize: 13 },
  btnModalConfirm: { paddingVertical: 10, paddingHorizontal: 14, borderRadius: 8 },
  footer: {
    textAlign: 'center',
    color: '#64748B',
    fontSize: 11,
    marginTop: 22,
    marginBottom: 10,
  },
});
