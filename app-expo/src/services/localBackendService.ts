import { Platform } from 'react-native';
import { ENV } from '../config/env';
import { ModuloId, SyncItem } from '../types/modulos';

function resolverUrlBackendLocal(): string | null {
  const custom = (ENV.SYNC_API_URL || '').trim().replace(/\/+$/, '');
  if (custom) {
    if (
      Platform.OS === 'web' &&
      typeof window !== 'undefined' &&
      window.location?.protocol === 'https:' &&
      custom.startsWith('http://127.0.0.1')
    ) {
      return null;
    }
    return custom;
  }

  if (Platform.OS === 'web' && typeof window !== 'undefined') {
    const host = window.location?.hostname || '';
    if (host === 'localhost' || host === '127.0.0.1') {
      return 'http://127.0.0.1:8787';
    }
    return null;
  }

  return null;
}

export interface RespostaBackendLocal {
  status: string;
  uid?: string;
  modulo?: string;
  ultimo_sync?: string | null;
  itens: SyncItem[];
}

export async function buscarItensBackendLocal(
  modulo: ModuloId,
  timeoutMs = 1500
): Promise<RespostaBackendLocal | null> {
  const baseUrl = resolverUrlBackendLocal();
  if (!baseUrl) return null;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(
      `${baseUrl}/items?modulo=${encodeURIComponent(modulo)}`,
      { signal: controller.signal }
    );
    if (!res.ok) return null;
    const data = await res.json();
    return {
      status: String(data?.status || 'ok'),
      uid: data?.uid,
      modulo: data?.modulo,
      ultimo_sync: data?.ultimo_sync ?? null,
      itens: Array.isArray(data?.itens) ? data.itens : [],
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export async function salvarItemBackendLocal(
  modulo: ModuloId,
  item: SyncItem,
  timeoutMs = 2000
): Promise<boolean> {
  const baseUrl = resolverUrlBackendLocal();
  if (!baseUrl) return false;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${baseUrl}/items?modulo=${encodeURIComponent(modulo)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ modulo, item }),
      signal: controller.signal,
    });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

export async function excluirItemBackendLocal(
  modulo: ModuloId,
  tipo: string,
  itemId: string,
  docId: string,
  origem: string,
  timeoutMs = 2000
): Promise<boolean> {
  const baseUrl = resolverUrlBackendLocal();
  if (!baseUrl) return false;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${baseUrl}/items/delete?modulo=${encodeURIComponent(modulo)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        modulo,
        id: docId,
        itemId,
        itemIdOriginal: itemId,
        tipo,
        origem,
        atualizadoEm: new Date().toISOString(),
      }),
      signal: controller.signal,
    });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

export async function forcarSyncBackendLocal(
  modulo?: ModuloId,
  timeoutMs = 2500
): Promise<boolean> {
  const baseUrl = resolverUrlBackendLocal();
  if (!baseUrl) return false;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const qs = modulo ? `?modulo=${encodeURIComponent(modulo)}` : '';
    const res = await fetch(`${baseUrl}/sync/now${qs}`, {
      method: 'POST',
      signal: controller.signal,
    });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}
