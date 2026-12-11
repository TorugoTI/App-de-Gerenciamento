"""Módulo de Gestão para Psicanálise & Psicologia.

Inclui:
- Cadastro e prontuário resumido de analisandos/pacientes
- Agenda de sessões (Presencial / Online)
- Verificação de pagamento com anexo e hash SHA-256 de comprovante
- Levantamento de ganhos e gastos clínicos
- Anonimização automática no backup na nuvem
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

from PyQt6.QtCore import Qt, QTime
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from core.paths import pasta_comprovantes
from ui.components import BotaoPrincipal, CampoMoedaBancario, CampoTexto, COR_TEXTO_ESCURO, SeletorData


class ModuloPsicanaliseWidget(QWidget):
    def __init__(self, banco, sessao=None):
        super().__init__()
        self.banco = banco
        self.sessao = sessao
        self.comprovante_selecionado: str | None = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        topo = QHBoxLayout()
        titulo = QLabel("🛋️ Clínica de Psicanálise — Agenda, Pacientes & Financeiro")
        titulo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        titulo.setStyleSheet(f"color: {COR_TEXTO_ESCURO};")
        topo.addWidget(titulo)

        btn_reload = QPushButton("🔄 Atualizar Tudo")
        btn_reload.setStyleSheet("background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 8px 14px; border-radius: 6px;")
        btn_reload.clicked.connect(self.recarregar_tudo)
        topo.addWidget(btn_reload)
        layout.addLayout(topo)

        # Cards resumo
        cards = QHBoxLayout()
        self.card_ganhos = self._card("🟢 GANHOS VERIFICADOS", "R$ 0,00", "#8CA485")
        self.card_pendente = self._card("🟡 AGUARDANDO COMPROVANTE", "R$ 0,00", "#E6C15C")
        self.card_gastos = self._card("🔴 GASTOS DA CLÍNICA", "R$ 0,00", "#D1C7BD")
        self.card_saldo = self._card("⚫ SALDO LÍQUIDO", "R$ 0,00", "#CFE0C3")
        for c in (self.card_ganhos, self.card_pendente, self.card_gastos, self.card_saldo):
            cards.addWidget(c)
        layout.addLayout(cards)

        self.abas = QTabWidget()
        self.abas.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #D1C7BD; background: white; border-radius: 6px; }
            QTabBar::tab { background: #EFECE6; padding: 10px 18px; font-weight: bold; color: #3A3530; }
            QTabBar::tab:selected { background: white; border-bottom: 2px solid #8CA485; }
        """)

        self.tab_agenda = QWidget()
        self._montar_aba_agenda()
        self.tab_pacientes = QWidget()
        self._montar_aba_pacientes()
        self.tab_gastos = QWidget()
        self._montar_aba_gastos()

        self.abas.addTab(self.tab_agenda, "📅 Agenda & Comprovantes")
        self.abas.addTab(self.tab_pacientes, "👤 Analisandos / Pacientes")
        self.abas.addTab(self.tab_gastos, "📉 Levantamento de Gastos")
        layout.addWidget(self.abas)

        self.recarregar_tudo()

    def _card(self, titulo, valor, cor):
        box = QFrame()
        box.setStyleSheet(f"QFrame {{ background-color: {cor}; border-radius: 8px; padding: 10px; }}")
        lay = QVBoxLayout(box)
        l1 = QLabel(titulo)
        l1.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        l1.setStyleSheet("color: #3A3530; background: transparent;")
        l2 = QLabel(valor)
        l2.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        l2.setStyleSheet("color: #3A3530; background: transparent;")
        lay.addWidget(l1)
        lay.addWidget(l2)
        box.lbl_valor = l2
        return box

    # ------------------------------------------------------------- AGENDA
    def _montar_aba_agenda(self):
        lay = QHBoxLayout(self.tab_agenda)

        esq = QVBoxLayout()
        self.tabela_sessoes = QTableWidget()
        cols = ["ID", "Analisando", "Data", "Hora", "Modalidade", "Valor", "Sessão", "Pagamento", "Comprovante"]
        self.tabela_sessoes.setColumnCount(len(cols))
        self.tabela_sessoes.setHorizontalHeaderLabels(cols)
        self.tabela_sessoes.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela_sessoes.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabela_sessoes.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        esq.addWidget(self.tabela_sessoes)

        acoes = QHBoxLayout()
        btn_anexar = QPushButton("📎 Anexar & Verificar Comprovante")
        btn_anexar.setStyleSheet("background-color: #2E7D32; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_anexar.clicked.connect(self.anexar_comprovante_sessao)

        btn_abrir_comp = QPushButton("🔍 Abrir Comprovante")
        btn_abrir_comp.setStyleSheet("background-color: #2980B9; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_abrir_comp.clicked.connect(self.abrir_comprovante_selecionado)

        btn_realizada = QPushButton("✅ Marcar Sessão Realizada")
        btn_realizada.setStyleSheet("background-color: #8CA485; color: #3A3530; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_realizada.clicked.connect(self.marcar_sessao_realizada)

        btn_excluir = QPushButton("🗑️ Excluir")
        btn_excluir.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_excluir.clicked.connect(self.excluir_sessao)

        acoes.addWidget(btn_anexar)
        acoes.addWidget(btn_abrir_comp)
        acoes.addWidget(btn_realizada)
        acoes.addWidget(btn_excluir)
        esq.addLayout(acoes)
        lay.addLayout(esq, stretch=3)

        # Formulário nova sessão
        dir_box = QFrame()
        dir_box.setFixedWidth(330)
        dir_box.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; padding: 10px; }")
        form_lay = QVBoxLayout(dir_box)
        lbl_f = QLabel("📅 Agendar Nova Sessão")
        lbl_f.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl_f)

        form = QFormLayout()
        self.cb_paciente = QComboBox()
        self.cb_paciente.currentIndexChanged.connect(self._ao_selecionar_paciente)
        self.cal_sessao = SeletorData()
        self.time_sessao = QTimeEdit(QTime(14, 0))
        self.cb_modalidade = QComboBox()
        self.cb_modalidade.addItems(["Presencial", "Online"])
        self.txt_valor_sessao = CampoMoedaBancario()
        self.cb_forma_pgto = QComboBox()
        self.cb_forma_pgto.addItems(["Pix", "Transferência", "Dinheiro", "Cartão"])
        self.cb_status_pgto = QComboBox()
        self.cb_status_pgto.addItems(["Pendente", "Aguardando Comprovante", "Verificado"])

        self.lbl_comp_novo = QLabel("Nenhum arquivo anexado")
        self.lbl_comp_novo.setStyleSheet("color: #666; font-size: 11px;")
        btn_escolher_comp = QPushButton("📎 Selecionar Comprovante...")
        btn_escolher_comp.clicked.connect(self._escolher_comprovante_novo)

        form.addRow("Analisando:", self.cb_paciente)
        form.addRow("Data:", self.cal_sessao)
        form.addRow("Horário:", self.time_sessao)
        form.addRow("Modalidade:", self.cb_modalidade)
        form.addRow("Valor:", self.txt_valor_sessao)
        form.addRow("Forma Pgto:", self.cb_forma_pgto)
        form.addRow("Status Pgto:", self.cb_status_pgto)
        form.addRow(btn_escolher_comp, self.lbl_comp_novo)
        form_lay.addLayout(form)

        btn_salvar = BotaoPrincipal("Salvar Sessão")
        btn_salvar.clicked.connect(self.salvar_sessao)
        form_lay.addWidget(btn_salvar)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def _escolher_comprovante_novo(self):
        arq, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Comprovante", "", "Comprovantes (*.png *.jpg *.jpeg *.pdf *.webp)"
        )
        if arq:
            self.comprovante_selecionado = arq
            self.lbl_comp_novo.setText(Path(arq).name)
            self.cb_status_pgto.setCurrentText("Verificado")

    def _guardar_arquivo_comprovante(self, origem: str) -> tuple[str, str]:
        dados = Path(origem).read_bytes()
        sha = hashlib.sha256(dados).hexdigest()
        if self.sessao:
            pasta = pasta_comprovantes(self.sessao.uid, "psicanalise")
            destino = pasta / f"{sha[:12]}_{Path(origem).name}"
            shutil.copy2(origem, destino)
            return str(destino), sha
        return origem, sha

    def _ao_selecionar_paciente(self):
        pid = self.cb_paciente.currentData()
        if not pid:
            return
        row = self.banco.conexao.execute("SELECT valor_sessao FROM pacientes_psicanalise WHERE id = ?", (pid,)).fetchone()
        if row:
            self.txt_valor_sessao.setText(f"{row[0]:.2f}".replace(".", ","))

    def salvar_sessao(self):
        pid = self.cb_paciente.currentData()
        if not pid:
            QMessageBox.warning(self, "Aviso", "Cadastre um analisando/paciente primeiro.")
            return
        data_s = self.cal_sessao.date().toString("yyyy-MM-dd")
        hora_s = self.time_sessao.time().toString("hh:mm")
        mod = self.cb_modalidade.currentText()
        valor = self.txt_valor_sessao.pegar_valor_float()
        forma = self.cb_forma_pgto.currentText()
        status_pg = self.cb_status_pgto.currentText()

        caminho_salvo, hash_comp = None, None
        if self.comprovante_selecionado:
            caminho_salvo, hash_comp = self._guardar_arquivo_comprovante(self.comprovante_selecionado)

        self.banco.conexao.execute(
            """INSERT INTO sessoes_psicanalise
               (paciente_id, data_sessao, hora_sessao, modalidade, valor, status_sessao, status_pagamento, forma_pagamento, caminho_comprovante, hash_comprovante)
               VALUES (?, ?, ?, ?, ?, 'Agendada', ?, ?, ?, ?)""",
            (pid, data_s, hora_s, mod, valor, status_pg, forma, caminho_salvo, hash_comp),
        )
        self.banco.conexao.commit()
        self.comprovante_selecionado = None
        self.lbl_comp_novo.setText("Nenhum arquivo anexado")
        self.recarregar_tudo()
        QMessageBox.information(self, "Sucesso", "Sessão agendada!")

    def anexar_comprovante_sessao(self):
        row = self.tabela_sessoes.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Aviso", "Selecione uma sessão na tabela.")
            return
        sid = int(self.tabela_sessoes.item(row, 0).text())
        arq, _ = QFileDialog.getOpenFileName(
            self, "Anexar Comprovante de Pagamento", "", "Comprovantes (*.png *.jpg *.jpeg *.pdf *.webp)"
        )
        if not arq:
            return
        caminho_salvo, sha = self._guardar_arquivo_comprovante(arq)
        # Verifica duplicidade de comprovante
        dup = self.banco.conexao.execute(
            "SELECT id FROM sessoes_psicanalise WHERE hash_comprovante = ? AND id != ?", (sha, sid)
        ).fetchone()
        if dup:
            resp = QMessageBox.question(
                self, "Comprovante Duplicado",
                f"Este mesmo arquivo já foi anexado na sessão ID {dup[0]}. Deseja vincular mesmo assim?"
            )
            if resp != QMessageBox.StandardButton.Yes:
                return

        self.banco.conexao.execute(
            """UPDATE sessoes_psicanalise
               SET status_pagamento = 'Verificado', caminho_comprovante = ?, hash_comprovante = ?
               WHERE id = ?""",
            (caminho_salvo, sha, sid),
        )
        self.banco.conexao.commit()
        self.recarregar_tudo()
        QMessageBox.information(self, "Verificado", "Comprovante anexado e pagamento marcado como Verificado!")

    def abrir_comprovante_selecionado(self):
        row = self.tabela_sessoes.currentRow()
        if row < 0:
            return
        sid = int(self.tabela_sessoes.item(row, 0).text())
        res = self.banco.conexao.execute("SELECT caminho_comprovante FROM sessoes_psicanalise WHERE id = ?", (sid,)).fetchone()
        if not res or not res[0] or res[0] == "[LOCAL]":
            QMessageBox.information(self, "Comprovante", "Nenhum arquivo de comprovante local anexado nesta sessão.")
            return
        caminho = res[0]
        if not os.path.exists(caminho):
            QMessageBox.warning(self, "Arquivo não encontrado", f"Arquivo não localizado em:
{caminho}")
            return
        if hasattr(os, "startfile"):
            os.startfile(caminho)
        else:
            QMessageBox.information(self, "Comprovante", f"Arquivo salvo em:
{caminho}")

    def marcar_sessao_realizada(self):
        row = self.tabela_sessoes.currentRow()
        if row < 0:
            return
        sid = int(self.tabela_sessoes.item(row, 0).text())
        self.banco.conexao.execute("UPDATE sessoes_psicanalise SET status_sessao = 'Realizada' WHERE id = ?", (sid,))
        self.banco.conexao.commit()
        self.recarregar_tudo()

    def excluir_sessao(self):
        row = self.tabela_sessoes.currentRow()
        if row < 0:
            return
        sid = int(self.tabela_sessoes.item(row, 0).text())
        if QMessageBox.question(self, "Confirmar", f"Excluir sessão ID {sid}?") == QMessageBox.StandardButton.Yes:
            self.banco.conexao.execute("DELETE FROM sessoes_psicanalise WHERE id = ?", (sid,))
            self.banco.conexao.commit()
            self.recarregar_tudo()

    # ---------------------------------------------------------- PACIENTES
    def _montar_aba_pacientes(self):
        lay = QHBoxLayout(self.tab_pacientes)

        esq = QVBoxLayout()
        self.tabela_pacientes = QTableWidget()
        cols = ["ID", "Analisando", "Telefone", "E-mail", "Valor Sessão", "Frequência", "Anotações"]
        self.tabela_pacientes.setColumnCount(len(cols))
        self.tabela_pacientes.setHorizontalHeaderLabels(cols)
        self.tabela_pacientes.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela_pacientes.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        esq.addWidget(self.tabela_pacientes)

        btn_exc = QPushButton("🗑️ Excluir Analisando")
        btn_exc.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_exc.clicked.connect(self.excluir_paciente)
        esq.addWidget(btn_exc)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setFixedWidth(330)
        dir_box.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; padding: 10px; }")
        form_lay = QVBoxLayout(dir_box)
        lbl = QLabel("👤 Novo Analisando")
        lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl)

        form = QFormLayout()
        self.txt_pac_nome = CampoTexto("Nome completo")
        self.txt_pac_tel = CampoTexto("(00) 00000-0000")
        self.txt_pac_email = CampoTexto("email@exemplo.com")
        self.txt_pac_valor = CampoMoedaBancario()
        self.txt_pac_valor.setText("150,00")
        self.cb_pac_freq = QComboBox()
        self.cb_pac_freq.addItems(["Semanal", "Quinzenal", "2x por Semana", "Avulsa"])
        self.txt_pac_obs = QTextEdit()
        self.txt_pac_obs.setMaximumHeight(80)
        self.txt_pac_obs.setPlaceholderText("Observações iniciais (anonimizadas no backup em nuvem)")

        form.addRow("Nome:", self.txt_pac_nome)
        form.addRow("Telefone:", self.txt_pac_tel)
        form.addRow("E-mail:", self.txt_pac_email)
        form.addRow("Valor Sessão:", self.txt_pac_valor)
        form.addRow("Frequência:", self.cb_pac_freq)
        form.addRow("Notas:", self.txt_pac_obs)
        form_lay.addLayout(form)

        btn_add = BotaoPrincipal("Cadastrar Analisando")
        btn_add.clicked.connect(self.salvar_paciente)
        form_lay.addWidget(btn_add)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def salvar_paciente(self):
        nome = self.txt_pac_nome.text().strip()
        if not nome:
            QMessageBox.warning(self, "Aviso", "Informe o nome do analisando.")
            return
        self.banco.conexao.execute(
            """INSERT INTO pacientes_psicanalise (nome, telefone, email, valor_sessao, frequencia, observacoes_clinicas)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                nome,
                self.txt_pac_tel.text().strip(),
                self.txt_pac_email.text().strip(),
                self.txt_pac_valor.pegar_valor_float(),
                self.cb_pac_freq.currentText(),
                self.txt_pac_obs.toPlainText().strip(),
            ),
        )
        self.banco.conexao.commit()
        self.txt_pac_nome.clear()
        self.txt_pac_tel.clear()
        self.txt_pac_email.clear()
        self.txt_pac_obs.clear()
        self.recarregar_tudo()

    def excluir_paciente(self):
        row = self.tabela_pacientes.currentRow()
        if row < 0:
            return
        pid = int(self.tabela_pacientes.item(row, 0).text())
        if QMessageBox.question(self, "Confirmar", "Excluir analisando e suas sessões?") == QMessageBox.StandardButton.Yes:
            self.banco.conexao.execute("DELETE FROM pacientes_psicanalise WHERE id = ?", (pid,))
            self.banco.conexao.commit()
            self.recarregar_tudo()

    # ------------------------------------------------------------- GASTOS
    def _montar_aba_gastos(self):
        lay = QHBoxLayout(self.tab_gastos)

        esq = QVBoxLayout()
        self.tabela_gastos = QTableWidget()
        cols = ["ID", "Descrição", "Categoria", "Data", "Valor"]
        self.tabela_gastos.setColumnCount(len(cols))
        self.tabela_gastos.setHorizontalHeaderLabels(cols)
        self.tabela_gastos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        esq.addWidget(self.tabela_gastos)

        btn_exc = QPushButton("🗑️ Excluir Gasto")
        btn_exc.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_exc.clicked.connect(self.excluir_gasto)
        esq.addWidget(btn_exc)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setFixedWidth(330)
        dir_box.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; padding: 10px; }")
        form_lay = QVBoxLayout(dir_box)
        lbl = QLabel("📉 Registrar Gasto Clínico")
        lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl)

        form = QFormLayout()
        self.txt_gasto_desc = CampoTexto("Ex: Aluguel sala, Supervisão, CRP")
        self.cb_gasto_cat = QComboBox()
        self.cb_gasto_cat.addItems(["Consultório / Sala", "Supervisão / Formação", "Conselho / Impostos", "Internet / Software", "Outros"])
        self.txt_gasto_val = CampoMoedaBancario()
        self.cal_gasto = SeletorData()
        form.addRow("Descrição:", self.txt_gasto_desc)
        form.addRow("Categoria:", self.cb_gasto_cat)
        form.addRow("Valor:", self.txt_gasto_val)
        form.addRow("Data:", self.cal_gasto)
        form_lay.addLayout(form)

        btn_add = BotaoPrincipal("Registrar Gasto")
        btn_add.clicked.connect(self.salvar_gasto)
        form_lay.addWidget(btn_add)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def salvar_gasto(self):
        desc = self.txt_gasto_desc.text().strip()
        if not desc:
            return
        self.banco.conexao.execute(
            "INSERT INTO gastos (descricao, categoria, valor, data_gasto) VALUES (?, ?, ?, ?)",
            (desc, self.cb_gasto_cat.currentText(), self.txt_gasto_val.pegar_valor_float(), self.cal_gasto.date().toString("yyyy-MM-dd")),
        )
        self.banco.conexao.commit()
        self.txt_gasto_desc.clear()
        self.txt_gasto_val.clear()
        self.recarregar_tudo()

    def excluir_gasto(self):
        row = self.tabela_gastos.currentRow()
        if row < 0:
            return
        gid = int(self.tabela_gastos.item(row, 0).text())
        self.banco.conexao.execute("DELETE FROM gastos WHERE id = ?", (gid,))
        self.banco.conexao.commit()
        self.recarregar_tudo()

    # ---------------------------------------------------------- RELOAD
    def recarregar_tudo(self):
        if not self.banco or not self.banco.conexao:
            return
        cur = self.banco.conexao.cursor()

        # Pacientes + Combo
        self.cb_paciente.blockSignals(True)
        self.cb_paciente.clear()
        self.tabela_pacientes.setRowCount(0)
        pacs = cur.execute(
            "SELECT id, nome, telefone, email, valor_sessao, frequencia, observacoes_clinicas FROM pacientes_psicanalise ORDER BY nome"
        ).fetchall()
        for r, (pid, nome, tel, email, val, freq, obs) in enumerate(pacs):
            self.cb_paciente.addItem(nome, pid)
            self.tabela_pacientes.insertRow(r)
            self.tabela_pacientes.setItem(r, 0, QTableWidgetItem(str(pid)))
            self.tabela_pacientes.setItem(r, 1, QTableWidgetItem(nome))
            self.tabela_pacientes.setItem(r, 2, QTableWidgetItem(tel or ""))
            self.tabela_pacientes.setItem(r, 3, QTableWidgetItem(email or ""))
            self.tabela_pacientes.setItem(r, 4, QTableWidgetItem(f"R$ {val:,.2f}"))
            self.tabela_pacientes.setItem(r, 5, QTableWidgetItem(freq or ""))
            self.tabela_pacientes.setItem(r, 6, QTableWidgetItem(obs or ""))
        self.cb_paciente.blockSignals(False)
        if pacs:
            self._ao_selecionar_paciente()

        # Sessões
        self.tabela_sessoes.setRowCount(0)
        sessoes = cur.execute(
            """SELECT s.id, COALESCE(p.nome, '?'), s.data_sessao, s.hora_sessao, s.modalidade,
                      s.valor, s.status_sessao, s.status_pagamento, s.caminho_comprovante
               FROM sessoes_psicanalise s
               LEFT JOIN pacientes_psicanalise p ON s.paciente_id = p.id
               ORDER BY s.data_sessao DESC, s.hora_sessao DESC"""
        ).fetchall()
        ganhos_verificados = 0.0
        pendentes = 0.0
        for r, (sid, pnome, data_s, hora_s, mod, val, st_s, st_p, comp) in enumerate(sessoes):
            self.tabela_sessoes.insertRow(r)
            self.tabela_sessoes.setItem(r, 0, QTableWidgetItem(str(sid)))
            self.tabela_sessoes.setItem(r, 1, QTableWidgetItem(pnome))
            self.tabela_sessoes.setItem(r, 2, QTableWidgetItem(data_s))
            self.tabela_sessoes.setItem(r, 3, QTableWidgetItem(hora_s))
            self.tabela_sessoes.setItem(r, 4, QTableWidgetItem(mod))
            self.tabela_sessoes.setItem(r, 5, QTableWidgetItem(f"R$ {val:,.2f}"))
            self.tabela_sessoes.setItem(r, 6, QTableWidgetItem(st_s))

            it_pg = QTableWidgetItem(st_p)
            it_pg.setForeground(QColor("#2E7D32" if st_p == "Verificado" else "#B76E00"))
            it_pg.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            self.tabela_sessoes.setItem(r, 7, it_pg)
            self.tabela_sessoes.setItem(r, 8, QTableWidgetItem("✅ Anexado" if comp else "—"))

            if st_p == "Verificado":
                ganhos_verificados += val or 0.0
            else:
                pendentes += val or 0.0

        # Gastos
        self.tabela_gastos.setRowCount(0)
        gastos = cur.execute("SELECT id, descricao, categoria, data_gasto, valor FROM gastos ORDER BY data_gasto DESC").fetchall()
        total_gastos = 0.0
        for r, (gid, desc, cat, dt, val) in enumerate(gastos):
            self.tabela_gastos.insertRow(r)
            self.tabela_gastos.setItem(r, 0, QTableWidgetItem(str(gid)))
            self.tabela_gastos.setItem(r, 1, QTableWidgetItem(desc))
            self.tabela_gastos.setItem(r, 2, QTableWidgetItem(cat or "Geral"))
            self.tabela_gastos.setItem(r, 3, QTableWidgetItem(dt))
            self.tabela_gastos.setItem(r, 4, QTableWidgetItem(f"R$ {val:,.2f}"))
            total_gastos += val or 0.0

        saldo = ganhos_verificados - total_gastos
        self.card_ganhos.lbl_valor.setText(f"R$ {ganhos_verificados:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_pendente.lbl_valor.setText(f"R$ {pendentes:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_gastos.lbl_valor.setText(f"R$ {total_gastos:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_saldo.lbl_valor.setText(f"R$ {saldo:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
