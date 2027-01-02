"""Criptografia ponta-a-ponta, chave única por cliente e anonimização irreversível.

- Cada cliente recebe uma chave AES-256 (DEK) única gerada localmente na criação
  da conta e salva em arquivo de recuperação (.key / .txt) sob guarda exclusiva do cliente.
- O backup enviado ao Firebase é cifrado localmente com AES-256-GCM antes de sair
  do dispositivo. Nem o administrador possui a chave em claro.
- Para módulos sensíveis (psicanalise, pilates, fisioterapia, rpg), antes de
  preparar o backup na nuvem, os dados identificáveis de pacientes/alunos são
  anonimizados via HMAC-SHA256 com um segredo local irreversível do dispositivo
  (salt de anonimização que NUNCA sai do aparelho do cliente). Assim, mesmo que
  alguém descriptografasse o arquivo, os nomes/CPFs/contatos permanecem
  irreversivelmente pseudonimizados fora do dispositivo original.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sqlite3
import tempfile
import zlib
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"PSC2"
_AAD_CHAVE = b"PSC-KEY2"
_LIMITE_DESCOMPRIMIDO = 1024 * 1024 * 1024  # 1 GiB
_SCRYPT_N, _SCRYPT_R, _SCRYPT_P = 2**15, 8, 1

MODULOS_ANONIMIZADOS = {"psicanalise", "pilates", "fisioterapia", "rpg"}


class ErroCripto(Exception):
    """Chave errada, dados corrompidos ou formato inválido."""


def gerar_chave() -> bytes:
    return os.urandom(32)


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _unb64(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))


# ----------------------------------------------------------------- dados
def criptografar(chave: bytes, dados: bytes, aad: bytes = b"") -> bytes:
    comprimido = zlib.compress(dados, 6)
    nonce = os.urandom(12)
    cifrado = AESGCM(chave).encrypt(nonce, comprimido, MAGIC + aad)
    return MAGIC + nonce + cifrado


def descriptografar(chave: bytes, blob: bytes, aad: bytes = b"") -> bytes:
    if len(blob) < 4 + 12 + 16 or blob[:4] != MAGIC:
        raise ErroCripto("Arquivo de backup inválido ou versão incompatível.")
    nonce, cifrado = blob[4:16], blob[16:]
    try:
        comprimido = AESGCM(chave).decrypt(nonce, cifrado, MAGIC + aad)
    except InvalidTag as exc:
        raise ErroCripto("Chave incorreta ou backup corrompido.") from exc
    d = zlib.decompressobj()
    dados = d.decompress(comprimido, _LIMITE_DESCOMPRIMIDO)
    if d.unconsumed_tail:
        raise ErroCripto("Backup grande demais.")
    return dados


# ------------------------------------------------- chave embrulhada (senha)
def _kek(senha: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return Scrypt(salt=salt, length=32, n=n, r=r, p=p).derive(senha.encode("utf-8"))


def embrulhar_chave(chave: bytes, senha: str) -> str:
    salt, nonce = os.urandom(16), os.urandom(12)
    kek = _kek(senha, salt, _SCRYPT_N, _SCRYPT_R, _SCRYPT_P)
    ct = AESGCM(kek).encrypt(nonce, chave, _AAD_CHAVE)
    return json.dumps(
        {"v": 2, "n": _SCRYPT_N, "r": _SCRYPT_R, "p": _SCRYPT_P,
         "salt": _b64(salt), "nonce": _b64(nonce), "ct": _b64(ct)},
        separators=(",", ":"),
    )


def desembrulhar_chave(embrulho: str, senha: str) -> bytes:
    try:
        d = json.loads(embrulho)
        n, r, p = int(d["n"]), int(d["r"]), int(d["p"])
        if not (2**10 <= n <= 2**20 and 1 <= r <= 16 and 1 <= p <= 4):
            raise ValueError("parâmetros fora do limite")
        kek = _kek(senha, _unb64(d["salt"]), n, r, p)
        chave = AESGCM(kek).decrypt(_unb64(d["nonce"]), _unb64(d["ct"]), _AAD_CHAVE)
    except InvalidTag as exc:
        raise ErroCripto("Senha não confere com a chave guardada.") from exc
    except (ValueError, KeyError, TypeError) as exc:
        raise ErroCripto("Chave guardada ilegível.") from exc
    if len(chave) != 32:
        raise ErroCripto("Chave guardada inválida.")
    return chave


def verificador_chave(chave: bytes) -> str:
    return hashlib.sha256(b"PSC-check" + chave).hexdigest()[:16]


# --------------------------------------------------- código / arquivo de recuperação
def chave_para_codigo(chave: bytes) -> str:
    bruto = chave + hashlib.sha256(chave).digest()[:2]
    texto = base64.b32encode(bruto).decode("ascii").rstrip("=")
    return "-".join(texto[i:i + 4] for i in range(0, len(texto), 4))


def codigo_para_chave(codigo: str) -> bytes:
    limpo = "".join(c for c in codigo.upper() if c.isalnum())
    try:
        bruto = base64.b32decode(limpo + "=" * (-len(limpo) % 8))
    except Exception as exc:
        raise ErroCripto("Código de recuperação inválido.") from exc
    if len(bruto) != 34:
        raise ErroCripto("Código de recuperação inválido.")
    chave, soma = bruto[:32], bruto[32:]
    if hashlib.sha256(chave).digest()[:2] != soma:
        raise ErroCripto("Código de recuperação com erro de digitação.")
    return chave


def exportar_arquivo_recuperacao(caminho: str | Path, email: str, uid: str, chave: bytes) -> Path:
    destino = Path(caminho)
    payload = {
        "sistema": "AppControleMulti",
        "versao": 2,
        "email": email,
        "uid": uid,
        "codigo_recuperacao": chave_para_codigo(chave),
        "chave_b64": _b64(chave),
        "aviso": "Guarde este arquivo em local seguro. Nem o administrador possui acesso a esta chave.",
    }
    destino.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return destino


def importar_arquivo_recuperacao(caminho: str | Path) -> bytes:
    conteudo = Path(caminho).read_text(encoding="utf-8").strip()
    if conteudo.startswith("{"):
        dados = json.loads(conteudo)
        if "codigo_recuperacao" in dados:
            return codigo_para_chave(dados["codigo_recuperacao"])
        if "chave_b64" in dados:
            chave = _unb64(dados["chave_b64"])
            if len(chave) == 32:
                return chave
    for linha in conteudo.splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "-" in linha:
            try:
                return codigo_para_chave(linha)
            except ErroCripto:
                continue
    raise ErroCripto("Arquivo de recuperação inválido.")


# ----------------------------------------- anonimização irreversível (LGPD/Clínico)
def _pseudonimo(segredo_local: bytes, prefixo: str, valor: str | None) -> str:
    if not valor:
        return ""
    digest = hmac.new(segredo_local, valor.strip().encode("utf-8"), hashlib.sha256).hexdigest()[:10].upper()
    return f"{prefixo}-{digest}"


def anonimizar_snapshot_sqlite(dados_db: bytes, modulo: str, segredo_local: bytes | None = None) -> bytes:
    """Sanitiza dados bancários (sempre) e anonimiza PII clínico para backups externos.

    O `segredo_local` existe apenas no cofre do dispositivo do titular e nunca
    é enviado à nuvem, garantindo que mesmo alguém com a chave do backup fora
    do dispositivo original não consiga reverter os identificadores de pacientes/alunos.
    """
    segredo = segredo_local or os.urandom(32)
    fd, tmp = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        Path(tmp).write_bytes(dados_db)
        con = sqlite3.connect(tmp)
        cur = con.cursor()

        tabelas = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

        # Nunca envia credenciais/tokens bancários para o backup na nuvem
        if "conexoes_bancarias" in tabelas:
            cur.execute("UPDATE conexoes_bancarias SET token_acesso = NULL, status = 'Requer reconexão'")

        if modulo in MODULOS_ANONIMIZADOS:
            if "pacientes_psicanalise" in tabelas:
                rows = cur.execute("SELECT id, nome, cpf, telefone, email FROM pacientes_psicanalise").fetchall()
                for pid, nome, cpf, tel, email in rows:
                    cur.execute(
                        """UPDATE pacientes_psicanalise
                           SET nome = ?, cpf = ?, telefone = ?, email = ?, observacoes_clinicas = '[ANONIMIZADO]'
                           WHERE id = ?""",
                        (
                            _pseudonimo(segredo, "PAC", f"{pid}:{nome}"),
                            _pseudonimo(segredo, "DOC", cpf) if cpf else None,
                            _pseudonimo(segredo, "TEL", tel) if tel else None,
                            _pseudonimo(segredo, "MAIL", email) if email else None,
                            pid,
                        ),
                    )
            if "alunos_pilates" in tabelas:
                rows = cur.execute("SELECT id, nome, cpf, telefone, email FROM alunos_pilates").fetchall()
                for aid, nome, cpf, tel, email in rows:
                    cur.execute(
                        """UPDATE alunos_pilates
                           SET nome = ?, cpf = ?, telefone = ?, email = ?, observacoes = '[ANONIMIZADO]'
                           WHERE id = ?""",
                        (
                            _pseudonimo(segredo, "ALU", f"{aid}:{nome}"),
                            _pseudonimo(segredo, "DOC", cpf) if cpf else None,
                            _pseudonimo(segredo, "TEL", tel) if tel else None,
                            _pseudonimo(segredo, "MAIL", email) if email else None,
                            aid,
                        ),
                    )
            if "sessoes_psicanalise" in tabelas:
                cur.execute("UPDATE sessoes_psicanalise SET caminho_comprovante = '[LOCAL]' WHERE caminho_comprovante IS NOT NULL")

        con.commit()
        con.close()
        return Path(tmp).read_bytes()
    finally:
        Path(tmp).unlink(missing_ok=True)
