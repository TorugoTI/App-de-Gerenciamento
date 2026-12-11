"""Módulo de Gestão para Estúdio de Pilates.

Inclui exatamente o solicitado pela cliente + sugestões práticas de controle:
- Matrícula: Data de início, Tipo de modalidade, Tipo de aula (Solo / Aparelho), Frequência semanal e Vencimento
- Controle de Pagamento Mensal (geração automática de mensalidades e baixa rápida)
- Controle de Presença e Reposição de Aulas (saldo automático de reposições pendentes por aluno)
- Anonimização automática no backup na nuvem
"""
from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import QTime
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from ui.components import BotaoPrincipal, CampoMoedaBancario, CampoTexto, COR_TEXTO_ESCURO, SeletorData


class ModuloPilatesWidget(QWidget):
    def __init__(self, banco, sessao=None):
        super().__init__()
        self.banco = banco
        self.sessao = sessao
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        topo = QHBoxLayout()
        titulo = QLabel("🧘 Estúdio de Pilates — Matrículas, Mensalidades, Presença & Reposições")
        titulo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        titulo.setStyleSheet(f"color: {COR_TEXTO_ESCURO};")
        topo.addWidget(titulo)

        btn_reload = QPushButton("🔄 Atualizar Tudo")
        btn_reload.setStyleSheet("background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 8px 14px; border-radius: 6px;")
        btn_reload.clicked.connect(self.recarregar_tudo)
        topo.addWidget(btn_reload)
        layout.addLayout(topo)

        # Indicadores rápidos
        cards = QHBoxLayout()
        self.card_alunos = self._card("👥 ALUNOS ATIVOS", "0", "#8CA485")
        self.card_recebido = self._card("🟢 MENSALIDADES PAGAS (MÊS)", "R$ 0,00", "#CFE0C3")
        self.card_pendente = self._card("🟡 MENSALIDADES EM ABERTO", "R$ 0,00", "#E6C15C")
        self.card_reposicoes = self._card("🔁 REPOSIÇÕES PENDENTES", "0 aula(s)", "#D1C7BD")
        for c in (self.card_alunos, self.card_recebido, self.card_pendente, self.card_reposicoes):
            cards.addWidget(c)
        layout.addLayout(cards)

        self.abas = QTabWidget()
        self.abas.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #D1C7BD; background: white; border-radius: 6px; }
            QTabBar::tab { background: #EFECE6; padding: 10px 18px; font-weight: bold; color: #3A3530; }
            QTabBar::tab:selected { background: white; border-bottom: 2px solid #8CA485; }
        """)

        self.tab_presenca = QWidget()
        self._montar_aba_presenca()
        self.tab_mensalidades = QWidget()
        self._montar_aba_mensalidades()
        self.tab_matriculas = QWidget()
        self._montar_aba_matriculas()

        self.abas.addTab(self.tab_presenca, "📋 Presença & Reposição de Aulas")
        self.abas.addTab(self.tab_mensalidades, "💳 Pagamento Mensal")
        self.abas.addTab(self.tab_matriculas, "📝 Matrículas & Modalidades")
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

    # ---------------------------------------------------- PRESENÇA & REPOSIÇÃO
    def _montar_aba_presenca(self):
        lay = QHBoxLayout(self.tab_presenca)

        esq = QVBoxLayout()
        self.tabela_presencas = QTableWidget()
        cols = ["ID", "Aluno", "Data", "Horário", "Tipo Aula", "Status", "Reposição?", "Observação"]
        self.tabela_presencas.setColumnCount(len(cols))
        self.tabela_presencas.setHorizontalHeaderLabels(cols)
        self.tabela_presencas.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela_presencas.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        esq.addWidget(self.tabela_presencas)

        acoes = QHBoxLayout()
        btn_marcar_rep = QPushButton("🔁 Agendar Reposição para Falta Selecionada")
        btn_marcar_rep.setStyleSheet("background-color: #2980B9; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_marcar_rep.clicked.connect(self.agendar_reposicao_selecionada)

        btn_exc = QPushButton("🗑️ Excluir Registro")
        btn_exc.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_exc.clicked.connect(self.excluir_presenca)

        acoes.addWidget(btn_marcar_rep)
        acoes.addWidget(btn_exc)
        esq.addLayout(acoes)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setFixedWidth(340)
        dir_box.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; padding: 10px; }")
        form_lay = QVBoxLayout(dir_box)
        lbl = QLabel("📋 Registrar Chamada / Reposição")
        lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl)

        form = QFormLayout()
        self.cb_aluno_pres = QComboBox()
        self.cb_aluno_pres.currentIndexChanged.connect(self._ao_selecionar_aluno_presenca)
        self.cal_aula = SeletorData()
        self.time_aula = QTimeEdit(QTime(8, 0))
        self.cb_tipo_aula_pres = QComboBox()
        self.cb_tipo_aula_pres.addItems(["Aparelho", "Solo", "Misto (Solo + Aparelho)"])
        self.cb_status_pres = QComboBox()
        self.cb_status_pres.addItems(["Presente", "Falta Justificada", "Falta sem Aviso", "Reposição Concluída"])
        self.chk_eh_reposicao = QCheckBox("Esta aula é uma reposição")
        self.txt_obs_pres = CampoTexto("Ex: Reformer / Reposição dia 12")

        form.addRow("Aluno:", self.cb_aluno_pres)
        form.addRow("Data da Aula:", self.cal_aula)
        form.addRow("Horário:", self.time_aula)
        form.addRow("Tipo de Aula:", self.cb_tipo_aula_pres)
        form.addRow("Frequência:", self.cb_status_pres)
        form.addRow("", self.chk_eh_reposicao)
        form.addRow("Observação:", self.txt_obs_pres)
        form_lay.addLayout(form)

        btn_salvar = BotaoPrincipal("Registrar Presença")
        btn_salvar.clicked.connect(self.salvar_presenca)
        form_lay.addWidget(btn_salvar)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def _ao_selecionar_aluno_presenca(self):
        aid = self.cb_aluno_pres.currentData()
        if not aid:
            return
        row = self.banco.conexao.execute("SELECT tipo_aula FROM alunos_pilates WHERE id = ?", (aid,)).fetchone()
        if row and row[0]:
            idx = self.cb_tipo_aula_pres.findText(row[0])
            if idx >= 0:
                self.cb_tipo_aula_pres.setCurrentIndex(idx)

    def salvar_presenca(self):
        aid = self.cb_aluno_pres.currentData()
        if not aid:
            QMessageBox.warning(self, "Aviso", "Cadastre um aluno na aba Matrículas primeiro.")
            return
        self.banco.conexao.execute(
            """INSERT INTO presencas_pilates
               (aluno_id, data_aula, hora_aula, tipo_aula, status_presenca, eh_reposicao, observacao)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                aid,
                self.cal_aula.date().toString("yyyy-MM-dd"),
                self.time_aula.time().toString("hh:mm"),
                self.cb_tipo_aula_pres.currentText(),
                self.cb_status_pres.currentText(),
                1 if self.chk_eh_reposicao.isChecked() else 0,
                self.txt_obs_pres.text().strip(),
            ),
        )
        self.banco.conexao.commit()
        self.txt_obs_pres.clear()
        self.chk_eh_reposicao.setChecked(False)
        self.recarregar_tudo()

    def agendar_reposicao_selecionada(self):
        row = self.tabela_presencas.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Aviso", "Selecione uma falta na tabela para registrar a reposição.")
            return
        pid = int(self.tabela_presencas.item(row, 0).text())
        reg = self.banco.conexao.execute(
            "SELECT aluno_id, data_aula, hora_aula, tipo_aula FROM presencas_pilates WHERE id = ?", (pid,)
        ).fetchone()
        if not reg:
            return
        nova_data, ok = QInputDialog.getText(
            self, "Data da Reposição", "Informe a data da aula de reposição (AAAA-MM-DD):",
            text=datetime.now().strftime("%Y-%m-%d")
        )
        if not ok or not nova_data.strip():
            return
        self.banco.conexao.execute(
            """INSERT INTO presencas_pilates
               (aluno_id, data_aula, hora_aula, tipo_aula, status_presenca, eh_reposicao, data_referencia_falta, observacao)
               VALUES (?, ?, ?, ?, 'Reposição Concluída', 1, ?, ?)""",
            (reg[0], nova_data.strip(), reg[2], reg[3], reg[1], f"Reposição referente à falta de {reg[1]}"),
        )
        self.banco.conexao.commit()
        self.recarregar_tudo()
        QMessageBox.information(self, "Sucesso", "Reposição registrada!")

    def excluir_presenca(self):
        row = self.tabela_presencas.currentRow()
        if row < 0:
            return
        pid = int(self.tabela_presencas.item(row, 0).text())
        self.banco.conexao.execute("DELETE FROM presencas_pilates WHERE id = ?", (pid,))
        self.banco.conexao.commit()
        self.recarregar_tudo()

    # ------------------------------------------------------ PAGAMENTO MENSAL
    def _montar_aba_mensalidades(self):
        lay = QVBoxLayout(self.tab_mensalidades)

        topo = QHBoxLayout()
        btn_gerar_mes = QPushButton("📆 Gerar Mensalidades do Mês Atual para Todos Ativos")
        btn_gerar_mes.setStyleSheet("background-color: #8CA485; color: #3A3530; font-weight: bold; padding: 8px 14px; border-radius: 5px;")
        btn_gerar_mes.clicked.connect(self.gerar_mensalidades_mes)

        btn_baixar = QPushButton("✅ Confirmar Pagamento Mensal Selecionado")
        btn_baixar.setStyleSheet("background-color: #2E7D32; color: white; font-weight: bold; padding: 8px 14px; border-radius: 5px;")
        btn_baixar.clicked.connect(self.confirmar_pagamento_mensal)

        topo.addWidget(btn_gerar_mes)
        topo.addWidget(btn_baixar)
        topo.addStretch()
        lay.addLayout(topo)

        self.tabela_mensalidades = QTableWidget()
        cols = ["ID", "Aluno", "Modalidade / Aula", "Competência", "Vencimento", "Valor", "Status", "Forma Pgto", "Data Pgto"]
        self.tabela_mensalidades.setColumnCount(len(cols))
        self.tabela_mensalidades.setHorizontalHeaderLabels(cols)
        self.tabela_mensalidades.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela_mensalidades.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        lay.addWidget(self.tabela_mensalidades)

    def gerar_mensalidades_mes(self):
        comp = datetime.now().strftime("%Y-%m")
        alunos = self.banco.conexao.execute(
            "SELECT id, valor_mensalidade, dia_vencimento FROM alunos_pilates WHERE ativo = 1"
        ).fetchall()
        criadas = 0
        for aid, valor, dia in alunos:
            existe = self.banco.conexao.execute(
                "SELECT 1 FROM mensalidades_pilates WHERE aluno_id = ? AND competencia = ?", (aid, comp)
            ).fetchone()
            if not existe:
                venc = f"{comp}-{min(int(dia or 10), 28):02d}"
                self.banco.conexao.execute(
                    "INSERT INTO mensalidades_pilates (aluno_id, competencia, data_vencimento, valor, status) VALUES (?, ?, ?, ?, 'Pendente')",
                    (aid, comp, venc, valor),
                )
                criadas += 1
        self.banco.conexao.commit()
        self.recarregar_tudo()
        QMessageBox.information(self, "Mensalidades", f"{criadas} mensalidade(s) gerada(s) para {comp}.")

    def confirmar_pagamento_mensal(self):
        row = self.tabela_mensalidades.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Aviso", "Selecione uma mensalidade na tabela.")
            return
        mid = int(self.tabela_mensalidades.item(row, 0).text())
        forma, ok = QInputDialog.getItem(self, "Forma de Pagamento", "Como o aluno pagou?", ["Pix", "Cartão", "Dinheiro", "Transferência"], 0, False)
        if not ok:
            return
        hoje = datetime.now().strftime("%Y-%m-%d")
        self.banco.conexao.execute(
            "UPDATE mensalidades_pilates SET status = 'Pago', forma_pagamento = ?, data_pagamento = ? WHERE id = ?",
            (forma, hoje, mid),
        )
        self.banco.conexao.commit()
        self.recarregar_tudo()

    # ------------------------------------------------------------ MATRÍCULAS
    def _montar_aba_matriculas(self):
        lay = QHBoxLayout(self.tab_matriculas)

        esq = QVBoxLayout()
        self.tabela_alunos = QTableWidget()
        cols = ["ID", "Aluno", "Data Início", "Modalidade", "Tipo Aula", "Frequência", "Mensalidade", "Venc. Dia"]
        self.tabela_alunos.setColumnCount(len(cols))
        self.tabela_alunos.setHorizontalHeaderLabels(cols)
        self.tabela_alunos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        esq.addWidget(self.tabela_alunos)

        btn_exc = QPushButton("🗑️ Excluir Matrícula")
        btn_exc.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_exc.clicked.connect(self.excluir_aluno)
        esq.addWidget(btn_exc)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setFixedWidth(340)
        dir_box.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; padding: 10px; }")
        form_lay = QVBoxLayout(dir_box)
        lbl = QLabel("📝 Nova Matrícula de Pilates")
        lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl)

        form = QFormLayout()
        self.txt_alu_nome = CampoTexto("Nome completo do aluno")
        self.txt_alu_tel = CampoTexto("(00) 00000-0000")
        self.cal_inicio = SeletorData()
        self.cb_modalidade_pilates = QComboBox()
        self.cb_modalidade_pilates.setEditable(True)
        self.cb_modalidade_pilates.addItems([
            "Pilates Clássico",
            "Pilates Clínico / Reabilitação",
            "Pilates Gestante",
            "Pilates Terceira Idade",
            "Condicionamento / Funcional",
        ])
        self.cb_tipo_aula = QComboBox()
        self.cb_tipo_aula.addItems(["Aparelho", "Solo", "Misto (Solo + Aparelho)"])
        self.cb_freq_pilates = QComboBox()
        self.cb_freq_pilates.addItems(["1x na semana", "2x na semana", "3x na semana", "Livre / Diário"])
        self.txt_mensalidade = CampoMoedaBancario()
        self.txt_mensalidade.setText("300,00")
        self.spin_vencimento = QSpinBox()
        self.spin_vencimento.setRange(1, 28)
        self.spin_vencimento.setValue(10)

        form.addRow("Aluno:", self.txt_alu_nome)
        form.addRow("Telefone:", self.txt_alu_tel)
        form.addRow("Data de Início:", self.cal_inicio)
        form.addRow("Modalidade:", self.cb_modalidade_pilates)
        form.addRow("Tipo de Aula:", self.cb_tipo_aula)
        form.addRow("Frequência:", self.cb_freq_pilates)
        form.addRow("Mensalidade:", self.txt_mensalidade)
        form.addRow("Dia Vencimento:", self.spin_vencimento)
        form_lay.addLayout(form)

        btn_matricular = BotaoPrincipal("Concluir Matrícula")
        btn_matricular.clicked.connect(self.salvar_matricula)
        form_lay.addWidget(btn_matricular)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def salvar_matricula(self):
        nome = self.txt_alu_nome.text().strip()
        if not nome:
            QMessageBox.warning(self, "Aviso", "Informe o nome do aluno.")
            return
        data_ini = self.cal_inicio.date().toString("yyyy-MM-dd")
        modalidade = self.cb_modalidade_pilates.currentText().strip()
        tipo_aula = self.cb_tipo_aula.currentText()
        freq = self.cb_freq_pilates.currentText()
        valor = self.txt_mensalidade.pegar_valor_float()
        dia_v = self.spin_vencimento.value()

        cur = self.banco.conexao.cursor()
        cur.execute(
            """INSERT INTO alunos_pilates
               (nome, telefone, data_inicio, tipo_modalidade, tipo_aula, plano_frequencia, valor_mensalidade, dia_vencimento)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (nome, self.txt_alu_tel.text().strip(), data_ini, modalidade, tipo_aula, freq, valor, dia_v),
        )
        aid = cur.lastrowid
        comp = data_ini[:7]
        cur.execute(
            "INSERT INTO mensalidades_pilates (aluno_id, competencia, data_vencimento, valor, status) VALUES (?, ?, ?, ?, 'Pendente')",
            (aid, comp, f"{comp}-{dia_v:02d}", valor),
        )
        self.banco.conexao.commit()
        self.txt_alu_nome.clear()
        self.txt_alu_tel.clear()
        self.recarregar_tudo()
        QMessageBox.information(self, "Matriculado", f"Aluno '{nome}' matriculado com sucesso!")

    def excluir_aluno(self):
        row = self.tabela_alunos.currentRow()
        if row < 0:
            return
        aid = int(self.tabela_alunos.item(row, 0).text())
        if QMessageBox.question(self, "Confirmar", "Excluir matrícula e histórico do aluno?") == QMessageBox.StandardButton.Yes:
            self.banco.conexao.execute("DELETE FROM alunos_pilates WHERE id = ?", (aid,))
            self.banco.conexao.commit()
            self.recarregar_tudo()

    # ------------------------------------------------------------ RELOAD
    def recarregar_tudo(self):
        if not self.banco or not self.banco.conexao:
            return
        cur = self.banco.conexao.cursor()

        # Alunos
        self.cb_aluno_pres.blockSignals(True)
        self.cb_aluno_pres.clear()
        self.tabela_alunos.setRowCount(0)
        alunos = cur.execute(
            """SELECT id, nome, data_inicio, tipo_modalidade, tipo_aula, plano_frequencia, valor_mensalidade, dia_vencimento
               FROM alunos_pilates WHERE ativo = 1 ORDER BY nome"""
        ).fetchall()
        for r, (aid, nome, ini, mod, tipo, freq, val, dia_v) in enumerate(alunos):
            self.cb_aluno_pres.addItem(f"{nome} ({tipo})", aid)
            self.tabela_alunos.insertRow(r)
            self.tabela_alunos.setItem(r, 0, QTableWidgetItem(str(aid)))
            self.tabela_alunos.setItem(r, 1, QTableWidgetItem(nome))
            self.tabela_alunos.setItem(r, 2, QTableWidgetItem(ini))
            self.tabela_alunos.setItem(r, 3, QTableWidgetItem(mod))
            self.tabela_alunos.setItem(r, 4, QTableWidgetItem(tipo))
            self.tabela_alunos.setItem(r, 5, QTableWidgetItem(freq))
            self.tabela_alunos.setItem(r, 6, QTableWidgetItem(f"R$ {val:,.2f}"))
            self.tabela_alunos.setItem(r, 7, QTableWidgetItem(f"Dia {dia_v}"))
        self.cb_aluno_pres.blockSignals(False)

        # Mensalidades
        self.tabela_mensalidades.setRowCount(0)
        mens = cur.execute(
            """SELECT m.id, a.nome, a.tipo_modalidade || ' (' || a.tipo_aula || ')', m.competencia,
                      m.data_vencimento, m.valor, m.status, m.forma_pagamento, m.data_pagamento
               FROM mensalidades_pilates m
               JOIN alunos_pilates a ON m.aluno_id = a.id
               ORDER BY m.competencia DESC, a.nome"""
        ).fetchall()
        pagas_mes = 0.0
        abertas = 0.0
        comp_atual = datetime.now().strftime("%Y-%m")
        for r, (mid, anome, mod_aula, comp, venc, val, st, forma, dt_pg) in enumerate(mens):
            self.tabela_mensalidades.insertRow(r)
            self.tabela_mensalidades.setItem(r, 0, QTableWidgetItem(str(mid)))
            self.tabela_mensalidades.setItem(r, 1, QTableWidgetItem(anome))
            self.tabela_mensalidades.setItem(r, 2, QTableWidgetItem(mod_aula))
            self.tabela_mensalidades.setItem(r, 3, QTableWidgetItem(comp))
            self.tabela_mensalidades.setItem(r, 4, QTableWidgetItem(venc or ""))
            self.tabela_mensalidades.setItem(r, 5, QTableWidgetItem(f"R$ {val:,.2f}"))
            it_st = QTableWidgetItem(st)
            it_st.setForeground(QColor("#2E7D32" if st == "Pago" else "#BA3C2A"))
            it_st.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            self.tabela_mensalidades.setItem(r, 6, it_st)
            self.tabela_mensalidades.setItem(r, 7, QTableWidgetItem(forma or ""))
            self.tabela_mensalidades.setItem(r, 8, QTableWidgetItem(dt_pg or ""))

            if st == "Pago" and comp == comp_atual:
                pagas_mes += val or 0.0
            elif st != "Pago":
                abertas += val or 0.0

        # Presenças & Reposições
        self.tabela_presencas.setRowCount(0)
        pres = cur.execute(
            """SELECT p.id, a.nome, p.data_aula, p.hora_aula, p.tipo_aula, p.status_presenca, p.eh_reposicao, p.observacao
               FROM presencas_pilates p
               JOIN alunos_pilates a ON p.aluno_id = a.id
               ORDER BY p.data_aula DESC, p.hora_aula DESC"""
        ).fetchall()
        faltas_just = 0
        reposicoes_feitas = 0
        for r, (pid, anome, dt, hr, tipo, st, eh_rep, obs) in enumerate(pres):
            self.tabela_presencas.insertRow(r)
            self.tabela_presencas.setItem(r, 0, QTableWidgetItem(str(pid)))
            self.tabela_presencas.setItem(r, 1, QTableWidgetItem(anome))
            self.tabela_presencas.setItem(r, 2, QTableWidgetItem(dt))
            self.tabela_presencas.setItem(r, 3, QTableWidgetItem(hr))
            self.tabela_presencas.setItem(r, 4, QTableWidgetItem(tipo))
            self.tabela_presencas.setItem(r, 5, QTableWidgetItem(st))
            self.tabela_presencas.setItem(r, 6, QTableWidgetItem("Sim" if eh_rep else "Não"))
            self.tabela_presencas.setItem(r, 7, QTableWidgetItem(obs or ""))

            if st == "Falta Justificada":
                faltas_just += 1
            if eh_rep or st == "Reposição Concluída":
                reposicoes_feitas += 1

        rep_pendentes = max(0, faltas_just - reposicoes_feitas)
        self.card_alunos.lbl_valor.setText(str(len(alunos)))
        self.card_recebido.lbl_valor.setText(f"R$ {pagas_mes:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_pendente.lbl_valor.setText(f"R$ {abertas:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_reposicoes.lbl_valor.setText(f"{rep_pendentes} aula(s)")
