import { DadosModulo, ModuloId } from '../types/modulos';

type EnvMap = Record<string, string | undefined>;
const env: EnvMap =
  (globalThis as { process?: { env?: EnvMap } }).process?.env ?? {};

const API_KEY = env.EXPO_PUBLIC_SYNC_API_KEY ?? '';
const PROJECT_ID = env.EXPO_PUBLIC_SYNC_PROJECT_ID ?? '';
const COLLECTION = env.EXPO_PUBLIC_SYNC_NS ?? 'state_vault';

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

async function criptografar(texto: string, codigoUsuario: string) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await derivarChave(codigoUsuario, salt);
  const cipher = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv: iv as unknown as BufferSource },
    key,
    enc.encode(texto)
  );

  return {
    v: 1,
    salt: bytesToBase64(salt),
    iv: bytesToBase64(iv),
    ct: bytesToBase64(new Uint8Array(cipher)),
  };
}

async function descriptografar(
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

function docUrl(uid: string, modulo: ModuloId): string {
  const docId = encodeURIComponent(`${uid}__${modulo}`);
  return `https://firestore.googleapis.com/v1/projects/${PROJECT_ID}/databases/(default)/documents/${COLLECTION}/${docId}?key=${API_KEY}`;
}

export async function carregarDadosModulo(
  modulo: ModuloId,
  uid: string,
  codigoUsuario: string,
  idToken?: string
): Promise<DadosModulo> {
  if (!API_KEY || !PROJECT_ID) {
    throw new Error('Configuração de sincronização não encontrada no ambiente.');
  }
  if (!codigoUsuario.trim()) {
    throw new Error('Informe seu código de usuário para descriptografar os dados.');
  }

  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (idToken) headers.Authorization = `Bearer ${idToken}`;

  const resp = await fetch(docUrl(uid, modulo), { headers });
  if (resp.status === 404) {
    return {
      id: modulo,
      nome: modulo,
      descricao: 'Nenhum registro remoto encontrado ainda.',
      corTema: '#8CA485',
      indicadores: [],
      atividadesRecentes: [],
    } as DadosModulo;
  }
  if (!resp.ok) {
    throw new Error(`Falha ao consultar dados remotos (${resp.status}).`);
  }

  const json = await resp.json();
  const envelopeRaw = json?.fields?.payload?.stringValue;
  if (!envelopeRaw) {
    throw new Error('Documento remoto sem envelope válido.');
  }

  const envelope = JSON.parse(envelopeRaw);
  const decrypted = await descriptografar(envelope, codigoUsuario.trim());
  return JSON.parse(decrypted) as DadosModulo;
}