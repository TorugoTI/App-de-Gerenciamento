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
    QWidget,
)

from core.config import MODULOS_DISPONIVEIS
from core.contas import CodigoInvalido, PerfilUsuario, ServicoConta
from core.firebase_rest import ErroFirebase
from ui.components import BotaoPrincipal
from ui.theme import ajustar_janela_na_tela, envolver_em_scroll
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
        self._montar()
        ajustar_janela_na_tela(self, 470, 580, min_w=350, min_h=420)

    def _montar(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        conteudo = QWidget()
        lay = QVBoxLayout(conteudo)
        lay.setContentsMargins(32, 24, 32, 24)
        lay.setSpacing(10)

        titulo = QLabel("Criar nova conta")
        titulo.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(titulo)

        sub = QLabel("Informe o código de convite fornecido pelo administrador.")
        sub.setObjectName("lblMuted")
        sub.setWordWrap(True)
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(sub)

        # Código + botão validar plano
        row_cod = QHBoxLayout()
        self.txt_codigo = self._campo("Código de convite (16 caracteres)")
        self.txt_codigo.setMaxLength(20)
        self.txt_codigo.textChanged.connect(self._maiusculo)

        self.btn_verificar = QPushButton("Verificar")
        self.btn_verificar.clicked.connect(self._verificar_codigo)
        row_cod.addWidget(self.txt_codigo, stretch=1)
        row_cod.addWidget(self.btn_verificar)
        lay.addLayout(row_cod)

        # Caixa de seleção de sistemas (aparece quando o convite é multi/especial)
        self.box_sistemas = QFrame()
        self.box_sistemas.setObjectName("cardSurface")
        box_lay = QVBoxLayout(self.box_sistemas)
        self.lbl_plano = QLabel("Sistemas habilitados neste convite:")
        self.lbl_plano.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        box_lay.addWidget(self.lbl_plano)

        for chave, nome in MODULOS_DISPONIVEIS.items():
            chk = QCheckBox(nome)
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
        self.lbl_erro.setObjectName("lblErro")
        self.lbl_erro.setWordWrap(True)
        lay.addWidget(self.lbl_erro)

        self.btn_criar = BotaoPrincipal("Criar conta")
        self.btn_criar.setObjectName("btnAccent")
        self.btn_criar.clicked.connect(self._enviar)
        lay.addWidget(self.btn_criar)

        btn_voltar = QPushButton("Já tenho conta")
        btn_voltar.setObjectName("btnLink")
        btn_voltar.setFlat(True)
        btn_voltar.clicked.connect(self.reject)
        lay.addWidget(btn_voltar)
        lay.addStretch()

        root.addWidget(envolver_em_scroll(conteudo))

    def _campo(self, placeholder: str, senha: bool = False) -> QLineEdit:
        c = QLineEdit()
        c.setPlaceholderText(placeholder)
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
