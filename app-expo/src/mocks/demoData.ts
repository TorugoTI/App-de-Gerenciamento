import { DadosModulo, ModuloId } from '../types/modulos';

export const MODULOS_ORDER: ModuloId[] = [
  'petshop',
  'pilates',
  'psicanalise',
  'pessoal',
];

export const MODULOS_DEMO: Record<ModuloId, DadosModulo> = {
  petshop: {
    id: 'petshop',
    nome: 'Pet Shop & Clínica',
    descricao: 'Faturamento Previsto (Futuro): R$ 330,00 • Modo Demonstração',
    corTema: '#8CA485',
    indicadores: [
      { label: 'Faturamento Previsto', valor: 'R$ 330,00', detalhe: '3 agendamentos', destaque: 'verde' },
      { label: 'Agendamentos', valor: '3', detalhe: '18/12 a 25/12/2026', destaque: 'azul' },
      { label: 'Estoque Crítico', valor: '2 itens', detalhe: 'Shampoo neutro e ração', destaque: 'ambar' },
      { label: 'Cadastros Ativos', valor: '1', detalhe: 'Carlos Silva / Rex', destaque: 'neutro' },
    ],
    atividadesRecentes: [
      { id: '1', aba: 'agenda', titulo: 'Carlos Silva • Rex', subtitulo: 'Banho e Tosa • 2026-12-18 às 14:00', status: 'Agendado', valor: 'R$ 90,00' },
      { id: '2', aba: 'agenda', titulo: 'Carlos Silva • Rex', subtitulo: 'Consulta • 2026-12-19 às 15:30', status: 'Agendado', valor: 'R$ 150,00' },
      { id: '3', aba: 'agenda', titulo: 'Carlos Silva • Rex', subtitulo: 'Banho e Tosa • 2026-12-25 às 14:00', status: 'Agendado', valor: 'R$ 90,00' },
      { id: '4', aba: 'novo_cadastro', titulo: 'Modelo de Cadastro Rápido', subtitulo: 'Tutor + Pet + Serviço/Valor (edição completa no .exe)', status: 'Disponível' },
      { id: '5', aba: 'cadastros', titulo: 'Carlos Silva', subtitulo: 'Pet: Rex (Canino) • Contato cadastrado', status: 'Ativo' },
      { id: '6', aba: 'estoque', titulo: 'Shampoo Neutro 5L', subtitulo: 'Estoque baixo • Reposição recomendada', status: 'Crítico', valor: 'R$ 65,00' },
      { id: '7', aba: 'financeiro', titulo: 'Previsão de Serviços', subtitulo: '3 atendimentos pendentes de pagamento', status: 'Pendente', valor: 'R$ 330,00' },
    ],
  },
  pilates: {
    id: 'pilates',
    nome: 'Estúdio de Pilates',
    descricao: 'Matrículas, Mensalidades, Presença & Reposições • Modo Demonstração',
    corTema: '#8CA485',
    indicadores: [
      { label: 'Alunos Ativos', valor: '2', detalhe: 'Solo e Aparelho', destaque: 'verde' },
      { label: 'Mensalidades Pagas', valor: 'R$ 320,00', detalhe: 'Mês atual', destaque: 'verde' },
      { label: 'Mensalidades em Aberto', valor: 'R$ 280,00', detalhe: 'Aguardando baixa', destaque: 'ambar' },
      { label: 'Reposições Pendentes', valor: '1 aula(s)', detalhe: 'Saldo automático', destaque: 'azul' },
    ],
    atividadesRecentes: [
      { id: '1', aba: 'presenca', titulo: 'Lucas', subtitulo: '2026-12-18 • 09:00 • Solo', status: 'Falta (Reposição)', valor: '1 aula' },
      { id: '2', aba: 'presenca', titulo: 'Fernanda Lima', subtitulo: '2026-12-18 • 08:00 • Aparelho', status: 'Presente', valor: 'Reformer' },
      { id: '3', aba: 'mensalidades', titulo: 'Plano Mensal — Turma Manhã', subtitulo: 'Parcelas quitadas no período', status: 'Pago', valor: 'R$ 320,00' },
      { id: '4', aba: 'mensalidades', titulo: 'Plano Mensal — Em Aberto', subtitulo: 'Vencimento em aberto', status: 'Pendente', valor: 'R$ 280,00' },
      { id: '5', aba: 'matriculas', titulo: 'Fernanda Lima • Aparelho', subtitulo: 'Matrícula ativa • 2x/semana', status: 'Ativa' },
      { id: '6', aba: 'matriculas', titulo: 'Lucas • Solo', subtitulo: 'Matrícula ativa • Reposição pendente', status: 'Ativa' },
    ],
  },
  psicanalise: {
    id: 'psicanalise',
    nome: 'Clínica de Psicanálise',
    descricao: 'Agenda, Pacientes & Financeiro • Modo Demonstração',
    corTema: '#8CA485',
    indicadores: [
      { label: 'Ganhos Verificados', valor: 'R$ 180,00', detalhe: 'Comprovante validado', destaque: 'verde' },
      { label: 'Aguardando Comprovante', valor: 'R$ 200,00', detalhe: '1 sessão pendente', destaque: 'ambar' },
      { label: 'Gastos da Clínica', valor: 'R$ 650,00', detalhe: 'Despesas do período', destaque: 'neutro' },
      { label: 'Saldo Líquido', valor: 'R$ -470,00', detalhe: 'Verificados - gastos', destaque: 'ambar' },
    ],
    atividadesRecentes: [
      { id: '1', aba: 'agenda_comprovantes', titulo: 'Mariana Costa', subtitulo: '2026-12-18 • 10:00 • Presencial • Pix', status: 'Verificado', valor: 'R$ 180,00' },
      { id: '2', aba: 'agenda_comprovantes', titulo: 'Rafael', subtitulo: '2026-12-19 • 16:00 • Online • Pix', status: 'Aguardando comprovante', valor: 'R$ 200,00' },
      { id: '3', aba: 'analisandos', titulo: 'Mariana Costa', subtitulo: 'Atendimento Presencial', status: 'Ativo' },
      { id: '4', aba: 'analisandos', titulo: 'Rafael', subtitulo: 'Atendimento Online', status: 'Ativo' },
      { id: '5', aba: 'gastos', titulo: 'Despesas Operacionais da Clínica', subtitulo: 'Consolidado do levantamento', status: 'Registrado', valor: '- R$ 650,00' },
    ],
  },
  pessoal: {
    id: 'pessoal',
    nome: 'Contador Pessoal',
    descricao: 'Fluxo Bancário, Cartão & Organização Financeira • Modo Demonstração',
    corTema: '#8CA485',
    indicadores: [
      { label: 'Entradas (Banco / PIX)', valor: 'R$ 6.500,00', detalhe: 'Nubank', destaque: 'verde' },
      { label: 'Saídas (Conta / Débito)', valor: 'R$ 620,00', detalhe: 'Itaú • Moradia', destaque: 'neutro' },
      { label: 'Fatura Cartão Crédito', valor: 'R$ 480,50', detalhe: 'Nubank • Alimentação', destaque: 'ambar' },
      { label: 'Saldo Consolidado', valor: 'R$ 7.350,00', detalhe: 'Contas integradas', destaque: 'verde' },
    ],
    atividadesRecentes: [
      { id: '1', aba: 'movimentacoes', titulo: 'Recebimento / Salário', subtitulo: 'Nubank • PIX • 2026-12-18', status: 'Entrada', valor: '+ R$ 6.500,00' },
      { id: '2', aba: 'movimentacoes', titulo: 'Condomínio', subtitulo: 'Itaú • Débito / PIX • Moradia', status: 'Saída', valor: '- R$ 620,00' },
      { id: '3', aba: 'movimentacoes', titulo: 'Supermercado', subtitulo: 'Nubank • Cartão de Crédito • 1/1', status: 'Saída', valor: '- R$ 480,50' },
      { id: '4', aba: 'conexoes', titulo: 'Itaú (9012)', subtitulo: 'Conta corrente / Débito', status: 'Conectada' },
      { id: '5', aba: 'conexoes', titulo: 'Nubank', subtitulo: 'Conta / Cartão de Crédito', status: 'Conectada' },
    ],
  },
};