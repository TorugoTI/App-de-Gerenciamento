"""Tela de registro com código de convite (plano simples ou multi-sistema)."""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from core.config import MODULOS_DISPONIVEIS
from core.contas import CodigoInvalido, PerfilUsuario, ServicoConta
from core.firebase_rest import ErroFirebase
from ui.components import BotaoPrincipal, COR_FUNDO_CREME, COR_TEXTO_ESCURO
from ui.util import RodarTarefa


class TelaRegistro(QDialog):
    registrado = pyqtSignal(object)  # PerfilUsuario

    def __init__(self, servico_conta: ServicoConta, parent=None):
        super().__init__(parent)
        self.servico = servico_conta
        self._tarefa: RodarTarefa | None = None
        self._convite_info: dict | None = None
        self._checks_modulos: dict[str, QCheckBox] = {}
        self.setWindowTitle("Criar Conta")
        self.setFixedSize(460, 560)
        self.setStyleSheet(f"background-color: {COR_FUNDO_CREME};")
        self._montar()

    def _montar(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 28, 36, 28)
        lay.setSpacing(10)

        titulo = QLabel("Criar nova conta")
        titulo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        titulo.setStyleSheet(f"color: {COR_TEXTO_ESCURO};")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(titulo)

        sub = QLabel("Informe o código de convite fornecido pelo administrador.")
        sub.setWordWrap(True)
        sub.setStyleSheet("color: #6E655F; font-size: 11px;")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(sub)

        # Código + botão validar plano
        row_cod = QHBoxLayout()
        self.txt_codigo = self._campo("Código de convite (16 caracteres)")
        self.txt_codigo.setMaxLength(20)
        self.txt_codigo.textChanged.connect(self._maiusculo)

        self.btn_verificar = QPushButton("Verificar")
        self.btn_verificar.setStyleSheet(
            "background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 10px 14px; border-radius: 6px;"
        )
        self.btn_verificar.clicked.connect(self._verificar_codigo)
        row_cod.addWidget(self.txt_codigo, stretch=1)
        row_cod.addWidget(self.btn_verificar)
        lay.addLayout(row_cod)

        # Caixa de seleção de sistemas (aparece quando o convite é multi/especial)
        self.box_sistemas = QFrame()
        self.box_sistemas.setStyleSheet(
            "QFrame { background: white; border: 1px solid #D1C7BD; border-radius: 6px; padding: 8px; }"
        )
        box_lay = QVBoxLayout(self.box_sistemas)
        self.lbl_plano = QLabel("Sistemas habilitados neste convite:")
        self.lbl_plano.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.lbl_plano.setStyleSheet("color: #3A3530; border: none;")
        box_lay.addWidget(self.lbl_plano)

        for chave, nome in MODULOS_DISPONIVEIS.items():
            chk = QCheckBox(nome)
            chk.setStyleSheet("color: #3A3530; border: none;")
            self._checks_modulos[chave] = chk
            box_lay.addWidget(chk)

        self.box_sistemas.setVisible(False)
        lay.addWidget(self.box_sistemas)

        self.txt_email = self._campo("E-mail")
        self.txt_senha = self._campo("Senha (mínimo 8 caracteres)", senha=True)
        self.txt_confirma = self._campo("Confirmar senha", senha=True)
        self.txt_confirma.returnPressed.connect(self._enviar)
        lay.addWidget(self.txt_email)
        lay.addWidget(self.txt_senha)
        lay.addWidget(self.txt_confirma)

        self.lbl_erro = QLabel("")
        self.lbl_erro.setWordWrap(True)
        self.lbl_erro.setStyleSheet("color: #BA3C2A; font-size: 11px;")
        lay.addWidget(self.lbl_erro)

        self.btn_criar = BotaoPrincipal("Criar conta")
        self.btn_criar.clicked.connect(self._enviar)
        lay.addWidget(self.btn_criar)

        btn_voltar = QPushButton("Já tenho conta")
        btn_voltar.setFlat(True)
        btn_voltar.setStyleSheet("color: #5C534E; text-decoration: underline;")
        btn_voltar.clicked.connect(self.reject)
        lay.addWidget(btn_voltar)

    def _campo(self, placeholder: str, senha: bool = False) -> QLineEdit:
        c = QLineEdit()
        c.setPlaceholderText(placeholder)
        c.setStyleSheet(
            "background: white; color: #3A3530; padding: 10px; border: 1px solid #D1C7BD; border-radius: 6px;"
        )
        if senha:
            c.setEchoMode(QLineEdit.EchoMode.Password)
        return c

    def _maiusculo(self, texto: str):
        pos = self.txt_codigo.cursorPosition()
        self.txt_codigo.blockSignals(True)
        self.txt_codigo.setText(texto.upper())
        self.txt_codigo.setCursorPosition(pos)
        self.txt_codigo.blockSignals(False)

    def _verificar_codigo(self):
        cod = self.txt_codigo.text().strip()
        if not cod:
            return
        self.lbl_erro.setText("")
        try:
            conv = self.servico.consultar_convite(cod)
        except (CodigoInvalido, ErroFirebase) as e:
            self.lbl_erro.setText(str(e))
            self.box_sistemas.setVisible(False)
            return

        self._convite_info = conv
        plano = conv.get("plano", "simples")
        max_s = int(conv.get("max_sistemas", 4 if plano == "multi" else 1))
        permitidos = conv.get("modulos_permitidos") or list(MODULOS_DISPONIVEIS.keys())
        mod_padrao = conv.get("modulo", "petshop")

        self.box_sistemas.setVisible(True)
        if plano == "multi" or max_s > 1:
            self.lbl_plano.setText(f"Convite Multi-Sistemas: escolha até {max_s} sistema(s):")
            for k, chk in self._checks_modulos.items():
                chk.setEnabled(k in permitidos)
                chk.setChecked(k == mod_padrao and k in permitidos)
        else:
            self.lbl_plano.setText("Convite Individual (1 sistema vinculado):")
            for k, chk in self._checks_modulos.items():
                chk.setChecked(k == mod_padrao)
                chk.setEnabled(False)

    def _enviar(self):
        self.lbl_erro.setText("")
        email = self.txt_email.text().strip()
        senha = self.txt_senha.text()
        conf = self.txt_confirma.text()
        codigo = self.txt_codigo.text().strip()

        if not codigo or not email or not senha:
            self.lbl_erro.setText("Preencha código, e-mail e senha.")
            return
        if len(senha) < 8:
            self.lbl_erro.setText("A senha precisa ter pelo menos 8 caracteres.")
            return
        if senha != conf:
            self.lbl_erro.setText("As senhas não coincidem.")
            return

        escolhidos = [k for k, chk in self._checks_modulos.items() if chk.isChecked()]
        if self._convite_info:
            max_s = int(self._convite_info.get("max_sistemas", 1))
            if len(escolhidos) == 0:
                self.lbl_erro.setText("Selecione pelo menos 1 sistema.")
                return
            if len(escolhidos) > max_s:
                self.lbl_erro.setText(f"Seu convite permite selecionar no máximo {max_s} sistema(s).")
                return

        self.btn_criar.setEnabled(False)
        self.btn_criar.setText("Criando conta...")
        self._tarefa = RodarTarefa(
            lambda: self.servico.registrar(email, senha, codigo, modulos_escolhidos=escolhidos or None),
            self,
        )
        self._tarefa.concluido.connect(self._ok)
        self._tarefa.falhou.connect(self._falhou)
        self._tarefa.start()

    def _ok(self, perfil: PerfilUsuario):
        self.btn_criar.setEnabled(True)
        self.btn_criar.setText("Criar conta")
        self.registrado.emit(perfil)
        self.accept()

    def _falhou(self, err: Exception):
        self.btn_criar.setEnabled(True)
        self.btn_criar.setText("Criar conta")
        if isinstance(err, (CodigoInvalido, ErroFirebase)):
            self.lbl_erro.setText(str(err))
        else:
            QMessageBox.critical(self, "Erro", f"Não foi possível criar a conta:\n{err}")
