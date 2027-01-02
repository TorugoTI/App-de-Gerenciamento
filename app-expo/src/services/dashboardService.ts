import { gerarItensDemoIniciais, MODULOS_DEMO } from '../mocks/demoData';
import { DadosModulo, IndicadorCard, ModuloId, SyncItem } from '../types/modulos';
import { ENV } from '../config/env';
import {
  buscarItensBackendLocal,
  forcarSyncBackendLocal,
  salvarItemBackendLocal,
} from './localBackendService';
import {
  lerItensBancoLocal,
  limparBancoLocalDemo,
  mesclarItensSync,
  salvarItensBancoLocal,
} from './localDatabaseService';
import {
  enviarItemParaFirestore,
  listarSyncItems,
  salvarCacheLocal,
} from './syncItemsService';

const API_KEY = ENV.SYNC_API_KEY;
const PROJECT_ID = ENV.SYNC_PROJECT_ID;

function formatarBRL(valor: number): string {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  }).format(Number.isFinite(Number(valor)) ? Number(valor) : 0);
}

function textoLimpo(valor: unknown): string {
  return typeof valor === 'string' ? valor.trim() : '';
}

function primeiroTexto(...valores: unknown[]): string {
  for (const v of valores) {
    const s = textoLimpo(v);
    if (s) return s;
  }
  return '';
}

function obterExtra(item: SyncItem): Record<string, unknown> {
  return item.extra && typeof item.extra === 'object'
    ? (item.extra as Record<string, unknown>)
    : {};
}

function formatarContaBancaria(item: SyncItem, extra: Record<string, unknown>): string {
  const banco = primeiroTexto(
    extra.banco_conta,
    extra.instituicao,
    extra.banco,
    extra.conta,
    item.cliente
  );
  const finalConta = primeiroTexto(
    extra.ultimos_digitos,
    extra.final_conta,
    extra.ultimos_4_digitos,
    extra.finalCartao
  );
  if (banco && finalConta) return `${banco} (final ${finalConta})`;
  return banco || (finalConta ? `Conta final ${finalConta}` : '');
}

interface CadastrosIndex {
  tutoresPorId: Map<string, string>;
  petsPorId: Map<string, { nome: string; tutor: string; especie?: string; raca?: string }>;
  alunosPorId: Map<string, string>;
  analisandosPorId: Map<string, string>;
  contasPorId: Map<string, string>;
  resumoCadastros: {
    tutores: string[];
    pets: string[];
    alunos: string[];
    analisandos: string[];
    contas: string[];
  };
}

function construirIndiceCadastros(itens: SyncItem[]): CadastrosIndex {
  const tutoresPorId = new Map<string, string>();
  const petsPorId = new Map<string, { nome: string; tutor: string; especie?: string; raca?: string }>();
  const alunosPorId = new Map<string, string>();
  const analisandosPorId = new Map<string, string>();
  const contasPorId = new Map<string, string>();

  const tutores = new Set<string>();
  const pets = new Set<string>();
  const alunos = new Set<string>();
  const analisandos = new Set<string>();
  const contas = new Set<string>();

  for (const item of itens) {
    const extra = obterExtra(item);
    const rawId = primeiroTexto(item.itemIdOriginal, String(extra.id ?? ''), item.id);
    const tipo = String(item.tipo || '').toLowerCase();

    if (tipo === 'tutor' || tipo.includes('cliente')) {
      const nome = primeiroTexto(item.cliente, extra.tutor_nome, extra.nome);
      if (nome) {
        tutores.add(nome);
        if (rawId) tutoresPorId.set(rawId, nome);
      }
    } else if (tipo === 'pet') {
      const petNome = primeiroTexto(item.pet, extra.pet_nome, extra.nome);
      const tutorNome = primeiroTexto(item.cliente, extra.tutor_nome);
      const especie = primeiroTexto(extra.especie);
      const raca = primeiroTexto(extra.raca);
      const label = [petNome, tutorNome ? `Tutor: ${tutorNome}` : '', [especie, raca].filter(Boolean).join(' ')]
        .filter(Boolean)
        .join(' • ');
      if (label) pets.add(label);
      if (petNome && rawId) {
        petsPorId.set(rawId, { nome: petNome, tutor: tutorNome, especie, raca });
      }
    } else if (tipo.includes('aluno') || tipo.includes('matricula')) {
      const alunoNome = primeiroTexto(extra.aluno_nome, extra.aluno, item.cliente, extra.nome);
      if (alunoNome) {
        alunos.add(alunoNome);
        if (rawId) alunosPorId.set(rawId, alunoNome);
      }
    } else if (tipo.includes('paciente') || tipo.includes('analisando')) {
      const nome = primeiroTexto(extra.paciente_nome, extra.analisando, extra.nome, item.cliente);
      if (nome) {
        analisandos.add(nome);
        if (rawId) analisandosPorId.set(rawId, nome);
      }
    } else if (tipo.includes('conta') || tipo.includes('conexao')) {
      const contaFmt = formatarContaBancaria(item, extra);
      if (contaFmt) {
        contas.add(contaFmt);
        if (rawId) contasPorId.set(rawId, contaFmt);
      }
    }
  }

  return {
    tutoresPorId,
    petsPorId,
    alunosPorId,
    analisandosPorId,
    contasPorId,
    resumoCadastros: {
      tutores: Array.from(tutores),
      pets: Array.from(pets),
      alunos: Array.from(alunos),
      analisandos: Array.from(analisandos),
      contas: Array.from(contas),
    },
  };
}

function montarTituloEsubtitulo(
  modulo: ModuloId,
  item: SyncItem,
  extra: Record<string, unknown>,
  cadastros: CadastrosIndex
): { titulo: string; subtitulo: string } {
  const origemLabel = primeiroTexto(item.origem, extra.origem) || 'local';
  const dataHora = [textoLimpo(item.data), textoLimpo(item.hora)].filter(Boolean).join(' ');

  const tutorId = primeiroTexto(String(extra.tutor_id ?? ''), String(extra.cliente_id ?? ''));
  const petId = primeiroTexto(String(extra.pet_id ?? ''));
  const petRef = petId ? cadastros.petsPorId.get(petId) : undefined;

  const tutorOuCliente = primeiroTexto(
    item.cliente,
    extra.tutor_nome,
    extra.cliente_nome,
    petRef?.tutor,
    tutorId ? cadastros.tutoresPorId.get(tutorId) : '',
    extra.nome
  );
  const pet = primeiroTexto(item.pet, extra.pet_nome, petRef?.nome);

  const alunoId = primeiroTexto(String(extra.aluno_id ?? ''), String(extra.matricula_id ?? ''));
  const aluno = primeiroTexto(
    extra.aluno_nome,
    extra.aluno,
    alunoId ? cadastros.alunosPorId.get(alunoId) : '',
    item.cliente,
    extra.nome
  );

  const analisandoId = primeiroTexto(String(extra.paciente_id ?? ''), String(extra.analisando_id ?? ''));
  const analisando = primeiroTexto(
    extra.paciente_nome,
    extra.analisando,
    analisandoId ? cadastros.analisandosPorId.get(analisandoId) : '',
    extra.nome,
    item.cliente
  );

  const servico = primeiroTexto(
    item.servico,
    extra.servico,
    extra.modalidade,
    extra.tipo_aula,
    extra.descricao
  );

  let titulo = item.tipo;

  if (modulo === 'petshop') {
    if (String(item.tipo || '') === 'tutor') {
      const tel = primeiroTexto(extra.telefone);
      titulo = [tutorOuCliente, tel].filter(Boolean).join(' • ') || item.tipo;
    } else if (String(item.tipo || '') === 'pet') {
      const infoPet = [primeiroTexto(extra.especie), primeiroTexto(extra.raca)].filter(Boolean).join(' ');
      titulo =
        [pet, infoPet, tutorOuCliente ? `Tutor: ${tutorOuCliente}` : '']
          .filter(Boolean)
          .join(' • ') || item.tipo;
    } else {
      const quemAgendou = [tutorOuCliente, pet ? `Pet: ${pet}` : ''].filter(Boolean).join(' • ');
      titulo = [quemAgendou, servico].filter(Boolean).join(' — ') || item.tipo;
    }
  } else if (modulo === 'pilates') {
    const modalidade = primeiroTexto(extra.tipo_aula, extra.tipo_modalidade, extra.modalidade, item.servico);
    titulo =
      [aluno ? `Aluno: ${aluno}` : '', modalidade].filter(Boolean).join(' • ') || item.tipo;
  } else if (modulo === 'psicanalise') {
    const modalidade = primeiroTexto(extra.modalidade, item.servico);
    titulo =
      [analisando ? `Analisando: ${analisando}` : '', modalidade]
        .filter(Boolean)
        .join(' • ') || item.tipo;
  } else if (modulo === 'pessoal') {
    const contaId = primeiroTexto(String(extra.conta_id ?? ''), String(extra.banco_id ?? ''));
    const conta =
      formatarContaBancaria(item, extra) ||
      (contaId ? cadastros.contasPorId.get(contaId) || '' : '');
    const descricao = primeiroTexto(extra.descricao, item.servico);
    if (String(item.tipo || '').includes('conta') || String(item.tipo || '').includes('conexao')) {
      titulo = conta ? `Banco/Conta: ${conta}` : descricao || item.tipo;
    } else if (String(item.tipo || '').includes('gasto_mensal')) {
      const cat = primeiroTexto(extra.categoria);
      const dia = extra.dia_vencimento ? `Dia ${String(extra.dia_vencimento).padStart(2, '0')}` : '';
      titulo = [descricao || 'Gasto Mensal', cat, dia].filter(Boolean).join(' • ');
    } else {
      titulo =
        [descricao || 'Movimentação', conta ? `Banco/Conta: ${conta}` : '']
          .filter(Boolean)
          .join(' • ') || item.tipo;
    }
  }

  const detalhesExtras: string[] = [];
  if (modulo === 'petshop') {
    const pgto = primeiroTexto(item.pagamento, item.pgto, extra.forma_pagamento, extra.pagamento);
    if (pgto) detalhesExtras.push(`Pgto: ${pgto}`);
  } else if (modulo === 'pessoal') {
    const meio = primeiroTexto(extra.meio_pagamento, item.pagamento, item.pgto);
    if (meio) detalhesExtras.push(meio);
    const categoria = primeiroTexto(extra.categoria);
    if (categoria) detalhesExtras.push(categoria);
  } else if (modulo === 'pilates') {
    const obs = primeiroTexto(item.observacao, extra.observacao);
    if (obs) detalhesExtras.push(obs);
  } else if (modulo === 'psicanalise') {
    const pgto = primeiroTexto(item.pagamento, item.pgto, extra.forma_pagamento);
    if (pgto) detalhesExtras.push(`Pgto: ${pgto}`);
    const sessaoSt = primeiroTexto(extra.status_sessao);
    if (sessaoSt) detalhesExtras.push(sessaoSt);
  }

  const complemento =
    detalhesExtras.length > 0
      ? `${detalhesExtras.join(' • ')} • Origem: ${origemLabel}`
      : `Origem: ${origemLabel}`;

  const subtitulo = dataHora ? `${dataHora} • ${complemento}` : complemento;

  return { titulo, subtitulo };
}

function hojeISOLocal(): string {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

function isAtendimentoConcluido(item: SyncItem): boolean {
  const st = String(item.status || '').trim().toLowerCase();
  return st === 'concluído' || st === 'concluido';
}

function isAtendimentoFuturoAgendado(item: SyncItem, hoje: string): boolean {
  if (isAtendimentoConcluido(item)) return false;
  const st = String(item.status || '').trim().toLowerCase();
  if (st === 'cancelado') return false;
  const data = textoLimpo(item.data);
  if (data && /^\d{4}-\d{2}-\d{2}$/.test(data) && data < hoje) {
    return false;
  }
  return true;
}

function montarIndicadoresELista(
  modulo: ModuloId,
  itens: SyncItem[],
  ultimoSync?: string | null,
  origem: DadosModulo['origem'] = 'desktop_local'
): DadosModulo {
  const base = MODULOS_DEMO[modulo];
  const ativos = itens.filter((i) => !i.excluido && (!i.modulo || i.modulo === modulo));
  const cadastros = construirIndiceCadastros(ativos);
  const hoje = hojeISOLocal();
  const mesAtual = hoje.slice(0, 7);

  let indicadores: IndicadorCard[];
  let itensParaLista: SyncItem[] = ativos;

  if (modulo === 'pilates') {
    const alunos = ativos.filter((i) => {
      const t = String(i.tipo || '').toLowerCase();
      const extra = obterExtra(i);
      const ativoFlag = extra.ativo === undefined ? 1 : Number(extra.ativo);
      return (t.includes('aluno') || t.includes('matricula')) && ativoFlag !== 0;
    });
    const mensalidades = ativos.filter((i) => String(i.tipo || '').includes('mensalidade'));
    const presencas = ativos.filter((i) => String(i.tipo || '').includes('presenca'));

    const pagasMes = mensalidades.filter((i) => {
      const extra = obterExtra(i);
      const comp = String(extra.competencia || textoLimpo(i.data).slice(0, 7));
      return String(i.status || '').trim().toLowerCase() === 'pago' && comp === mesAtual;
    });
    const abertas = mensalidades.filter(
      (i) => String(i.status || '').trim().toLowerCase() !== 'pago'
    );

    const faltasJust = presencas.filter(
      (i) => String(i.status || '').trim() === 'Falta Justificada'
    ).length;
    const reposicoesFeitas = presencas.filter((i) => {
      const extra = obterExtra(i);
      const st = String(i.status || '').trim();
      return Boolean(Number(extra.eh_reposicao || 0)) || st === 'Reposição Concluída';
    }).length;
    const repPendentes = Math.max(0, faltasJust - reposicoesFeitas);

    const nomesAlunos = cadastros.resumoCadastros.alunos.slice(0, 3).join(', ');

    indicadores = [
      {
        label: 'Alunos Ativos',
        valor: String(alunos.length),
        detalhe: nomesAlunos ? `Alunos: ${nomesAlunos}` : 'Matrículas ativas',
        destaque: 'verde',
      },
      {
        label: 'Mensalidades Pagas (Mês)',
        valor: formatarBRL(pagasMes.reduce((s, i) => s + Number(i.valor || 0), 0)),
        detalhe: `${pagasMes.length} paga(s) em ${mesAtual}`,
        destaque: 'azul',
      },
      {
        label: 'Mensalidades em Aberto',
        valor: formatarBRL(abertas.reduce((s, i) => s + Number(i.valor || 0), 0)),
        detalhe: `${abertas.length} pendente(s)`,
        destaque: 'ambar',
      },
      {
        label: 'Reposições Pendentes',
        valor: `${repPendentes} aula(s)`,
        detalhe: ultimoSync ? `Sync: ${ultimoSync.slice(11, 19)}` : 'Saldo automático',
        destaque: 'neutro',
      },
    ];

    itensParaLista = [...ativos].sort((a, b) =>
      `${b.data || ''} ${b.hora || ''}`.localeCompare(`${a.data || ''} ${a.hora || ''}`)
    );
  } else if (modulo === 'psicanalise') {
    const sessoes = ativos.filter(
      (i) => String(i.tipo || '').includes('sessao') || String(i.tipo || '') === 'atendimento'
    );
    const gastos = ativos.filter(
      (i) => String(i.tipo || '') === 'gasto' || String(i.tipo || '') === 'financeiro'
    );

    const verificados = sessoes.filter((i) => {
      const extra = obterExtra(i);
      const stPgto = String(extra.status_pagamento || i.status || '').trim().toLowerCase();
      return stPgto === 'verificado';
    });
    const aguardando = sessoes.filter((i) => !verificados.includes(i));

    const totalVerificado = verificados.reduce((s, i) => s + Number(i.valor || 0), 0);
    const totalAguardando = aguardando.reduce((s, i) => s + Number(i.valor || 0), 0);
    const totalGastos = gastos.reduce((s, i) => s + Number(i.valor || 0), 0);
    const nomesAnalisandos = cadastros.resumoCadastros.analisandos.slice(0, 3).join(', ');

    indicadores = [
      {
        label: 'Ganhos Verificados',
        valor: formatarBRL(totalVerificado),
        detalhe: nomesAnalisandos ? `Analisandos: ${nomesAnalisandos}` : `${verificados.length} sessão(ões)`,
        destaque: 'verde',
      },
      {
        label: 'Aguardando Comprovante',
        valor: formatarBRL(totalAguardando),
        detalhe: `${aguardando.length} pendente(s)`,
        destaque: 'ambar',
      },
      {
        label: 'Gastos da Clínica',
        valor: formatarBRL(totalGastos),
        detalhe: `${gastos.length} lançamento(s)`,
        destaque: 'neutro',
      },
      {
        label: 'Saldo Líquido',
        valor: formatarBRL(totalVerificado - totalGastos),
        detalhe: ultimoSync ? `Sync: ${ultimoSync.slice(11, 19)}` : 'Verificados - gastos',
        destaque: 'azul',
      },
    ];

    itensParaLista = [...ativos].sort((a, b) =>
      `${b.data || ''} ${b.hora || ''}`.localeCompare(`${a.data || ''} ${a.hora || ''}`)
    );
  } else if (modulo === 'pessoal') {
    const contas = ativos.filter(
      (i) => String(i.tipo || '').includes('conta') || String(i.tipo || '').includes('conexao')
    );
    const movs = ativos.filter(
      (i) => String(i.tipo || '').includes('movimentacao') || String(i.tipo || '') === 'financeiro'
    );
    const gastosMensais = ativos.filter((i) =>
      String(i.tipo || '').includes('gasto_mensal')
    );
    const gastosMensaisMes = gastosMensais.filter((i) => {
      const extra = obterExtra(i);
      const comp = String(extra.competencia || textoLimpo(i.data).slice(0, 7));
      return !comp || comp === mesAtual;
    });
    const listaMensaisCalc = gastosMensaisMes.length > 0 ? gastosMensaisMes : gastosMensais;

    const entradas = movs.filter((i) => String(i.status || '').trim().toLowerCase() === 'entrada');
    const saidasCartao = movs.filter((i) => {
      const extra = obterExtra(i);
      const isEntrada = String(i.status || '').trim().toLowerCase() === 'entrada';
      const meio = String(extra.meio_pagamento || i.pagamento || i.pgto || '').trim().toLowerCase();
      return !isEntrada && meio.includes('cartão de crédito');
    });
    const saidasConta = movs.filter((i) => {
      const isEntrada = String(i.status || '').trim().toLowerCase() === 'entrada';
      return !isEntrada && !saidasCartao.includes(i);
    });

    const totalEntradas = entradas.reduce((s, i) => s + Math.abs(Number(i.valor || 0)), 0);
    const totalSaidasConta = saidasConta.reduce((s, i) => s + Math.abs(Number(i.valor || 0)), 0);
    const totalFaturaCartao = saidasCartao.reduce((s, i) => s + Math.abs(Number(i.valor || 0)), 0);
    const totalGastosMensais = listaMensaisCalc.reduce(
      (s, i) => s + Math.abs(Number(i.valor || 0)),
      0
    );
    const totalSai = totalGastosMensais + totalSaidasConta + totalFaturaCartao;
    const balanco = totalEntradas - totalSai;
    const saldoContas = contas.reduce((s, i) => s + Number(i.valor || 0), 0);

    indicadores = [
      {
        label: 'Entradas (Entra)',
        valor: formatarBRL(totalEntradas),
        detalhe: `${entradas.length} entrada(s) • Contas: ${formatarBRL(saldoContas)}`,
        destaque: 'verde',
      },
      {
        label: 'Saídas + Gastos Mensais (Sai)',
        valor: formatarBRL(totalSai),
        detalhe: `Fixos: ${formatarBRL(totalGastosMensais)} • Outros: ${formatarBRL(totalSaidasConta + totalFaturaCartao)}`,
        destaque: 'neutro',
      },
      {
        label: 'Fatura Cartão Crédito',
        valor: formatarBRL(totalFaturaCartao),
        detalhe: `${saidasCartao.length} compra(s) no crédito`,
        destaque: 'ambar',
      },
      {
        label: balanco >= 0 ? 'Balanço (Sobra)' : 'Balanço (Falta)',
        valor: `${balanco >= 0 ? 'SOBRA ' : 'FALTA '}${formatarBRL(Math.abs(balanco))}`,
        detalhe: balanco >= 0 ? 'Saldo positivo no orçamento' : 'Despesas superam entradas',
        destaque: balanco >= 0 ? 'verde' : 'ambar',
      },
    ];

    itensParaLista = [...ativos].sort((a, b) =>
      `${b.data || ''}`.localeCompare(`${a.data || ''}`)
    );
  } else {
    const atendimentos = ativos.filter((i) => String(i.tipo || '') === 'atendimento');
    const agendados = atendimentos.filter((i) => isAtendimentoFuturoAgendado(i, hoje));
    const concluidos = atendimentos.filter((i) => isAtendimentoConcluido(i));
    const resumoClientesPets = [
      cadastros.resumoCadastros.tutores.length
        ? `Tutores: ${cadastros.resumoCadastros.tutores.slice(0, 2).join(', ')}`
        : '',
      cadastros.resumoCadastros.pets.length
        ? `Pets: ${cadastros.resumoCadastros.pets.length}`
        : '',
    ]
      .filter(Boolean)
      .join(' • ');

    indicadores = [
      {
        label: 'Faturamento Previsto (Futuro)',
        valor: formatarBRL(agendados.reduce((s, i) => s + Number(i.valor || 0), 0)),
        detalhe: `${agendados.length} agendado(s)`,
        destaque: 'verde',
      },
      {
        label: 'Concluídos (Financeiro)',
        valor: formatarBRL(concluidos.reduce((s, i) => s + Number(i.valor || 0), 0)),
        detalhe: `${concluidos.length} finalizado(s)`,
        destaque: 'azul',
      },
      {
        label: 'Total de registros',
        valor: String(ativos.length),
        detalhe: resumoClientesPets || (ultimoSync ? `Sync: ${ultimoSync.slice(11, 19)}` : 'Banco local ativo'),
        destaque: 'neutro',
      },
    ];

    const outrosItens = ativos.filter((i) => String(i.tipo || '') !== 'atendimento');
    const agendadosOrdenados = [...agendados].sort((a, b) =>
      `${a.data || ''} ${a.hora || ''}`.localeCompare(`${b.data || ''} ${b.hora || ''}`)
    );
    itensParaLista = [...agendadosOrdenados, ...outrosItens];
  }

  const labelOrigem =
    origem === 'demo'
      ? 'Modo Demonstração Interativo • Portfólio Online'
      : origem === 'desktop_local'
        ? 'Sincronizado em tempo real (.exe + Pasta Local + Nuvem)'
        : origem === 'nuvem'
          ? 'Sincronizado via Nuvem (Firestore) + Pasta Local'
          : 'Banco de Dados Local (offline — sincronizará quando conectar)';

  return {
    ...base,
    origem,
    ultimoSync: ultimoSync ?? null,
    descricao: ultimoSync && origem !== 'demo'
      ? `${labelOrigem} • ${ultimoSync.slice(11, 19)}`
      : labelOrigem,
    indicadores,
    itens: ativos,
    atividadesRecentes: itensParaLista.map((item) => {
      const extra = obterExtra(item);
      const { titulo, subtitulo } = montarTituloEsubtitulo(modulo, item, extra, cadastros);
      const statusExibicao =
        modulo === 'psicanalise' && String(item.tipo || '').includes('sessao')
          ? [
              textoLimpo(extra.status_sessao) || 'Agendada',
              textoLimpo(extra.status_pagamento) || item.status || 'Pendente',
            ].join(' • ')
          : item.status || 'pendente';
      return {
        id: item.id,
        titulo,
        subtitulo,
        status: statusExibicao,
        valor: item.valor ? formatarBRL(item.valor) : undefined,
        aba: item.aba as DadosModulo['atividadesRecentes'][number]['aba'],
      };
    }),
  };
}

export async function resetarDadosDemo(): Promise<void> {
  await limparBancoLocalDemo();
  for (const mod of ['petshop', 'pilates', 'psicanalise', 'pessoal'] as ModuloId[]) {
    const iniciais = gerarItensDemoIniciais(mod);
    await salvarItensBancoLocal('demo', mod, iniciais);
    salvarCacheLocal('demo', mod, iniciais);
  }
}

export async function carregarDadosModulo(
  modulo: ModuloId,
  uid: string,
  codigoUsuario?: string,
  idToken?: string
): Promise<DadosModulo> {
  void codigoUsuario;

  if (uid === 'demo' || uid === 'default') {
    let demoItems = await lerItensBancoLocal('demo', modulo);
    if (demoItems.length === 0) {
      demoItems = gerarItensDemoIniciais(modulo);
      await salvarItensBancoLocal('demo', modulo, demoItems);
    }
    salvarCacheLocal('demo', modulo, demoItems);
    return montarIndicadoresELista(modulo, demoItems, new Date().toISOString(), 'demo');
  }

  const locais = await lerItensBancoLocal(uid, modulo);

  const [exeRes, nuvemRes] = await Promise.allSettled([
    buscarItensBackendLocal(modulo),
    API_KEY && PROJECT_ID
      ? listarSyncItems(uid, modulo, idToken, true)
      : Promise.resolve<SyncItem[]>([]),
  ]);

  const exeOk =
    exeRes.status === 'fulfilled' &&
    exeRes.value !== null &&
    exeRes.value.status === 'ok' &&
    (!exeRes.value.uid || exeRes.value.uid === uid);
  const itensExe: SyncItem[] = exeOk ? exeRes.value!.itens || [] : [];

  const nuvemOk = nuvemRes.status === 'fulfilled' && Boolean(API_KEY && PROJECT_ID);
  const itensNuvem: SyncItem[] = nuvemOk ? nuvemRes.value || [] : [];

  let mesclados = mesclarItensSync(locais, itensExe);
  mesclados = mesclarItensSync(mesclados, itensNuvem);

  const mapaExe = new Map(itensExe.map((i) => [i.id, i]));
  const mapaNuvem = new Map(itensNuvem.map((i) => [i.id, i]));

  for (const item of mesclados) {
    const tsItem = Date.parse(item.atualizadoEm || '') || 0;
    if (exeOk) {
      const noExe = mapaExe.get(item.id);
      const tsExe = noExe ? Date.parse(noExe.atualizadoEm || '') || 0 : -1;
      if (!noExe && !item.excluido && item.origem !== 'exe') {
        void salvarItemBackendLocal(modulo, item);
      } else if (noExe && tsItem > tsExe && item.origem !== 'exe') {
        void salvarItemBackendLocal(modulo, item);
      }
    }
    if (nuvemOk) {
      const naNuvem = mapaNuvem.get(item.id);
      const tsNuvem = naNuvem ? Date.parse(naNuvem.atualizadoEm || '') || 0 : -1;
      if ((!naNuvem && !item.excluido) || (naNuvem && tsItem > tsNuvem)) {
        void enviarItemParaFirestore(uid, modulo, item, idToken);
      }
    }
  }

  await salvarItensBancoLocal(uid, modulo, mesclados);
  salvarCacheLocal(uid, modulo, mesclados);

  const origem: DadosModulo['origem'] = exeOk
    ? 'desktop_local'
    : nuvemOk
      ? 'nuvem'
      : 'cache';
  const ultimoSync =
    (exeOk ? exeRes.value?.ultimo_sync : null) ||
    mesclados[0]?.atualizadoEm ||
    new Date().toISOString();

  return montarIndicadoresELista(modulo, mesclados, ultimoSync, origem);
}

export async function sincronizarAgoraLocal(modulo?: ModuloId): Promise<boolean> {
  return forcarSyncBackendLocal(modulo);
}
