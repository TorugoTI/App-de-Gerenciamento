import { DadosModulo, ModuloId } from '../types/modulos';

export const MODULOS_ORDER: ModuloId[] = ['petshop', 'pilates', 'psicanalise', 'pessoal'];

export const MODULOS_DEMO: Record<ModuloId, DadosModulo> = {
  petshop: {
    id: 'petshop',
    nome: 'Pet Shop & Clínica',
    descricao: 'Tutores, pets, agendamentos, serviços, estoque e fluxo financeiro.',
    corTema: '#0ea5e9',
    indicadores: [
      { label: 'Atendimentos Hoje', valor: '18', detalhe: '4 em andamento agora', destaque: 'azul' },
      { label: 'Faturamento (Mês)', valor: 'R$ 14.850', detalhe: '+12% vs mês anterior', destaque: 'verde' },
      { label: 'Estoque Crítico', valor: '3 itens', detalhe: 'Repor ração e shampoo', destaque: 'ambar' },
      { label: 'Tutores Ativos', valor: '142', detalhe: '8 novos esta semana', destaque: 'neutro' },
    ],
    atividadesRecentes: [
      { id: '1', titulo: 'Thor (Golden Retriever)', subtitulo: 'Banho + Tosa Higiênica • Tutor: Carlos M.', status: 'Em atendimento', valor: 'R$ 120,00' },
      { id: '2', titulo: 'Luna (SRD)', subtitulo: 'Consulta Veterinária • Tutora: Ana P.', status: 'Concluído', valor: 'R$ 180,00' },
      { id: '3', titulo: 'Max (Bulldog)', subtitulo: 'Vacina V10 • Tutor: Rafael S.', status: 'Agendado 15:30', valor: 'R$ 95,00' },
    ],
  },
  pilates: {
    id: 'pilates',
    nome: 'Pilates & Estúdio',
    descricao: 'Matrículas (Solo/Aparelho), pagamentos mensais, chamada e reposições.',
    corTema: '#10b981',
    indicadores: [
      { label: 'Alunos Ativos', valor: '46', detalhe: '2 matrículas novas', destaque: 'verde' },
      { label: 'Aulas Hoje', valor: '12', detalhe: '92% de ocupação', destaque: 'azul' },
      { label: 'Reposições Pendentes', valor: '5', detalhe: 'Saldo automático', destaque: 'ambar' },
      { label: 'Mensalidades em Dia', valor: '94%', detalhe: '3 a vencer em 5 dias', destaque: 'neutro' },
    ],
    atividadesRecentes: [
      { id: '1', titulo: 'Turma 08:00 — Aparelho', subtitulo: '4/4 alunos confirmados', status: 'Realizada' },
      { id: '2', titulo: 'Mariana L.', subtitulo: 'Reposição agendada • Solo', status: 'Confirmada' },
      { id: '3', titulo: 'Turma 18:00 — Aparelho', subtitulo: '3/4 vagas preenchidas', status: 'Agendada' },
    ],
  },
  psicanalise: {
    id: 'psicanalise',
    nome: 'Psicanálise & Psicologia',
    descricao: 'Analisandos, sessões presenciais/online, comprovantes com hash e financeiro.',
    corTema: '#8b5cf6',
    indicadores: [
      { label: 'Sessões na Semana', valor: '24', detalhe: '16 presenciais • 8 online', destaque: 'azul' },
      { label: 'Analisandos Ativos', valor: '19', detalhe: 'Registros criptografados', destaque: 'verde' },
      { label: 'Comprovantes', valor: '18/19', detalhe: 'Verificados com hash SHA-256', destaque: 'neutro' },
      { label: 'Receita (Mês)', valor: 'R$ 11.400', detalhe: 'Despesas: R$ 1.850', destaque: 'verde' },
    ],
    atividadesRecentes: [
      { id: '1', titulo: 'Sessão 10:00 — Online', subtitulo: 'Paciente #A14 (Sigiloso)', status: 'Concluída', valor: 'R$ 220,00' },
      { id: '2', titulo: 'Sessão 14:00 — Presencial', subtitulo: 'Paciente #B07 (Sigiloso)', status: 'Confirmada', valor: 'R$ 250,00' },
      { id: '3', titulo: 'Sessão 16:30 — Online', subtitulo: 'Paciente #C03 (Sigiloso)', status: 'Aguardando link', valor: 'R$ 220,00' },
    ],
  },
  pessoal: {
    id: 'pessoal',
    nome: 'Contador Pessoal & Finanças',
    descricao: 'Contas bancárias, cartões, importação CSV, entradas, saídas e faturas.',
    corTema: '#f59e0b',
    indicadores: [
      { label: 'Saldo Consolidado', valor: 'R$ 8.420', detalhe: '3 contas bancárias', destaque: 'verde' },
      { label: 'Entradas (Mês)', valor: 'R$ 9.500', detalhe: 'Fixas + variáveis', destaque: 'azul' },
      { label: 'Saídas (Mês)', valor: 'R$ 4.180', detalhe: 'Dentro da meta', destaque: 'neutro' },
      { label: 'Fatura Cartão', valor: 'R$ 1.640', detalhe: 'Fecha em 6 dias', destaque: 'ambar' },
    ],
    atividadesRecentes: [
      { id: '1', titulo: 'Importação Extrato CSV', subtitulo: 'Nubank • 34 lançamentos', status: 'Sincronizado' },
      { id: '2', titulo: 'Energia Elétrica', subtitulo: 'Débito automático • Conta Fixa', status: 'Pago', valor: '- R$ 218,40' },
      { id: '3', titulo: 'Recebimento Projeto', subtitulo: 'PIX • Entrada variável', status: 'Recebido', valor: '+ R$ 3.200,00' },
    ],
  },
};
