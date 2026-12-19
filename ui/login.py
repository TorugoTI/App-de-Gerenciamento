from __future__ import annotations
from core.sessao_local import carregar_email_sessao, salvar_email_sessao
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from core import crypto
from core.contas import ChaveIndisponivel, PerfilUsuario, SemLicenca, ServicoConta
from core.firebase_rest import ErroFirebase
from ui.components import BotaoPrincipal, COR_BEGE_FUNDO, COR_TEXTO_ESCURO
from ui.recuperar_senha import JanelaRecuperacao
from ui.registro import TelaRegistro
from ui.util import RodarTarefa


class TelaLogin(QDialog):
    autenticado = pyqtSignal(object)  # PerfilUsuario | None (modo demo)

    def __init__(self, servico_conta: ServicoConta | None, erro_config: str | None = None, parent=None):
        super().__init__(parent)
        self.servico = servico_conta
        self.erro_config = erro_config
        self._tarefa: RodarTarefa | None = None
        self.setWindowTitle("Acesso ao Sistema Multi-Negócios")
        self.setFixedSize(430, 440)
        self.setStyleSheet(f"background-color: {COR_BEGE_FUNDO};")
        self._montar()

    def _montar(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 30, 36, 30)
        lay.setSpacing(12)

        titulo = QLabel("Bem-vindo ao Sistema")
        titulo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        titulo.setStyleSheet(f"color: {COR_TEXTO_ESCURO};")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(titulo)

        self.txt_email = QLineEdit()
        self.txt_email.setPlaceholderText("E-mail")
        self.txt_email.setStyleSheet(
            "background: white; color: #3A3530; padding: 10px; border: 1px solid #D1C7BD; border-radius: 6px;"
        )

        self.txt_senha = QLineEdit()
        self.txt_senha.setPlaceholderText("Senha")
        self.txt_senha.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_senha.setStyleSheet(self.txt_email.styleSheet())
        self.txt_senha.returnPressed.connect(self._entrar)

        lay.addWidget(self.txt_email)
        lay.addWidget(self.txt_senha)

        sessao = carregar_email_sessao()
        if sessao.get("email"):
            self.txt_email.setText(sessao["email"])
            self.txt_senha.setFocus()

        self.lbl_erro = QLabel(self.erro_config or "")
        self.lbl_erro.setWordWrap(True)
        self.lbl_erro.setStyleSheet("color: #BA3C2A; font-size: 11px;")
        lay.addWidget(self.lbl_erro)

        self.btn_entrar = BotaoPrincipal("Entrar")
        self.btn_entrar.clicked.connect(self._entrar)
        self.btn_entrar.setEnabled(self.servico is not None)
        lay.addWidget(self.btn_entrar)

        links = QHBoxLayout()
        btn_criar = QPushButton("Tenho um código de convite")
        btn_criar.setFlat(True)
        btn_criar.setStyleSheet("color: #5C534E; text-decoration: underline; font-size: 11px;")
        btn_criar.clicked.connect(self._abrir_registro)
        btn_criar.setEnabled(self.servico is not None)

        btn_esqueci = QPushButton("Esqueci minha senha")
        btn_esqueci.setFlat(True)
        btn_esqueci.setStyleSheet("color: #5C534E; text-decoration: underline; font-size: 11px;")
        btn_esqueci.clicked.connect(self._esqueci_senha)
        btn_esqueci.setEnabled(self.servico is not None)

        links.addWidget(btn_criar)
        links.addStretch()
        links.addWidget(btn_esqueci)
        lay.addLayout(links)

        btn_demo = QPushButton("Entrar em Modo Demonstração (todos os sistemas)")
        btn_demo.setStyleSheet("background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 9px; border-radius: 6px;")
        btn_demo.clicked.connect(self._entrar_demo)
        lay.addWidget(btn_demo)

    def _entrar(self):
        self.lbl_erro.setText("")
        email = self.txt_email.text().strip()
        senha = self.txt_senha.text()
        if not email or not senha:
            self.lbl_erro.setText("Informe e-mail e senha.")
            return
        self.btn_entrar.setEnabled(False)
        self.btn_entrar.setText("Entrando...")
        self._tarefa = RodarTarefa(lambda: self.servico.entrar(email, senha), self)
        self._tarefa.concluido.connect(self._entrou)
        self._tarefa.falhou.connect(self._falhou)
        self._tarefa.start()

    def _entrou(self, perfil: PerfilUsuario):
        self.btn_entrar.setEnabled(True)
        self.btn_entrar.setText("Entrar")
        refresh_token = (
            getattr(perfil, "refresh_token", None)
            or getattr(getattr(self.servico, "fb", None), "refresh_token", None)
        )
        salvar_email_sessao(perfil.email, refresh_token=refresh_token, lembrar_sessao=True)
        self.autenticado.emit(perfil)
        self.accept()

    def _falhou(self, err: Exception):
        self.btn_entrar.setEnabled(True)
        self.btn_entrar.setText("Entrar")
        if isinstance(err, ChaveIndisponivel):
            self._recuperar_chave(err.uid)
        elif isinstance(err, (SemLicenca, ErroFirebase)):
            self.lbl_erro.setText(str(err))
        else:
            QMessageBox.critical(self, "Erro", f"Falha ao conectar:\n{err}")

    def _recuperar_chave(self, uid: str):
        resp = QMessageBox.question(
            self,
            "Chave de Criptografia Necessária",
            "Sua senha foi redefinida ou você está em um novo aparelho."
            "Deseja selecionar seu Arquivo de Chave (.json) agora?"
            "(Clique em 'Não' para digitar o código de recuperação manualmente.)",
        )
        origem = ""
        if resp == QMessageBox.StandardButton.Yes:
            arq, _ = QFileDialog.getOpenFileName(self, "Selecionar Arquivo de Chave", "", "Arquivo de Chave (*.json *.txt)")
            if not arq:
                return
            origem = arq
        else:
            codigo, ok = QInputDialog.getText(
                self,
                "Código de recuperação",
                "Digite seu código de recuperação exclusivo:",
            )
            if not ok or not codigo.strip():
                return
            origem = codigo.strip()

        try:
            chave = self.servico.recuperar_chave(uid, origem, self.txt_senha.text())
        except (crypto.ErroCripto, ErroFirebase, OSError) as e:
            self.lbl_erro.setText(str(e))
            return
        self.autenticado.emit(PerfilUsuario(uid=uid, email=self.txt_email.text().strip(), modulo="petshop", chave=chave))
        self.accept()

    def _abrir_registro(self):
        dlg = TelaRegistro(self.servico, self)
        dlg.registrado.connect(self._entrou)
        dlg.exec()

    def _esqueci_senha(self):
        JanelaRecuperacao(self.servico.fb, self.txt_email.text().strip(), self).exec()

    def _entrar_demo(self):
        self.autenticado.emit(None)
        self.accept()
