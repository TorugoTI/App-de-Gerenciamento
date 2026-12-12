"""Tela de Perfil: conta, sistemas habilitados, chave exclusiva, backup e sincronização P2P."""
from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core import crypto, sync_p2p
from core.backup import BackupInvalido, InfoBackup
from core.config import MODULOS_DISPONIVEIS
from core.firebase_rest import ErroFirebase
from core.paths import pasta_backups_locais
from core.sessao import Sessao, marcar_backup_feito, ultimo_backup
from data.database import BancoDeDados
from ui.components import BotaoPrincipal, COR_TEXTO_ESCURO
from ui.util import RodarTarefa


class TelaPerfil(QWidget):
    banco_restaurado = pyqtSignal()
    sair_solicitado = pyqtSignal()
    modulos_atualizados = pyqtSignal()

    def __init__(self, sessao: Sessao | None, banco: BancoDeDados):
        super().__init__()
        self.sessao = sessao
        self.banco = banco
        self._tarefas: list[RodarTarefa] = []
        self._montar()

    def _montar(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(12)

        titulo = QLabel("Minha Conta, Sistemas & Privacidade")
        titulo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        titulo.setStyleSheet(f"color: {COR_TEXTO_ESCURO};")
        lay.addWidget(titulo)

        if self.sessao is None:
            aviso = QLabel(
                "Modo Demonstração ativo: faça login com uma conta para gerenciar planos, "
                "sistemas habilitados, chave de recuperação, backup na nuvem e sincronização P2P."
            )
            aviso.setWordWrap(True)
            aviso.setStyleSheet("color: #5C534E; font-size: 13px; padding: 12px;")
            lay.addWidget(aviso)
            lay.addStretch()
            return

        # ---- Cartão: Conta & Sistemas ----
        c1 = self._cartao("Conta, Plano & Sistemas Habilitados")
        f1 = QFormLayout()
        f1.addRow("E-mail:", QLabel(self.sessao.email))
        f1.addRow("Módulo atual:", QLabel(MODULOS_DISPONIVEIS.get(self.sessao.modulo_ativo, self.sessao.modulo_ativo)))
        habilitados_txt = ", ".join(MODULOS_DISPONIVEIS.get(m, m) for m in self.sessao.perfil.modulos_habilitados)
        self.lbl_habilitados = QLabel(f"{habilitados_txt}  (Plano: {self.sessao.perfil.plano.upper()} — máx. {self.sessao.perfil.max_sistemas})")
        self.lbl_habilitados.setWordWrap(True)
        f1.addRow("Sistemas ativos:", self.lbl_habilitados)
        c1.layout().addLayout(f1)

        row_add_mod = QHBoxLayout()
        self.cb_novo_mod = QComboBox()
        for k, nome in MODULOS_DISPONIVEIS.items():
            if k not in self.sessao.perfil.modulos_habilitados:
                self.cb_novo_mod.addItem(nome, k)
        btn_add_mod = QPushButton("➕ Habilitar Outro Sistema nesta Conta")
        btn_add_mod.setStyleSheet("background-color: #2980B9; color: white; font-weight: bold; padding: 8px 12px; border-radius: 6px;")
        btn_add_mod.clicked.connect(self._habilitar_novo_sistema)
        row_add_mod.addWidget(self.cb_novo_mod)
        row_add_mod.addWidget(btn_add_mod)
        c1.layout().addLayout(row_add_mod)

        botoes_conta = QHBoxLayout()
        btn_chave = QPushButton("🔑 Ver Código de Recuperação")
        btn_chave.setStyleSheet("background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 8px 12px; border-radius: 6px;")
        btn_chave.clicked.connect(self._mostrar_codigo)

        btn_exportar_chave = QPushButton("💾 Exportar Arquivo de Chave (.json)")
        btn_exportar_chave.setStyleSheet("background-color: #8CA485; color: #3A3530; font-weight: bold; padding: 8px 12px; border-radius: 6px;")
        btn_exportar_chave.clicked.connect(self._exportar_chave)

        btn_senha = QPushButton("Alterar senha")
        btn_senha.setStyleSheet(btn_chave.styleSheet())
        btn_senha.clicked.connect(self._alterar_senha)

        btn_sair = QPushButton("Sair da conta")
        btn_sair.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px 12px; border-radius: 6px;")
        btn_sair.clicked.connect(self.sair_solicitado.emit)

        botoes_conta.addWidget(btn_chave)
        botoes_conta.addWidget(btn_exportar_chave)
        botoes_conta.addWidget(btn_senha)
        botoes_conta.addStretch()
        botoes_conta.addWidget(btn_sair)
        c1.layout().addLayout(botoes_conta)
        lay.addWidget(c1)

        # ---- Cartão: Sincronização Direta P2P (Sem Nuvem) ----
        c_p2p = self._cartao("Sincronização Direta entre Aparelhos do Cliente (Rede Local / P2P)")
        lbl_p2p = QLabel(
            f"IP local deste aparelho: {sync_p2p.ip_local_sugerido()} (Porta {sync_p2p.PORTA_PADRAO}). "
            "Os dados são transferidos diretamente entre seus dispositivos com criptografia AES-256 sem passar por servidores."
        )
        lbl_p2p.setWordWrap(True)
        lbl_p2p.setStyleSheet("color: #5C534E; font-size: 11px;")
        c_p2p.layout().addWidget(lbl_p2p)

        row_p2p = QHBoxLayout()
        self.txt_ip_par = QLineEdit()
        self.txt_ip_par.setPlaceholderText("IP do outro aparelho (ex: 192.168.1.15)")
        self.txt_ip_par.setStyleSheet("background: white; padding: 7px; border: 1px solid #D1C7BD; border-radius: 5px;")

        btn_enviar_p2p = QPushButton("📤 Enviar Dados para Outro Aparelho")
        btn_enviar_p2p.setStyleSheet("background-color: #8CA485; color: #3A3530; font-weight: bold; padding: 8px 12px; border-radius: 6px;")
        btn_enviar_p2p.clicked.connect(self._enviar_p2p)

        btn_puxar_p2p = QPushButton("📥 Receber Dados de Outro Aparelho")
        btn_puxar_p2p.setStyleSheet("background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 8px 12px; border-radius: 6px;")
        btn_puxar_p2p.clicked.connect(self._puxar_p2p)

        row_p2p.addWidget(self.txt_ip_par, stretch=1)
        row_p2p.addWidget(btn_enviar_p2p)
        row_p2p.addWidget(btn_puxar_p2p)
        c_p2p.layout().addLayout(row_p2p)
        lay.addWidget(c_p2p)

        # ---- Cartão: Backup Criptografado & Anonimizado ----
        c2 = self._cartao(f"Backup Criptografado na Nuvem — Módulo: {self.sessao.modulo_ativo.upper()}")
        self.lbl_ultimo = QLabel(self._texto_ultimo_backup())
        self.lbl_ultimo.setStyleSheet("color: #5C534E; font-size: 11px;")
        c2.layout().addWidget(self.lbl_ultimo)

        self.lista_backups = QListWidget()
        self.lista_backups.setMaximumHeight(130)
        self.lista_backups.setStyleSheet("background: white; border: 1px solid #D1C7BD; border-radius: 6px;")
        c2.layout().addWidget(self.lista_backups)

        botoes_bkp = QHBoxLayout()
        self.btn_fazer = BotaoPrincipal("Fazer backup agora")
        self.btn_fazer.clicked.connect(self._fazer_backup)

        self.btn_restaurar = QPushButton("Restaurar selecionado")
        self.btn_restaurar.setStyleSheet("background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 9px 14px; border-radius: 6px;")
        self.btn_restaurar.clicked.connect(self._restaurar_selecionado)

        btn_local = QPushButton("Salvar cópia local (.db)")
        btn_local.setStyleSheet(self.btn_restaurar.styleSheet())
        btn_local.clicked.connect(self._backup_local)

        btn_atualizar = QPushButton("Atualizar lista")
        btn_atualizar.setStyleSheet(self.btn_restaurar.styleSheet())
        btn_atualizar.clicked.connect(self._carregar_lista)

        botoes_bkp.addWidget(self.btn_fazer)
        botoes_bkp.addWidget(self.btn_restaurar)
        botoes_bkp.addWidget(btn_local)
        botoes_bkp.addWidget(btn_atualizar)
        c2.layout().addLayout(botoes_bkp)
        lay.addWidget(c2)

        self._carregar_lista()

    def _cartao(self, titulo: str) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; }")
        v = QVBoxLayout(frame)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(8)
        lbl = QLabel(titulo)
        lbl.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        lbl.setStyleSheet("color: #3A3530; border: none;")
        v.addWidget(lbl)
        return frame

    def _texto_ultimo_backup(self) -> str:
        dt = ultimo_backup(self.sessao.uid, self.sessao.modulo_ativo)
        if dt is None:
            return "Nenhum backup realizado ainda para este módulo (pacientes/alunos são anonimizados antes do envio)."
        return f"Último backup deste módulo: {dt.astimezone().strftime('%d/%m/%Y às %H:%M')}"

    def _rodar(self, fn, on_ok, on_err=None):
        t = RodarTarefa(fn, self)
        self._tarefas.append(t)
        t.concluido.connect(lambda r: (self._tarefas.remove(t), on_ok(r)))
        t.falhou.connect(lambda e: (self._tarefas.remove(t), (on_err or self._erro)(e)))
        t.start()

    def _erro(self, err: Exception):
        QMessageBox.critical(self, "Erro", str(err))

    def _habilitar_novo_sistema(self):
        novo = self.cb_novo_mod.currentData()
        if not novo:
            QMessageBox.information(self, "Aviso", "Todos os sistemas já estão habilitados nesta conta!")
            return
        codigo_extra = None
        if len(self.sessao.perfil.modulos_habilitados) >= self.sessao.perfil.max_sistemas:
            cod, ok = QInputDialog.getText(
                self, "Código de Upgrade / Sistema Adicional",
                "Seu plano atual atingiu o limite de sistemas. Informe um código de convite adicional:"
            )
            if not ok or not cod.strip():
                return
            codigo_extra = cod.strip()
        try:
            lista = self.sessao.contas.adicionar_modulo_perfil(self.sessao.perfil, novo, codigo_extra)
            habilitados_txt = ", ".join(MODULOS_DISPONIVEIS.get(m, m) for m in lista)
            self.lbl_habilitados.setText(f"{habilitados_txt}  (Plano: {self.sessao.perfil.plano.upper()})")
            self.cb_novo_mod.removeItem(self.cb_novo_mod.currentIndex())
            self.modulos_atualizados.emit()
            QMessageBox.information(self, "Sistema Habilitado", "Novo sistema liberado! Use o seletor no menu lateral para alternar entre eles.")
        except Exception as e:
            QMessageBox.warning(self, "Não foi possível habilitar", str(e))

    def _mostrar_codigo(self):
        codigo = crypto.chave_para_codigo(self.sessao.perfil.chave)
        QMessageBox.information(self, "Código de recuperação exclusivo", f"Guarde este código em local seguro:{codigo}")

    def _exportar_chave(self):
        arq, _ = QFileDialog.getSaveFileName(
            self, "Exportar Arquivo de Chave", f"chave_recuperacao_{self.sessao.uid[:8]}.json", "Arquivo de Chave (*.json)"
        )
        if not arq:
            return
        crypto.exportar_arquivo_recuperacao(arq, self.sessao.email, self.sessao.uid, self.sessao.perfil.chave)
        QMessageBox.information(self, "Exportado", f"Arquivo de chave salvo com segurança em:{arq}")

    def _alterar_senha(self):
        atual, ok = QInputDialog.getText(self, "Alterar senha", "Senha atual:", QLineEdit.EchoMode.Password)
        if not ok or not atual:
            return
        nova, ok = QInputDialog.getText(self, "Alterar senha", "Nova senha (mínimo 8 caracteres):", QLineEdit.EchoMode.Password)
        if not ok or len(nova) < 8:
            QMessageBox.warning(self, "Senha curta", "Use pelo menos 8 caracteres.")
            return
        self._rodar(
            lambda: self.sessao.contas.alterar_senha(self.sessao.email, atual, nova, self.sessao.uid, self.sessao.perfil.chave),
            lambda _: QMessageBox.information(self, "Senha alterada", "Sua senha foi atualizada."),
        )

    def _enviar_p2p(self):
        ip = self.txt_ip_par.text().strip()
        if not ip:
            QMessageBox.warning(self, "IP necessário", "Informe o IP local do outro aparelho.")
            return
        snap = self.banco.exportar_snapshot()
        self._rodar(
            lambda: sync_p2p.enviar_para_dispositivo(ip, sync_p2p.PORTA_PADRAO, self.sessao.uid, self.sessao.modulo_ativo, self.sessao.perfil.chave, snap),
            lambda _: QMessageBox.information(self, "Sincronizado", "Dados enviados diretamente para o outro aparelho!"),
        )

    def _puxar_p2p(self):
        ip = self.txt_ip_par.text().strip()
        if not ip:
            QMessageBox.warning(self, "IP necessário", "Informe o IP local do outro aparelho.")
            return
        if QMessageBox.question(self, "Confirmar", "Substituir os dados locais deste módulo pelos do aparelho pareado?") != QMessageBox.StandardButton.Yes:
            return
        def _puxar():
            dados = sync_p2p.puxar_de_dispositivo(ip, sync_p2p.PORTA_PADRAO, self.sessao.uid, self.sessao.modulo_ativo, self.sessao.perfil.chave)
            self.banco.restaurar_de_bytes(dados)
        self._rodar(_puxar, lambda _: (self.banco_restaurado.emit(), QMessageBox.information(self, "Sincronizado", "Dados recebidos com sucesso!")))

    def _carregar_lista(self):
        self.lista_backups.clear()
        self.lista_backups.addItem("Carregando backups...")
        self._rodar(self.sessao.backup.listar, self._preencher_lista)

    def _preencher_lista(self, itens: list[InfoBackup]):
        self.lista_backups.clear()
        if not itens:
            self.lista_backups.addItem("Nenhum backup encontrado para este módulo.")
            return
        for b in itens:
            it = QListWidgetItem(b.rotulo)
            it.setData(100, b.id)
            self.lista_backups.addItem(it)

    def _fazer_backup(self):
        self.btn_fazer.setEnabled(False)
        self.btn_fazer.setText("Enviando...")
        blob = self.sessao.backup.preparar(self.banco.exportar_snapshot())

        def _ok(_):
            self.btn_fazer.setEnabled(True)
            self.btn_fazer.setText("Fazer backup agora")
            marcar_backup_feito(self.sessao.uid, self.sessao.modulo_ativo)
            self.lbl_ultimo.setText(self._texto_ultimo_backup())
            self._carregar_lista()
            QMessageBox.information(self, "Backup concluído", "Seus dados foram anonimizados, criptografados e salvos.")

        def _err(e):
            self.btn_fazer.setEnabled(True)
            self.btn_fazer.setText("Fazer backup agora")
            self._erro(e)

        self._rodar(lambda: self.sessao.backup.enviar_preparado(blob), _ok, _err)

    def _restaurar_selecionado(self):
        it = self.lista_backups.currentItem()
        vid = it.data(100) if it else None
        if not vid:
            QMessageBox.information(self, "Selecione", "Clique em um backup da lista para restaurar.")
            return
        if QMessageBox.question(self, "Restaurar backup", "Substituir os dados atuais deste módulo pelo backup selecionado?") != QMessageBox.StandardButton.Yes:
            return
        self.btn_restaurar.setEnabled(False)

        def _ok(dados: bytes):
            self.btn_restaurar.setEnabled(True)
            try:
                self.banco.restaurar_de_bytes(dados)
            except ValueError as e:
                QMessageBox.critical(self, "Backup inválido", str(e))
                return
            self.banco_restaurado.emit()
            QMessageBox.information(self, "Restaurado", "Dados restaurados! Se você usa bancos no Contador Pessoal, reconecte sua sessão bancária.")

        def _err(e):
            self.btn_restaurar.setEnabled(True)
            msg = str(e) if isinstance(e, (BackupInvalido, ErroFirebase, crypto.ErroCripto)) else f"Falha: {e}"
            QMessageBox.critical(self, "Não foi possível restaurar", msg)

        self._rodar(lambda: self.sessao.backup.baixar(vid), _ok, _err)

    def _backup_local(self):
        pasta = pasta_backups_locais(self.sessao.uid)
        destino = self.banco.backup_local(pasta)
        QMessageBox.information(self, "Cópia salva", f"Backup local salvo em:{destino}")
