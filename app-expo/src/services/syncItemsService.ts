import { Platform } from 'react-native';
import { ENV } from '../config/env';
import { ModuloId, OrigemSync, SyncItem } from '../types/modulos';
import {
  excluirItemBackendLocal,
  salvarItemBackendLocal,
} from './localBackendService';
import {
  lerItensBancoLocal,
  mesclarItensSync,
  salvarItensBancoLocal,
} from './localDatabaseService';

const API_KEY = ENV.SYNC_API_KEY;
const PROJECT_ID = ENV.SYNC_PROJECT_ID;

const cacheMemoria = new Map<string, SyncItem[]>();

function isDemoUid(uid: string): boolean {
  return uid === 'demo' || uid === 'default';
}

export function origemPlataformaAtual(): OrigemSync {
  if (Platform.OS === 'android') return 'android';
  if (Platform.OS === 'ios') return 'ios';
  return 'web';
}

function colecaoUrl(uid: string, modulo: ModuloId): string {
  const parent = `projects/${PROJECT_ID}/databases/(default)/documents/sync_items/${uid}/modulos/${modulo}/itens`;
  return `https://firestore.googleapis.com/v1/${parent}?pageSize=300&key=${API_KEY}`;
}

function docUrl(uid: string, modulo: ModuloId, docId: string): string {
  const encoded = encodeURIComponent(docId);
  return `https://firestore.googleapis.com/v1/projects/${PROJECT_ID}/databases/(default)/documents/sync_items/${uid}/modulos/${modulo}/itens/${encoded}?key=${API_KEY}`;
}

function codificarCampo(val: unknown): Record<string, unknown> {
  if (val === null || val === undefined) return { nullValue: null };
  if (typeof val === 'boolean') return { booleanValue: val };
  if (typeof val === 'number') {
    if (!Number.isFinite(val)) return { doubleValue: 0 };
    return Number.isInteger(val) ? { integerValue: String(val) } : { doubleValue: val };
  }
  if (Array.isArray(val)) {
    return { arrayValue: { values: val.map(codificarCampo) } };
  }
  if (typeof val === 'object') {
    const fields: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(val as Record<string, unknown>)) {
      if (v !== undefined) fields[k] = codificarCampo(v);
    }
    return { mapValue: { fields } };
  }
  return { stringValue: String(val) };
}

function decodificarCampo(v: any): any {
  if (!v || typeof v !== 'object') return v;
  if ('stringValue' in v) return v.stringValue;
  if ('integerValue' in v) return Number(v.integerValue);
  if ('doubleValue' in v) return Number(v.doubleValue);
  if ('booleanValue' in v) return Boolean(v.booleanValue);
  if ('nullValue' in v) return null;
  if ('arrayValue' in v) return (v.arrayValue?.values || []).map(decodificarCampo);
  if ('mapValue' in v) {
    const out: Record<string, any> = {};
    for (const [k, val] of Object.entries(v.mapValue?.fields || {})) {
      out[k] = decodificarCampo(val);
    }
    return out;
  }
  return v;
}

export function normalizarDocId(tipo: string, itemId: string): string {
  const prefixo = `${tipo}_`;
  return itemId.startsWith(prefixo) ? itemId : `${prefixo}${itemId}`;
}

export function lerCacheLocal(uid: string, modulo: ModuloId): SyncItem[] {
  return cacheMemoria.get(`${uid}:${modulo}`) ?? [];
}

export function salvarCacheLocal(uid: string, modulo: ModuloId, itens: SyncItem[]): void {
  cacheMemoria.set(`${uid}:${modulo}`, itens);
}

export async function listarSyncItems(
  uid: string,
  modulo: ModuloId,
  idToken?: string,
  incluirExcluidos = false
): Promise<SyncItem[]> {
  if (isDemoUid(uid) || !API_KEY || !PROJECT_ID) {
    const locais = await lerItensBancoLocal(uid, modulo);
    salvarCacheLocal(uid, modulo, locais);
    return incluirExcluidos ? locais : locais.filter((i) => !i.excluido);
  }

  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (idToken) headers.Authorization = `Bearer ${idToken}`;

  const resp = await fetch(colecaoUrl(uid, modulo), { headers });
  if (!resp.ok) {
    throw new Error(`Firestore HTTP ${resp.status}`);
  }

  const json = await resp.json();
  const docs: any[] = Array.isArray(json?.documents) ? json.documents : [];
  const itens: SyncItem[] = docs.map((doc) => {
    const fields = doc?.fields || {};
    const obj: Record<string, any> = {};
    for (const [k, v] of Object.entries(fields)) {
      obj[k] = decodificarCampo(v);
    }

    const extraReconstruido: Record<string, unknown> =
      obj.extra && typeof obj.extra === 'object' ? { ...obj.extra } : {};
    for (const [k, v] of Object.entries(obj)) {
      if (k.startsWith('meta_') && !(k.slice(5) in extraReconstruido)) {
        extraReconstruido[k.slice(5)] = v;
      }
    }

    const docNameId = String(doc?.name || '').split('/').pop() || '';
    return {
      id: String(obj.id || docNameId),
      itemIdOriginal: String(obj.itemIdOriginal || obj.id || docNameId),
      modulo: (obj.modulo || modulo) as ModuloId,
      tabela: obj.tabela,
      tipo: String(obj.tipo || 'atendimento'),
      cliente: String(obj.cliente || ''),
      pet: String(obj.pet || ''),
      servico: String(obj.servico || ''),
      data: String(obj.data || ''),
      hora: String(obj.hora || ''),
      valor: Number(obj.valor || 0),
      pagamento: String(obj.pagamento || obj.pgto || ''),
      pgto: String(obj.pgto || obj.pagamento || ''),
      observacao: String(obj.observacao || extraReconstruido.observacao || ''),
      status: String(obj.status || 'pendente'),
      aba: obj.aba,
      atualizadoEm: String(obj.atualizadoEm || new Date().toISOString()),
      origem: (obj.origem || 'exe') as OrigemSync,
      excluido: Boolean(obj.excluido),
      extra: Object.keys(extraReconstruido).length > 0 ? extraReconstruido : undefined,
    };
  });

  salvarCacheLocal(uid, modulo, itens);
  return incluirExcluidos ? itens : itens.filter((i) => !i.excluido);
}

export async function enviarItemParaFirestore(
  uid: string,
  modulo: ModuloId,
  payload: SyncItem,
  idToken?: string
): Promise<boolean> {
  if (isDemoUid(uid) || !API_KEY || !PROJECT_ID) return false;
  try {
    const headers: Record<string, string> = { 'Content-Type': 'application/json' };
    if (idToken) headers.Authorization = `Bearer ${idToken}`;

    const fields: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(payload)) {
      if (v !== undefined) fields[k] = codificarCampo(v);
    }

    const resp = await fetch(docUrl(uid, modulo, payload.id), {
      method: 'PATCH',
      headers,
      body: JSON.stringify({ fields }),
    });
    return resp.ok;
  } catch {
    return false;
  }
}

export async function salvarSyncItem(
  uid: string,
  modulo: ModuloId,
  item: Partial<SyncItem> & { id: string; tipo: string },
  idToken?: string
): Promise<SyncItem> {
  const docId = normalizarDocId(item.tipo, item.id);
  const atualizadoEm = new Date().toISOString();
  const origem = origemPlataformaAtual();

  const payload: SyncItem = {
    id: docId,
    itemIdOriginal:
      item.itemIdOriginal ||
      (item.id.startsWith(`${item.tipo}_`) ? item.id.slice(item.tipo.length + 1) : item.id),
    modulo,
    tabela: item.tabela,
    tipo: item.tipo,
    cliente: item.cliente ?? '',
    pet: item.pet ?? '',
    servico: item.servico ?? '',
    data: item.data ?? '',
    hora: item.hora ?? '',
    valor: Number(item.valor ?? 0),
    pagamento: item.pagamento ?? item.pgto ?? '',
    pgto: item.pgto ?? item.pagamento ?? '',
    observacao: item.observacao ?? '',
    status: item.status ?? 'pendente',
    aba: item.aba,
    atualizadoEm,
    origem,
    excluido: Boolean(item.excluido),
    extra: item.extra,
  };

  const atuaisLocais = await lerItensBancoLocal(uid, modulo);
  const proximos = mesclarItensSync(atuaisLocais, [payload]);
  await salvarItensBancoLocal(uid, modulo, proximos);
  salvarCacheLocal(uid, modulo, proximos);

  if (isDemoUid(uid)) {
    return payload;
  }

  await Promise.allSettled([
    salvarItemBackendLocal(modulo, payload),
    enviarItemParaFirestore(uid, modulo, payload, idToken),
  ]);

  return payload;
}

export async function excluirSyncItem(
  uid: string,
  modulo: ModuloId,
  tipo: string,
  itemId: string,
  idToken?: string
): Promise<void> {
  const docId = normalizarDocId(tipo, itemId);
  const itemIdOriginal = itemId.startsWith(`${tipo}_`)
    ? itemId.slice(tipo.length + 1)
    : itemId;
  const origem = origemPlataformaAtual();

  const tombstone: SyncItem = {
    id: docId,
    itemIdOriginal,
    modulo,
    tipo,
    valor: 0,
    status: 'cancelado',
    atualizadoEm: new Date().toISOString(),
    origem,
    excluido: true,
  };

  const atuaisLocais = await lerItensBancoLocal(uid, modulo);
  const proximos = mesclarItensSync(atuaisLocais, [tombstone]);
  await salvarItensBancoLocal(uid, modulo, proximos);
  salvarCacheLocal(uid, modulo, proximos);

  if (isDemoUid(uid)) {
    return;
  }

  await Promise.allSettled([
    excluirItemBackendLocal(modulo, tipo, itemIdOriginal, docId, origem),
    enviarItemParaFirestore(uid, modulo, tombstone, idToken),
  ]);
}
