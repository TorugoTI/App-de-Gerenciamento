import { MODULOS_DEMO } from '../mocks/demoData';
import { DadosModulo, ModuloId } from '../types/modulos';
import { ENV } from '../config/env';

const API_KEY = ENV.SYNC_API_KEY;
const PROJECT_ID = ENV.SYNC_PROJECT_ID;
const COLLECTION = ENV.SYNC_NS;

const enc = new TextEncoder();
const dec = new TextDecoder();

function bytesToBase64(bytes: Uint8Array): string {
  let bin = '';
  bytes.forEach((b) => (bin += String.fromCharCode(b)));
  return btoa(bin);
}

function base64ToBytes(b64: string): Uint8Array {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

async function derivarChave(
  codigoUsuario: string,
  salt: Uint8Array
): Promise<CryptoKey> {
  const baseKey = await crypto.subtle.importKey(
    'raw',
    enc.encode(codigoUsuario),
    'PBKDF2',
    false,
    ['deriveKey']
  );

  return crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: salt as unknown as BufferSource,
      iterations: 150000,
      hash: 'SHA-256',
    },
    baseKey,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );
}

async function descriptografarEnvelope(
  envelope: { salt: string; iv: string; ct: string },
  codigoUsuario: string
): Promise<string> {
  const salt = base64ToBytes(envelope.salt);
  const iv = base64ToBytes(envelope.iv);
  const ct = base64ToBytes(envelope.ct);
  const key = await derivarChave(codigoUsuario, salt);
  const plain = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: iv as unknown as BufferSource },
    key,
    ct as unknown as BufferSource
  );
  return dec.decode(plain);
}

function vaultDocUrl(uid: string, modulo: ModuloId): string {
  const docId = encodeURIComponent(`${uid}__${modulo}`);
  return `https://firestore.googleapis.com/v1/projects/${PROJECT_ID}/databases/(default)/documents/${COLLECTION}/${docId}?key=${API_KEY}`;
}

function backupVersoesUrl(uid: string, modulo: ModuloId): string {
  const parent = `projects/${PROJECT_ID}/databases/(default)/documents/backups/${uid}/modulos/${modulo}`;
  return `https://firestore.googleapis.com/v1/${parent}/versoes?key=${API_KEY}`;
}

export async function carregarDadosModulo(
  modulo: ModuloId,
  uid: string,
  codigoUsuario: string,
  idToken?: string
): Promise<DadosModulo> {
  if (uid === 'demo' || uid === 'default') {
    return MODULOS_DEMO[modulo];
  }

  if (!API_KEY || !PROJECT_ID) {
    throw new Error('Configuração de sincronização não encontrada no ambiente.');
  }
  if (!codigoUsuario.trim()) {
    throw new Error('Informe sua chave/código único de usuário para descriptografar os dados.');
  }

  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (idToken) headers.Authorization = `Bearer ${idToken}`;

  // 1) Tenta ler o cofre direto (state_vault/{uid}__{modulo})
  const resp = await fetch(vaultDocUrl(uid, modulo), { headers });
  if (resp.ok) {
    const json = await resp.json();
    const envelopeRaw = json?.fields?.payload?.stringValue;
    if (envelopeRaw) {
      const envelope = JSON.parse(envelopeRaw);
      const decrypted = await descriptografarEnvelope(envelope, codigoUsuario.trim());
      return JSON.parse(decrypted) as DadosModulo;
    }
  }

  // 2) Se não houver doc em state_vault, verifica se existe trilha de backup do .exe
  if (resp.status === 404 || resp.status === 403) {
    const bResp = await fetch(backupVersoesUrl(uid, modulo), { headers });
    if (bResp.ok) {
      const bJson = await bResp.json();
      const docs = Array.isArray(bJson?.documents) ? bJson.documents : [];
      if (docs.length > 0) {
        throw new Error(
          'Backup do .exe encontrado na nuvem (formato PSC2/AES-GCM). Use a chave única do cliente no app desktop ou exporte um snapshot compatível para state_vault.'
        );
      }
    }
    return {
      id: modulo,
      nome: modulo,
      descricao: 'Nenhum registro remoto encontrado ainda para esta conta.',
      corTema: '#8CA485',
      indicadores: [],
      atividadesRecentes: [],
    } as DadosModulo;
  }

  throw new Error(`Falha ao consultar dados remotos (${resp.status}).`);
}
