export function formatCPF(valor: string): string {
  const digitos = valor.replace(/\D/g, '').slice(0, 11);
  if (digitos.length <= 3) return digitos;
  if (digitos.length <= 6) {
    return `${digitos.slice(0, 3)}.${digitos.slice(3)}`;
  }
  if (digitos.length <= 9) {
    return `${digitos.slice(0, 3)}.${digitos.slice(3, 6)}.${digitos.slice(6)}`;
  }
  return `${digitos.slice(0, 3)}.${digitos.slice(3, 6)}.${digitos.slice(6, 9)}-${digitos.slice(9)}`;
}

export function isCPFValido(cpf: string): boolean {
  const digitos = cpf.replace(/\D/g, '');
  if (!digitos) return true;
  return digitos.length === 11;
}

export function formatTelefone(valor: string): string {
  const digitos = valor.replace(/\D/g, '').slice(0, 11);
  if (digitos.length === 0) return '';
  if (digitos.length <= 2) return `(${digitos}`;
  if (digitos.length <= 6) {
    return `(${digitos.slice(0, 2)}) ${digitos.slice(2)}`;
  }
  if (digitos.length <= 10) {
    return `(${digitos.slice(0, 2)}) ${digitos.slice(2, 6)}-${digitos.slice(6)}`;
  }
  return `(${digitos.slice(0, 2)}) ${digitos.slice(2, 7)}-${digitos.slice(7)}`;
}

export function isTelefoneValido(telefone: string): boolean {
  const digitos = telefone.replace(/\D/g, '');
  if (!digitos) return true;
  return digitos.length === 10 || digitos.length === 11;
}

/**
 * Mascara de moeda BRL baseada em centavos.
 * - Nunca permite letras ou mais de 2 casas decimais.
 * - Sempre mantem o prefixo "R$ " mesmo quando o usuario apaga tudo.
 * - Formata separador de milhar (ex.: R$ 1.250,50).
 */
export function formatMoedaBRL(valor: string): string {
  const digitos = valor.replace(/\D/g, '').slice(0, 11);
  const centavos = digitos ? parseInt(digitos, 10) : 0;
  const reaisInteiros = Math.floor(centavos / 100);
  const restoCentavos = String(centavos % 100).padStart(2, '0');
  const inteiroFormatado = String(reaisInteiros).replace(
    /\B(?=(\d{3})+(?!\d))/g,
    '.'
  );
  return `R$ ${inteiroFormatado},${restoCentavos}`;
}

export function formatBRL(valor: number): string {
  const seguro = Number.isFinite(valor) ? valor : 0;
  const negativo = seguro < 0;
  const abs = Math.abs(seguro);
  const centavos = Math.round(abs * 100);
  const reaisInteiros = Math.floor(centavos / 100);
  const restoCentavos = String(centavos % 100).padStart(2, '0');
  const inteiroFormatado = String(reaisInteiros).replace(
    /\B(?=(\d{3})+(?!\d))/g,
    '.'
  );
  return `${negativo ? '- ' : ''}R$ ${inteiroFormatado},${restoCentavos}`;
}

export function parseMoeda(texto: string): number {
  const digitos = texto.replace(/\D/g, '');
  if (!digitos) return 0;
  const valor = parseInt(digitos, 10) / 100;
  return Number.isFinite(valor) && valor >= 0 ? valor : 0;
}

export function formatDataBR(valor: string): string {
  const digitos = valor.replace(/\D/g, '').slice(0, 8);
  if (digitos.length <= 2) return digitos;
  if (digitos.length <= 4) {
    return `${digitos.slice(0, 2)}/${digitos.slice(2)}`;
  }
  return `${digitos.slice(0, 2)}/${digitos.slice(2, 4)}/${digitos.slice(4)}`;
}

export function isDataBRValida(data: string): boolean {
  const limpo = data.trim();
  if (!limpo) return true;
  if (!/^\d{2}\/\d{2}\/\d{4}$/.test(limpo)) return false;
  const [d, m, a] = limpo.split('/').map(Number);
  if (m < 1 || m > 12 || d < 1 || d > 31 || a < 1900 || a > 2100) return false;
  const dt = new Date(a, m - 1, d);
  return dt.getFullYear() === a && dt.getMonth() === m - 1 && dt.getDate() === d;
}

export function formatHora(valor: string): string {
  const digitos = valor.replace(/\D/g, '').slice(0, 4);
  if (digitos.length <= 2) return digitos;
  return `${digitos.slice(0, 2)}:${digitos.slice(2)}`;
}

export function isHoraValida(hora: string): boolean {
  const limpo = hora.trim();
  if (!limpo) return true;
  const match = limpo.match(/^(\d{2}):(\d{2})$/);
  if (!match) return false;
  const h = Number(match[1]);
  const min = Number(match[2]);
  return h >= 0 && h <= 23 && min >= 0 && min <= 59;
}

export function formatInteiro(valor: string, maxLen = 6): string {
  return valor.replace(/\D/g, '').slice(0, maxLen);
}

export function formatDiaVencimento(valor: string): string {
  const digitos = valor.replace(/\D/g, '').slice(0, 2);
  if (!digitos) return '';
  const num = parseInt(digitos, 10);
  if (num > 28) return '28';
  return digitos;
}

export function sanitizeEmail(valor: string): string {
  return valor.replace(/\s+/g, '').toLowerCase();
}

export function isEmailValido(email: string): boolean {
  const limpo = email.trim();
  if (!limpo) return true;
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(limpo);
}
