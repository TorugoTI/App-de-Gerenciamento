export type ModuloId = 'petshop' | 'pilates' | 'psicanalise' | 'pessoal';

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
}

export interface DadosModulo {
  id: ModuloId;
  nome: string;
  descricao: string;
  corTema: string;
  indicadores: IndicadorCard[];
  atividadesRecentes: ItemListaDemo[];
}
