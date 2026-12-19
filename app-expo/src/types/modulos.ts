export type ModuloId = 'petshop' | 'pilates' | 'psicanalise' | 'pessoal';

export type SubmenuPetShop =
  | 'agenda'
  | 'novo_cadastro'
  | 'cadastros'
  | 'estoque'
  | 'financeiro';

export type SubmenuPilates = 'presenca' | 'mensalidades' | 'matriculas';
export type SubmenuPsicanalise = 'agenda_comprovantes' | 'analisandos' | 'gastos';
export type SubmenuPessoal = 'movimentacoes' | 'conexoes';

export type SubmenuModulo =
  | SubmenuPetShop
  | SubmenuPilates
  | SubmenuPsicanalise
  | SubmenuPessoal;

export interface SubmenuOpcao {
  id: SubmenuModulo;
  label: string;
}

export const SUBMENUS_POR_MODULO: Record<ModuloId, SubmenuOpcao[]> = {
  petshop: [
    { id: 'agenda', label: 'Início & Agenda' },
    { id: 'novo_cadastro', label: 'Novo Cadastro' },
    { id: 'cadastros', label: 'Gerenciar Cadastros' },
    { id: 'estoque', label: 'Estoque & Produtos' },
    { id: 'financeiro', label: 'Financeiro & Gastos' },
  ],
  pilates: [
    { id: 'presenca', label: 'Presença & Reposição' },
    { id: 'mensalidades', label: 'Pagamento Mensal' },
    { id: 'matriculas', label: 'Matrículas & Modalidades' },
  ],
  psicanalise: [
    { id: 'agenda_comprovantes', label: 'Agenda & Comprovantes' },
    { id: 'analisandos', label: 'Analisandos / Pacientes' },
    { id: 'gastos', label: 'Levantamento de Gastos' },
  ],
  pessoal: [
    { id: 'movimentacoes', label: 'Movimentações' },
    { id: 'conexoes', label: 'Conexões Bancárias & Cartões' },
  ],
};

export interface IndicadorCard {
  label: string;
  valor: string;
  detalhe: string;
  destaque?: 'verde' | 'azul' | 'ambar' | 'neutro';
}

export interface ItemListaDemo {
  id: string;
  titulo: string;
  subtitulo: string;
  status: string;
  valor?: string;
  aba?: SubmenuModulo;
}

export interface DadosModulo {
  id: ModuloId;
  nome: string;
  descricao: string;
  corTema: string;
  indicadores: IndicadorCard[];
  atividadesRecentes: ItemListaDemo[];
}