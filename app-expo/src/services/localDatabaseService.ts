import { Platform } from 'react-native';
import { ModuloId, SyncItem } from '../types/modulos';

const MODULOS: ModuloId[] = ['petshop', 'pilates', 'psicanalise', 'pessoal'];
const IDB_NAME = 'AppControleLocalDB_v2';
const IDB_STORE_ITEMS = 'modulos_db';
const IDB_STORE_HANDLES = 'fs_handles';
const HANDLE_KEY_PREFIX = 'dir_handle_';

export type TipoArmazenamentoLocal =
  | 'pasta_so'
  | 'pasta_opfs'
  | 'pasta_nativa'
  | 'indexeddb'
  | 'memoria';

export interface InfoBancoLocal {
  tipo: TipoArmazenamentoLocal;
  nomePasta: string;
  suportaSeletorPasta: boolean;
  precisaPermissaoPasta: boolean;
  pastaVinculada: boolean;
  ultimaGravacao: string | null;
}

interface ArquivoModuloDB {
  schemaVersion: number;
  uid: string;
  modulo: ModuloId;
  updatedAt: string;
  items: SyncItem[];
}

let directoryHandleAtivo: any = null;
let directoryHandleUid: string | null = null;
let precisaPermissao = false;
let ultimaGravacaoGlobal: string | null = null;
const memoriaFallback = new Map<string, SyncItem[]>();

function isWeb(): boolean {
  return Platform.OS === 'web' && typeof window !== 'undefined';
}

function sanitizarUid(uid: string): string {
  return (uid || 'default').replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 128) || 'default';
}

function chaveStore(uid: string, modulo: ModuloId): string {
  return `${sanitizarUid(uid)}::${modulo}`;
}

function parseTimestamp(iso?: string): number {
  if (!iso) return 0;
  const ms = Date.parse(iso);
  return Number.isFinite(ms) ? ms : 0;
}

/** Mescla duas listas de SyncItem preservando sempre a versão mais recente (incluindo tombstones). */
export function mesclarItensSync(locais: SyncItem[], remotos: SyncItem[]): SyncItem[] {
  const mapa = new Map<string, SyncItem>();
  for (const item of [...locais, ...remotos]) {
    if (!item || !item.id) continue;
    const existente = mapa.get(item.id);
    if (!existente) {
      mapa.set(item.id, item);
      continue;
    }
    const tsExistente = parseTimestamp(existente.atualizadoEm);
    const tsNovo = parseTimestamp(item.atualizadoEm);
    if (tsNovo >= tsExistente) {
      mapa.set(item.id, item);
    }
  }
  return Array.from(mapa.values());
}

function abrirIDB(): Promise<IDBDatabase | null> {
  if (!isWeb() || typeof indexedDB === 'undefined') {
    return Promise.resolve(null);
  }
  return new Promise((resolve) => {
    try {
      const req = indexedDB.open(IDB_NAME, 1);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(IDB_STORE_ITEMS)) {
          db.createObjectStore(IDB_STORE_ITEMS);
        }
        if (!db.objectStoreNames.contains(IDB_STORE_HANDLES)) {
          db.createObjectStore(IDB_STORE_HANDLES);
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
}

async function idbGet<T>(storeName: string, key: string): Promise<T | null> {
  const db = await abrirIDB();
  if (!db) return null;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(storeName, 'readonly');
      const req = tx.objectStore(storeName).get(key);
      req.onsuccess = () => resolve((req.result as T) ?? null);
      req.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
}

async function idbSet(storeName: string, key: string, value: unknown): Promise<boolean> {
  const db = await abrirIDB();
  if (!db) return false;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(storeName, 'readwrite');
      tx.objectStore(storeName).put(value, key);
      tx.oncomplete = () => resolve(true);
      tx.onerror = () => resolve(false);
    } catch {
      resolve(false);
    }
  });
}

export function suportaSeletorPastaWeb(): boolean {
  return isWeb() && typeof (window as any).showDirectoryPicker === 'function';
}

async function obterSubpastaFS(root: any, segmentos: string[], create: boolean): Promise<any | null> {
  let atual = root;
  for (const seg of segmentos) {
    if (!atual || typeof atual.getDirectoryHandle !== 'function') return null;
    try {
      atual = await atual.getDirectoryHandle(seg, { create });
    } catch {
      return null;
    }
  }
  return atual;
}

async function lerArquivoFS(dirHandle: any, uid: string, modulo: ModuloId): Promise<SyncItem[] | null> {
  try {
    const pastaConta = await obterSubpastaFS(dirHandle, ['contas', sanitizarUid(uid)], false);
    if (!pastaConta) {
      try {
        const fhDirect = await dirHandle.getFileHandle(`dados_${modulo}.json`, { create: false });
        const file = await fhDirect.getFile();
        const parsed = JSON.parse(await file.text()) as ArquivoModuloDB | SyncItem[];
        return Array.isArray(parsed) ? parsed : Array.isArray(parsed?.items) ? parsed.items : null;
      } catch {
        return null;
      }
    }
    const fileHandle = await pastaConta.getFileHandle(`dados_${modulo}.json`, { create: false });
    const file = await fileHandle.getFile();
    const texto = await file.text();
    const parsed = JSON.parse(texto) as ArquivoModuloDB | SyncItem[];
    if (Array.isArray(parsed)) return parsed;
    if (parsed && Array.isArray(parsed.items)) return parsed.items;
    return null;
  } catch {
    return null;
  }
}

async function gravarArquivoFS(
  dirHandle: any,
  uid: string,
  modulo: ModuloId,
  items: SyncItem[]
): Promise<boolean> {
  try {
    const pastaConta = await obterSubpastaFS(dirHandle, ['contas', sanitizarUid(uid)], true);
    if (!pastaConta) return false;
    const fileHandle = await pastaConta.getFileHandle(`dados_${modulo}.json`, { create: true });
    const writable = await fileHandle.createWritable();
    const payload: ArquivoModuloDB = {
      schemaVersion: 2,
      uid,
      modulo,
      updatedAt: new Date().toISOString(),
      items,
    };
    await writable.write(JSON.stringify(payload, null, 2));
    await writable.close();
    ultimaGravacaoGlobal = payload.updatedAt;
    return true;
  } catch {
    return false;
  }
}

async function obterRaizOPFS(): Promise<any | null> {
  if (!isWeb()) return null;
  try {
    const storage = (navigator as any)?.storage;
    if (storage && typeof storage.getDirectory === 'function') {
      const root = await storage.getDirectory();
      return await obterSubpastaFS(root, ['AppControleMulti'], true);
    }
  } catch {
  }
  return null;
}

async function obterExpoFS(): Promise<any | null> {
  if (Platform.OS === 'web') return null;
  try {
    const fs = require('expo-file-system');
    return fs?.documentDirectory ? fs : null;
  } catch {
    return null;
  }
}

async function lerArquivoNativo(uid: string, modulo: ModuloId): Promise<SyncItem[] | null> {
  const fs = await obterExpoFS();
  if (!fs) return null;
  const dir = `${fs.documentDirectory}AppControleMulti/contas/${sanitizarUid(uid)}/`;
  const path = `${dir}dados_${modulo}.json`;
  try {
    const info = await fs.getInfoAsync(path);
    if (!info?.exists) return null;
    const raw = await fs.readAsStringAsync(path);
    const parsed = JSON.parse(raw) as ArquivoModuloDB | SyncItem[];
    if (Array.isArray(parsed)) return parsed;
    if (parsed && Array.isArray(parsed.items)) return parsed.items;
    return null;
  } catch {
    return null;
  }
}

async function gravarArquivoNativo(uid: string, modulo: ModuloId, items: SyncItem[]): Promise<boolean> {
  const fs = await obterExpoFS();
  if (!fs) return false;
  const dir = `${fs.documentDirectory}AppControleMulti/contas/${sanitizarUid(uid)}/`;
  const path = `${dir}dados_${modulo}.json`;
  try {
    await fs.makeDirectoryAsync(dir, { intermediates: true });
    const payload: ArquivoModuloDB = {
      schemaVersion: 2,
      uid,
      modulo,
      updatedAt: new Date().toISOString(),
      items,
    };
    await fs.writeAsStringAsync(path, JSON.stringify(payload, null, 2));
    ultimaGravacaoGlobal = payload.updatedAt;
    return true;
  } catch {
    return false;
  }
}

export async function inicializarBancoLocal(uid: string): Promise<InfoBancoLocal> {
  const uidLimpo = sanitizarUid(uid);

  if (Platform.OS !== 'web') {
    const fs = await obterExpoFS();
    return {
      tipo: fs ? 'pasta_nativa' : 'memoria',
      nomePasta: fs
        ? `AppControleMulti/contas/${uidLimpo}`
        : 'Armazenamento em memória',
      suportaSeletorPasta: false,
      precisaPermissaoPasta: false,
      pastaVinculada: Boolean(fs),
      ultimaGravacao: ultimaGravacaoGlobal,
    };
  }

  if (directoryHandleAtivo && directoryHandleUid !== uidLimpo) {
    directoryHandleAtivo = null;
    precisaPermissao = false;
  }

  if (!directoryHandleAtivo) {
    const salvo = await idbGet<any>(IDB_STORE_HANDLES, `${HANDLE_KEY_PREFIX}${uidLimpo}`);
    if (salvo && typeof salvo.queryPermission === 'function') {
      try {
        const perm = await salvo.queryPermission({ mode: 'readwrite' });
        directoryHandleAtivo = salvo;
        directoryHandleUid = uidLimpo;
        precisaPermissao = perm !== 'granted';
      } catch {
        directoryHandleAtivo = null;
        precisaPermissao = false;
      }
    }
  }

  return obterInfoBancoLocal(uid);
}

export async function obterInfoBancoLocal(uid: string): Promise<InfoBancoLocal> {
  const uidLimpo = sanitizarUid(uid);
  if (Platform.OS !== 'web') {
    const fs = await obterExpoFS();
    return {
      tipo: fs ? 'pasta_nativa' : 'memoria',
      nomePasta: fs ? `AppControleMulti/contas/${uidLimpo}` : 'Memória local',
      suportaSeletorPasta: false,
      precisaPermissaoPasta: false,
      pastaVinculada: Boolean(fs),
      ultimaGravacao: ultimaGravacaoGlobal,
    };
  }

  if (directoryHandleAtivo && directoryHandleUid === uidLimpo && !precisaPermissao) {
    return {
      tipo: 'pasta_so',
      nomePasta: `${directoryHandleAtivo.name || 'Pasta Local'}/contas/${uidLimpo}`,
      suportaSeletorPasta: suportaSeletorPastaWeb(),
      precisaPermissaoPasta: false,
      pastaVinculada: true,
      ultimaGravacao: ultimaGravacaoGlobal,
    };
  }

  const opfs = await obterRaizOPFS();
  return {
    tipo: opfs ? 'pasta_opfs' : 'indexeddb',
    nomePasta:
      directoryHandleAtivo && precisaPermissao
        ? `${directoryHandleAtivo.name || 'Pasta Local'} (clique para reconectar)`
        : opfs
          ? `AppControleMulti/contas/${uidLimpo} (Pasta Local do Navegador)`
          : `Banco Local do Navegador (${uidLimpo})`,
    suportaSeletorPasta: suportaSeletorPastaWeb(),
    precisaPermissaoPasta: Boolean(directoryHandleAtivo && precisaPermissao),
    pastaVinculada: Boolean(opfs),
    ultimaGravacao: ultimaGravacaoGlobal,
  };
}

export async function reconectarPastaSalva(uid: string): Promise<InfoBancoLocal> {
  const uidLimpo = sanitizarUid(uid);
  if (directoryHandleAtivo && typeof directoryHandleAtivo.requestPermission === 'function') {
    try {
      const res = await directoryHandleAtivo.requestPermission({ mode: 'readwrite' });
      precisaPermissao = res !== 'granted';
      if (!precisaPermissao) {
        await sincronizarPastaComArmazenamentoInterno(uid);
      }
    } catch {
      precisaPermissao = true;
    }
  }
  return obterInfoBancoLocal(uidLimpo);
}

/**
 * Abre o seletor de pasta no computador/celular (Web) para escolher a pasta do banco local.
 * Em navegadores mobile sem showDirectoryPicker, abre seletor de pasta/arquivos JSON para importar.
 */
export async function selecionarPastaBancoLocal(uid: string): Promise<{
  ok: boolean;
  mensagem: string;
  info: InfoBancoLocal;
}> {
  const uidLimpo = sanitizarUid(uid);

  if (!isWeb()) {
    const info = await obterInfoBancoLocal(uid);
    return {
      ok: true,
      mensagem: `Banco salvo automaticamente na pasta do dispositivo: ${info.nomePasta}`,
      info,
    };
  }

  if (suportaSeletorPastaWeb()) {
    try {
      const handle = await (window as any).showDirectoryPicker({
        id: 'app-controle-local-db',
        mode: 'readwrite',
        startIn: 'documents',
      });
      directoryHandleAtivo = handle;
      directoryHandleUid = uidLimpo;
      precisaPermissao = false;
      await idbSet(IDB_STORE_HANDLES, `${HANDLE_KEY_PREFIX}${uidLimpo}`, handle);

      const qtd = await sincronizarPastaComArmazenamentoInterno(uid);
      const info = await obterInfoBancoLocal(uid);
      return {
        ok: true,
        mensagem: `Pasta "${handle.name}" vinculada como banco de dados local (${qtd} registro(s) sincronizado(s)).`,
        info,
      };
    } catch (err: any) {
      if (err?.name === 'AbortError') {
        return {
          ok: false,
          mensagem: 'Seleção de pasta cancelada.',
          info: await obterInfoBancoLocal(uid),
        };
      }
      return {
        ok: false,
        mensagem: 'Não foi possível acessar a pasta selecionada.',
        info: await obterInfoBancoLocal(uid),
      };
    }
  }

  const importado = await importarArquivoOuPastaWeb(uid);
  const info = await obterInfoBancoLocal(uid);
  return {
    ok: importado.ok,
    mensagem: importado.mensagem,
    info,
  };
}

async function sincronizarPastaComArmazenamentoInterno(uid: string): Promise<number> {
  let total = 0;
  for (const modulo of MODULOS) {
    const internos = await lerItensBancoLocal(uid, modulo, false);
    const daPasta =
      directoryHandleAtivo && !precisaPermissao
        ? (await lerArquivoFS(directoryHandleAtivo, uid, modulo)) ?? []
        : [];
    const mesclados = mesclarItensSync(internos, daPasta);
    await salvarItensBancoLocal(uid, modulo, mesclados);
    total += mesclados.filter((i) => !i.excluido).length;
  }
  return total;
}

export async function lerItensBancoLocal(
  uid: string,
  modulo: ModuloId,
  incluirPastaSO = true
): Promise<SyncItem[]> {
  const key = chaveStore(uid, modulo);

  if (Platform.OS !== 'web') {
    const nativos = await lerArquivoNativo(uid, modulo);
    if (nativos) {
      memoriaFallback.set(key, nativos);
      return nativos;
    }
    return memoriaFallback.get(key) ?? [];
  }

  let itens: SyncItem[] = memoriaFallback.get(key) ?? [];

  const doIdb = await idbGet<ArquivoModuloDB | SyncItem[]>(IDB_STORE_ITEMS, key);
  if (Array.isArray(doIdb)) {
    itens = mesclarItensSync(itens, doIdb);
  } else if (doIdb && Array.isArray(doIdb.items)) {
    itens = mesclarItensSync(itens, doIdb.items);
  } else {
    try {
      const lsRaw = window.localStorage.getItem(`appcontrole_db_${key}`);
      if (lsRaw) {
        const parsed = JSON.parse(lsRaw);
        const lista = Array.isArray(parsed) ? parsed : parsed?.items;
        if (Array.isArray(lista)) {
          itens = mesclarItensSync(itens, lista);
        }
      }
    } catch {
    }
  }

  const opfs = await obterRaizOPFS();
  if (opfs) {
    const doOpfs = await lerArquivoFS(opfs, uid, modulo);
    if (doOpfs) {
      itens = mesclarItensSync(itens, doOpfs);
    }
  }

  if (incluirPastaSO && directoryHandleAtivo && directoryHandleUid === sanitizarUid(uid) && !precisaPermissao) {
    const daPasta = await lerArquivoFS(directoryHandleAtivo, uid, modulo);
    if (daPasta) {
      itens = mesclarItensSync(itens, daPasta);
    }
  }

  memoriaFallback.set(key, itens);
  return itens;
}

export async function salvarItensBancoLocal(
  uid: string,
  modulo: ModuloId,
  items: SyncItem[]
): Promise<void> {
  const key = chaveStore(uid, modulo);
  const agora = new Date().toISOString();
  memoriaFallback.set(key, items);
  ultimaGravacaoGlobal = agora;

  if (Platform.OS !== 'web') {
    await gravarArquivoNativo(uid, modulo, items);
    return;
  }

  const payload: ArquivoModuloDB = {
    schemaVersion: 2,
    uid,
    modulo,
    updatedAt: agora,
    items,
  };

  await idbSet(IDB_STORE_ITEMS, key, payload);

  try {
    window.localStorage.setItem(`appcontrole_db_${key}`, JSON.stringify(payload));
  } catch {
  }

  const opfs = await obterRaizOPFS();
  if (opfs) {
    await gravarArquivoFS(opfs, uid, modulo, items);
  }

  if (directoryHandleAtivo && directoryHandleUid === sanitizarUid(uid) && !precisaPermissao) {
    await gravarArquivoFS(directoryHandleAtivo, uid, modulo, items);
  }
}

export async function limparBancoLocalDemo(): Promise<void> {
  for (const modulo of MODULOS) {
    await salvarItensBancoLocal('demo', modulo, []);
  }
}

export async function exportarBancoLocalWeb(uid: string): Promise<boolean> {
  if (!isWeb() || typeof document === 'undefined') return false;
  const modulosDados: Record<string, SyncItem[]> = {};
  for (const modulo of MODULOS) {
    modulosDados[modulo] = await lerItensBancoLocal(uid, modulo);
  }
  const bundle = {
    schemaVersion: 2,
    uid,
    exportedAt: new Date().toISOString(),
    modulos: modulosDados,
  };
  const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `AppControleMulti_banco_${sanitizarUid(uid)}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  return true;
}

export function importarArquivoOuPastaWeb(uid: string): Promise<{ ok: boolean; mensagem: string }> {
  if (!isWeb() || typeof document === 'undefined') {
    return Promise.resolve({ ok: false, mensagem: 'Disponível apenas no navegador Web.' });
  }
  return new Promise((resolve) => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json,application/json';
    input.multiple = true;
    input.onchange = async () => {
      const files = Array.from(input.files || []);
      if (files.length === 0) {
        resolve({ ok: false, mensagem: 'Nenhum arquivo selecionado.' });
        return;
      }
      let importados = 0;
      for (const file of files) {
        try {
          const parsed = JSON.parse(await file.text());
          if (parsed?.modulos && typeof parsed.modulos === 'object') {
            for (const mod of MODULOS) {
              const lista = parsed.modulos[mod];
              if (Array.isArray(lista)) {
                const atuais = await lerItensBancoLocal(uid, mod);
                const merged = mesclarItensSync(atuais, lista);
                await salvarItensBancoLocal(uid, mod, merged);
                importados += lista.length;
              }
            }
          } else if (parsed?.modulo && Array.isArray(parsed.items)) {
            const mod = parsed.modulo as ModuloId;
            if (MODULOS.includes(mod)) {
              const atuais = await lerItensBancoLocal(uid, mod);
              const merged = mesclarItensSync(atuais, parsed.items);
              await salvarItensBancoLocal(uid, mod, merged);
              importados += parsed.items.length;
            }
          }
        } catch {
        }
      }
      resolve({
        ok: importados > 0,
        mensagem:
          importados > 0
            ? `${importados} registro(s) importado(s) para o banco local do dispositivo.`
            : 'Nenhum registro válido encontrado no arquivo selecionado.',
      });
    };
    input.click();
  });
}
