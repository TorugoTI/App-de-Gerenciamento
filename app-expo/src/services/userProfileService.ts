import { ENV } from '../config/env';
import { ModuloId } from '../types/modulos';

const MODULOS_VALIDOS: ModuloId[] = ['petshop', 'pilates', 'psicanalise', 'pessoal'];

export interface PerfilLicencaExpo {
  moduloPrincipal: ModuloId;
  modulosHabilitados: ModuloId[];
  plano: 'simples' | 'multi';
  maxSistemas: number;
}

interface FirestoreValue {
  stringValue?: string;
  integerValue?: string | number;
  booleanValue?: boolean;
  arrayValue?: {
    values?: FirestoreValue[];
  };
}

interface FirestoreDoc {
  fields?: Record<string, FirestoreValue>;
}

function normalizarModulo(valor: unknown): ModuloId | null {
  const limpo = String(valor || '').trim().toLowerCase() as ModuloId;
  return MODULOS_VALIDOS.includes(limpo) ? limpo : null;
}

function extrairListaModulos(val?: FirestoreValue): ModuloId[] {
  const arr = val?.arrayValue?.values;
  if (!Array.isArray(arr)) return [];
  const res: ModuloId[] = [];
  for (const item of arr) {
    const mod = normalizarModulo(item?.stringValue);
    if (mod && !res.includes(mod)) {
      res.push(mod);
    }
  }
  return res;
}

function cacheKey(uid: string): string {
  return `appcontrole_perfil_licenca_${uid}`;
}

export function salvarCachePerfilLicenca(uid: string, perfil: PerfilLicencaExpo): void {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.setItem(cacheKey(uid), JSON.stringify(perfil));
    }
  } catch {
  }
}

export function lerCachePerfilLicenca(uid: string): PerfilLicencaExpo | null {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      const raw = window.localStorage.getItem(cacheKey(uid));
      if (!raw) return null;
      const parsed = JSON.parse(raw) as Partial<PerfilLicencaExpo>;
      const lista = Array.isArray(parsed.modulosHabilitados)
        ? parsed.modulosHabilitados.map(normalizarModulo).filter((m): m is ModuloId => Boolean(m))
        : [];
      const principal = normalizarModulo(parsed.moduloPrincipal) || lista[0];
      if (!principal) return null;
      const unicos = lista.includes(principal) ? lista : [principal, ...lista];
      return {
        moduloPrincipal: principal,
        modulosHabilitados: unicos,
        plano: parsed.plano === 'multi' || unicos.length > 1 ? 'multi' : 'simples',
        maxSistemas: Math.max(unicos.length, Number(parsed.maxSistemas) || unicos.length),
      };
    }
  } catch {
  }
  return null;
}

export async function buscarPerfilLicencaUsuario(
  uid: string,
  idToken?: string
): Promise<PerfilLicencaExpo> {
  if (uid === 'demo' || uid === 'default') {
    return {
      moduloPrincipal: 'petshop',
      modulosHabilitados: [...MODULOS_VALIDOS],
      plano: 'multi',
      maxSistemas: 4,
    };
  }

  const projectId = ENV.SYNC_PROJECT_ID;
  if (!projectId || !idToken) {
    const cached = lerCachePerfilLicenca(uid);
    if (cached) return cached;
    throw new Error('Configuração do projeto Firebase ausente para verificar sua licença.');
  }

  const url = `https://firestore.googleapis.com/v1/projects/${encodeURIComponent(
    projectId
  )}/databases/(default)/documents/usuarios/${encodeURIComponent(uid)}`;

  const resp = await fetch(url, {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${idToken}`,
      Accept: 'application/json',
    },
  });

  if (resp.status === 404) {
    throw new Error(
      'SEM_LICENCA: Esta conta não possui licença ativa. Peça um código de convite ao administrador.'
    );
  }

  if (!resp.ok) {
    const cached = lerCachePerfilLicenca(uid);
    if (cached) return cached;
    throw new Error(`Não foi possível consultar os sistemas liberados da conta (HTTP ${resp.status}).`);
  }

  const doc = (await resp.json()) as FirestoreDoc;
  const fields = doc.fields || {};

  const moduloPrincipal = normalizarModulo(fields.modulo?.stringValue) || 'petshop';
  const habilitadosRaw = extrairListaModulos(fields.modulos_habilitados);
  let modulosHabilitados =
    habilitadosRaw.length > 0 ? habilitadosRaw : [moduloPrincipal];

  if (!modulosHabilitados.includes(moduloPrincipal)) {
    modulosHabilitados = [moduloPrincipal, ...modulosHabilitados];
  }

  const planoRaw = String(fields.plano?.stringValue || '').trim().toLowerCase();
  const plano: 'simples' | 'multi' =
    planoRaw === 'multi' || modulosHabilitados.length > 1 ? 'multi' : 'simples';

  const maxRaw = Number(fields.max_sistemas?.integerValue ?? modulosHabilitados.length);
  const maxSistemas = Number.isFinite(maxRaw) && maxRaw >= 1 ? maxRaw : modulosHabilitados.length;

  if (plano === 'simples' && maxSistemas === 1) {
    modulosHabilitados = [moduloPrincipal];
  }

  const perfil: PerfilLicencaExpo = {
    moduloPrincipal,
    modulosHabilitados,
    plano,
    maxSistemas,
  };
  salvarCachePerfilLicenca(uid, perfil);
  return perfil;
}
