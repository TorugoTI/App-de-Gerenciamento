"""Sincronização P2P direta entre dispositivos do cliente (sem nuvem/servidor).

Permite que computador, celular ou tablet do mesmo cliente na mesma rede local
(Wi-Fi/LAN) ou pareados diretamente sincronizem alterações do banco SQLite
usando criptografia AES-256-GCM derivada da própria chave do cliente (DEK).
Nenhum dado trafega ou fica armazenado em servidores externos.
"""
from __future__ import annotations

import hashlib
import json
import socket
import struct
import threading
from pathlib import Path
from typing import Callable

from core import crypto

PORTA_PADRAO = 47892
MAGIC_SYNC = b"PSCSYNC1"


def _chave_lan(chave_cliente: bytes, uid: str) -> bytes:
    return hashlib.sha256(b"P2P-LAN-KEY:" + uid.encode("utf-8") + chave_cliente).digest()


class ServidorSyncP2P:
    """Servidor TCP leve que roda em segundo plano no dispositivo para receber/enviar deltas criptografados."""

    def __init__(
        self,
        uid: str,
        modulo: str,
        chave_cliente: bytes,
        obter_snapshot_fn: Callable[[], bytes],
        aplicar_snapshot_fn: Callable[[bytes], None],
        porta: int = PORTA_PADRAO,
    ):
        self.uid = uid
        self.modulo = modulo
        self.chave_lan = _chave_lan(chave_cliente, uid)
        self.obter_snapshot_fn = obter_snapshot_fn
        self.aplicar_snapshot_fn = aplicar_snapshot_fn
        self.porta = porta
        self._ativo = False
        self._sock: socket.socket | None = None
        self._thread: threading.Thread | None = None

    def iniciar(self) -> int:
        if self._ativo:
            return self.porta
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("0.0.0.0", self.porta))
        self.porta = self._sock.getsockname()[1]
        self._sock.listen(5)
        self._sock.settimeout(1.0)
        self._ativo = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self.porta

    def parar(self) -> None:
        self._ativo = False
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def _loop(self) -> None:
        while self._ativo and self._sock:
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._atender, args=(conn,), daemon=True).start()

    def _atender(self, conn: socket.socket) -> None:
        with conn:
            conn.settimeout(15.0)
            cab = _recv_exato(conn, 12)
            if not cab or cab[:8] != MAGIC_SYNC:
                return
            tam = struct.unpack("!I", cab[8:12])[0]
            if tam > 50 * 1024 * 1024:
                return
            payload_cifrado = _recv_exato(conn, tam)
            if not payload_cifrado:
                return
            aad = f"{self.uid}:{self.modulo}".encode("utf-8")
            try:
                bruto = crypto.descriptografar(self.chave_lan, payload_cifrado, aad=aad)
            except crypto.ErroCripto:
                return

            if bruto == b"PULL":
                snap = self.obter_snapshot_fn()
                resp = crypto.criptografar(self.chave_lan, snap, aad=aad)
                conn.sendall(MAGIC_SYNC + struct.pack("!I", len(resp)) + resp)
            elif bruto.startswith(b"PUSH:"):
                snap_recebido = bruto[5:]
                self.aplicar_snapshot_fn(snap_recebido)
                ack = crypto.criptografar(self.chave_lan, b"OK", aad=aad)
                conn.sendall(MAGIC_SYNC + struct.pack("!I", len(ack)) + ack)


def _recv_exato(sock: socket.socket, n: int) -> bytes | None:
    buf = bytearray()
    while len(buf) < n:
        parte = sock.recv(n - len(buf))
        if not parte:
            return None
        buf.extend(parte)
    return bytes(buf)


def enviar_para_dispositivo(ip_destino: str, porta: int, uid: str, modulo: str, chave_cliente: bytes, dados_db: bytes) -> bool:
    """Envia o banco atualizado diretamente para outro dispositivo do cliente na rede local."""
    chave_lan = _chave_lan(chave_cliente, uid)
    aad = f"{uid}:{modulo}".encode("utf-8")
    pacote = crypto.criptografar(chave_lan, b"PUSH:" + dados_db, aad=aad)
    with socket.create_connection((ip_destino, porta), timeout=10.0) as s:
        s.sendall(MAGIC_SYNC + struct.pack("!I", len(pacote)) + pacote)
        cab = _recv_exato(s, 12)
        if not cab or cab[:8] != MAGIC_SYNC:
            return False
        tam = struct.unpack("!I", cab[8:12])[0]
        resp = _recv_exato(s, tam)
        if not resp:
            return False
        return crypto.descriptografar(chave_lan, resp, aad=aad) == b"OK"


def puxar_de_dispositivo(ip_origem: str, porta: int, uid: str, modulo: str, chave_cliente: bytes) -> bytes:
    """Busca o banco atualizado diretamente de outro dispositivo do cliente na rede local."""
    chave_lan = _chave_lan(chave_cliente, uid)
    aad = f"{uid}:{modulo}".encode("utf-8")
    pacote = crypto.criptografar(chave_lan, b"PULL", aad=aad)
    with socket.create_connection((ip_origem, porta), timeout=10.0) as s:
        s.sendall(MAGIC_SYNC + struct.pack("!I", len(pacote)) + pacote)
        cab = _recv_exato(s, 12)
        if not cab or cab[:8] != MAGIC_SYNC:
            raise ConnectionError("Resposta inválida do dispositivo pareado.")
        tam = struct.unpack("!I", cab[8:12])[0]
        resp = _recv_exato(s, tam)
        if not resp:
            raise ConnectionError("Conexão interrompida durante a sincronização.")
        return crypto.descriptografar(chave_lan, resp, aad=aad)


def ip_local_sugerido() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
