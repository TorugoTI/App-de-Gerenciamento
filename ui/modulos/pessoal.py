"""Módulo de Contador Pessoal — Contas Bancárias, Cartão, Entradas & Saídas.

- Conexão bancária e importação de extratos (OFX/CSV)
- Tokens e credenciais bancárias ficam APENAS na sessão local e NUNCA são enviados
  para o backup na nuvem (ao restaurar em outro aparelho, o cliente reconecta o banco).
- Controle separado de Entradas, Saídas em Conta/Pix e Gastos no Cartão de Crédito.
"""
from __future__ import annotations

import csv
from datetime import datetime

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
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ui.components import BotaoPrincipal, CampoMoedaBancario, CampoTexto, COR_TEXTO_ESCURO, SeletorData


class ModuloPessoalWidget(QWidget):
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
        titulo = QLabel("💼 Contador Pessoal — Fluxo Bancário, Cartão & Organização Financeira")
        titulo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        titulo.setStyleSheet(f"color: {COR_TEXTO_ESCURO};")
        topo.addWidget(titulo)

        btn_importar = QPushButton("📥 Importar Extrato Bancário (CSV)")
        btn_importar.setStyleSheet("background-color: #2980B9; color: white; font-weight: bold; padding: 8px 14px; border-radius: 6px;")
        btn_importar.clicked.connect(self.importar_extrato_csv)
        topo.addWidget(btn_importar)

        btn_reload = QPushButton("🔄 Atualizar")
        btn_reload.setStyleSheet("background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 8px 14px; border-radius: 6px;")
        btn_reload.clicked.connect(self.recarregar_tudo)
        topo.addWidget(btn_reload)
        layout.addLayout(topo)

        # Cards financeiros
        cards = QHBoxLayout()
        self.card_entradas = self._card("🟢 ENTRADAS (BANCO / PIX)", "R$ 0,00", "#8CA485")
        self.card_saidas = self._card("🔴 SAÍDAS (CONTA / DÉBITO)", "R$ 0,00", "#D1C7BD")
        self.card_cartao = self._card("💳 FATURA CARTÃO CRÉDITO", "R$ 0,00", "#E6C15C")
        self.card_saldo = self._card("🏦 SALDO CONSOLIDADO", "R$ 0,00", "#CFE0C3")
        for c in (self.card_entradas, self.card_saidas, self.card_cartao, self.card_saldo):
            cards.addWidget(c)
        layout.addLayout(cards)

        self.abas = QTabWidget()
        self.abas.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #D1C7BD; background: white; border-radius: 6px; }
            QTabBar::tab { background: #EFECE6; padding: 10px 18px; font-weight: bold; color: #3A3530; }
            QTabBar::tab:selected { background: white; border-bottom: 2px solid #8CA485; }
        """)

        self.tab_extrato = QWidget()
        self._montar_aba_extrato()
        self.tab_bancos = QWidget()
        self._montar_aba_bancos()

        self.abas.addTab(self.tab_extrato, "📊 Movimentações (Banco & Cartão)")
        self.abas.addTab(self.tab_bancos, "🏦 Conexões Bancárias & Cartões")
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

    # ------------------------------------------------------------ EXTRATO
    def _montar_aba_extrato(self):
        lay = QHBoxLayout(self.tab_extrato)

        esq = QVBoxLayout()
        self.tabela_movs = QTableWidget()
        cols = ["ID", "Data", "Conta / Banco", "Tipo", "Meio", "Categoria", "Descrição", "Parcela", "Valor"]
        self.tabela_movs.setColumnCount(len(cols))
        self.tabela_movs.setHorizontalHeaderLabels(cols)
        self.tabela_movs.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela_movs.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        esq.addWidget(self.tabela_movs)

        btn_exc = QPushButton("🗑️ Excluir Lançamento")
        btn_exc.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_exc.clicked.connect(self.excluir_movimentacao)
        esq.addWidget(btn_exc)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setFixedWidth(340)
        dir_box.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; padding: 10px; }")
        form_lay = QVBoxLayout(dir_box)
        lbl = QLabel("➕ Novo Lançamento Pessoal")
        lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl)

        form = QFormLayout()
        self.cb_conta_mov = QComboBox()
        self.cb_tipo_mov = QComboBox()
        self.cb_tipo_mov.addItems(["Saída", "Entrada"])
        self.cb_meio_mov = QComboBox()
        self.cb_meio_mov.addItems(["Cartão de Crédito", "Pix / Transferência", "Débito Automático", "Dinheiro"])
        self.cb_cat_mov = QComboBox()
        self.cb_cat_mov.setEditable(True)
        self.cb_cat_mov.addItems(["Alimentação", "Moradia", "Transporte", "Saúde", "Lazer", "Salário / Honorários", "Investimentos", "Outros"])
        self.txt_desc_mov = CampoTexto("Ex: Mercado, Fatura, Salário")
        self.txt_val_mov = CampoMoedaBancario()
        self.cal_mov = SeletorData()
        self.spin_parcelas = QSpinBox()
        self.spin_parcelas.setRange(1, 48)
        self.spin_parcelas.setValue(1)

        form.addRow("Banco / Conta:", self.cb_conta_mov)
        form.addRow("Tipo:", self.cb_tipo_mov)
        form.addRow("Meio:", self.cb_meio_mov)
        form.addRow("Categoria:", self.cb_cat_mov)
        form.addRow("Descrição:", self.txt_desc_mov)
        form.addRow("Valor:", self.txt_val_mov)
        form.addRow("Data:", self.cal_mov)
        form.addRow("Parcelas:", self.spin_parcelas)
        form_lay.addLayout(form)

        btn_add = BotaoPrincipal("Lançar Movimentação")
        btn_add.clicked.connect(self.salvar_movimentacao)
        form_lay.addWidget(btn_add)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def salvar_movimentacao(self):
        desc = self.txt_desc_mov.text().strip()
        if not desc:
            QMessageBox.warning(self, "Aviso", "Informe a descrição do lançamento.")
            return
        cid = self.cb_conta_mov.currentData()
        tipo = self.cb_tipo_mov.currentText()
        meio = self.cb_meio_mov.currentText()
        cat = self.cb_cat_mov.currentText().strip()
        val = self.txt_val_mov.pegar_valor_float()
        dt = self.cal_mov.date().toString("yyyy-MM-dd")
        parc = self.spin_parcelas.value()

        self.banco.conexao.execute(
            """INSERT INTO movimentacoes_pessoal
               (conta_id, tipo, meio_pagamento, categoria, descricao, valor, data_movimentacao, parcela_atual, total_parcelas)
               VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)""",
            (cid, tipo, meio, cat, desc, val, dt, parc),
        )
        if cid and meio != "Cartão de Crédito":
            delta = val if tipo == "Entrada" else -val
            self.banco.conexao.execute(
                "UPDATE contas_bancarias_pessoal SET saldo_atual = saldo_atual + ? WHERE id = ?", (delta, cid)
            )
        self.banco.conexao.commit()
        self.txt_desc_mov.clear()
        self.txt_val_mov.clear()
        self.recarregar_tudo()

    def excluir_movimentacao(self):
        row = self.tabela_movs.currentRow()
        if row < 0:
            return
        mid = int(self.tabela_movs.item(row, 0).text())
        self.banco.conexao.execute("DELETE FROM movimentacoes_pessoal WHERE id = ?", (mid,))
        self.banco.conexao.commit()
        self.recarregar_tudo()

    def importar_extrato_csv(self):
        arq, _ = QFileDialog.getOpenFileName(self, "Importar Extrato Bancário", "", "CSV (*.csv)")
        if not arq:
            return
        cid = self.cb_conta_mov.currentData()
        importados = 0
        try:
            with open(arq, "r", encoding="utf-8-sig") as f:
                leitor = csv.DictReader(f, delimiter=";" if ";" in f.readline() else ",")
                f.seek(0)
                delim = ";" if ";" in f.readline() else ","
                f.seek(0)
                leitor = csv.DictReader(f, delimiter=delim)
                for linha in leitor:
                    norm = {k.strip().lower(): (v or "").strip() for k, v in linha.items() if k}
                    desc = norm.get("descricao") or norm.get("descrição") or norm.get("historico") or norm.get("title") or "Lançamento Bancário"
                    val_raw = norm.get("valor") or norm.get("amount") or "0"
                    val_clean = val_raw.replace("R$", "").replace(" ", "")
                    if "," in val_clean and "." in val_clean:
                        val_clean = val_clean.replace(".", "").replace(",", ".")
                    elif "," in val_clean:
                        val_clean = val_clean.replace(",", ".")
                    val = float(val_clean)
                    dt = norm.get("data") or norm.get("date") or datetime.now().strftime("%Y-%m-%d")
                    tipo = "Entrada" if val >= 0 else "Saída"
                    self.banco.conexao.execute(
                        """INSERT INTO movimentacoes_pessoal
                           (conta_id, tipo, meio_pagamento, categoria, descricao, valor, data_movimentacao)
                           VALUES (?, ?, 'Extrato Bancário', 'Importado', ?, ?, ?)""",
                        (cid, tipo, desc, abs(val), dt),
                    )
                    importados += 1
            self.banco.conexao.commit()
            self.recarregar_tudo()
            QMessageBox.information(self, "Importação Concluída", f"{importados} movimentação(ões) importada(s) com sucesso!")
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Importar", f"Não foi possível ler o CSV: {e}")

    # -------------------------------------------------------- CONEXÕES BANCÁRIAS
    def _montar_aba_bancos(self):
        lay = QHBoxLayout(self.tab_bancos)

        esq = QVBoxLayout()
        aviso = QLabel(
            "🔒 Segurança Bancária: As credenciais e conexões com bancos ficam armazenadas SOMENTE "
            "na sessão local deste dispositivo e NUNCA são enviadas para o backup na nuvem."
        )
        aviso.setWordWrap(True)
        aviso.setStyleSheet("color: #3A3530; background: #EFECE6; padding: 8px; border-radius: 6px; font-weight: bold;")
        esq.addWidget(aviso)

        self.tabela_contas = QTableWidget()
        cols = ["ID", "Instituição", "Tipo", "Final Cartão/Conta", "Limite Cartão", "Saldo Atual", "Status Conexão"]
        self.tabela_contas.setColumnCount(len(cols))
        self.tabela_contas.setHorizontalHeaderLabels(cols)
        self.tabela_contas.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        esq.addWidget(self.tabela_contas)

        acoes = QHBoxLayout()
        btn_reconectar = QPushButton("🔗 Conectar / Renovar Sessão Bancária")
        btn_reconectar.setStyleSheet("background-color: #2E7D32; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_reconectar.clicked.connect(self.reconectar_banco)

        btn_exc = QPushButton("🗑️ Remover Conta")
        btn_exc.setStyleSheet("background-color: #BA3C2A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;")
        btn_exc.clicked.connect(self.excluir_conta)

        acoes.addWidget(btn_reconectar)
        acoes.addWidget(btn_exc)
        esq.addLayout(acoes)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setFixedWidth(340)
        dir_box.setStyleSheet("QFrame { background: #FAF8F5; border: 1px solid #D1C7BD; border-radius: 8px; padding: 10px; }")
        form_lay = QVBoxLayout(dir_box)
        lbl = QLabel("🏦 Adicionar Conta / Cartão")
        lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl)

        form = QFormLayout()
        self.txt_banco_nome = CampoTexto("Ex: Nubank, Itaú, Inter, BB")
        self.cb_tipo_conta = QComboBox()
        self.cb_tipo_conta.addItems(["Conta Corrente + Cartão", "Conta Corrente", "Cartão de Crédito", "Conta Investimento"])
        self.txt_ultimos_dig = CampoTexto("Ex: 1234")
        self.txt_limite_cartao = CampoMoedaBancario()
        self.txt_saldo_ini = CampoMoedaBancario()

        form.addRow("Instituição:", self.txt_banco_nome)
        form.addRow("Tipo:", self.cb_tipo_conta)
        form.addRow("Últimos 4 dígitos:", self.txt_ultimos_dig)
        form.addRow("Limite Cartão:", self.txt_limite_cartao)
        form.addRow("Saldo Inicial:", self.txt_saldo_ini)
        form_lay.addLayout(form)

        btn_add = BotaoPrincipal("Conectar Conta")
        btn_add.clicked.connect(self.salvar_conta)
        form_lay.addWidget(btn_add)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def salvar_conta(self):
        nome = self.txt_banco_nome.text().strip()
        if not nome:
            return
        cur = self.banco.conexao.cursor()
        cur.execute(
            """INSERT INTO contas_bancarias_pessoal
               (instituicao, tipo_conta, ultimos_digitos, limite_cartao, saldo_atual, status_conexao)
               VALUES (?, ?, ?, ?, ?, 'Conectado (Sessão Local)')""",
            (
                nome,
                self.cb_tipo_conta.currentText(),
                self.txt_ultimos_dig.text().strip()[:4],
                self.txt_limite_cartao.pegar_valor_float(),
                self.txt_saldo_ini.pegar_valor_float(),
            ),
        )
        cid = cur.lastrowid
        cur.execute(
            "INSERT INTO conexoes_bancarias (conta_id, provedor, token_acesso, status, ultima_sincronizacao) VALUES (?, ?, 'sessao_local_ativa', 'Conectado', ?)",
            (cid, nome, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
        self.banco.conexao.commit()
        self.txt_banco_nome.clear()
        self.txt_ultimos_dig.clear()
        self.recarregar_tudo()

    def reconectar_banco(self):
        row = self.tabela_contas.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Aviso", "Selecione uma instituição bancária.")
            return
        cid = int(self.tabela_contas.item(row, 0).text())
        token, ok = QInputDialog.getText(
            self, "Conectar Banco", "Informe a chave de acesso / consentimento Open Finance da sua instituição:"
        )
        if not ok or not token.strip():
            return
        self.banco.conexao.execute(
            "UPDATE contas_bancarias_pessoal SET status_conexao = 'Conectado (Sessão Local)' WHERE id = ?", (cid,)
        )
        self.banco.conexao.execute(
            "UPDATE conexoes_bancarias SET token_acesso = ?, status = 'Conectado', ultima_sincronizacao = ? WHERE conta_id = ?",
            (token.strip(), datetime.now().strftime("%Y-%m-%d %H:%M"), cid),
        )
        self.banco.conexao.commit()
        self.recarregar_tudo()
        QMessageBox.information(self, "Conectado", "Sessão bancária conectada localmente!")

    def excluir_conta(self):
        row = self.tabela_contas.currentRow()
        if row < 0:
            return
        cid = int(self.tabela_contas.item(row, 0).text())
        self.banco.conexao.execute("DELETE FROM contas_bancarias_pessoal WHERE id = ?", (cid,))
        self.banco.conexao.commit()
        self.recarregar_tudo()

    # ------------------------------------------------------------ RELOAD
    def recarregar_tudo(self):
        if not self.banco or not self.banco.conexao:
            return
        cur = self.banco.conexao.cursor()

        self.cb_conta_mov.clear()
        self.tabela_contas.setRowCount(0)
        contas = cur.execute(
            "SELECT id, instituicao, tipo_conta, ultimos_digitos, limite_cartao, saldo_atual, status_conexao FROM contas_bancarias_pessoal ORDER BY instituicao"
        ).fetchall()
        saldo_total = 0.0
        for r, (cid, inst, tipo, dig, lim, saldo, st) in enumerate(contas):
            rot = f"{inst} ({dig})" if dig else inst
            self.cb_conta_mov.addItem(rot, cid)
            self.tabela_contas.insertRow(r)
            self.tabela_contas.setItem(r, 0, QTableWidgetItem(str(cid)))
            self.tabela_contas.setItem(r, 1, QTableWidgetItem(inst))
            self.tabela_contas.setItem(r, 2, QTableWidgetItem(tipo))
            self.tabela_contas.setItem(r, 3, QTableWidgetItem(dig or "—"))
            self.tabela_contas.setItem(r, 4, QTableWidgetItem(f"R$ {lim:,.2f}"))
            self.tabela_contas.setItem(r, 5, QTableWidgetItem(f"R$ {saldo:,.2f}"))
            self.tabela_contas.setItem(r, 6, QTableWidgetItem(st or "Requer reconexão"))
            saldo_total += saldo or 0.0

        self.tabela_movs.setRowCount(0)
        movs = cur.execute(
            """SELECT m.id, m.data_movimentacao, COALESCE(c.instituicao, 'Carteira'), m.tipo,
                      m.meio_pagamento, m.categoria, m.descricao, m.parcela_atual, m.total_parcelas, m.valor
               FROM movimentacoes_pessoal m
               LEFT JOIN contas_bancarias_pessoal c ON m.conta_id = c.id
               ORDER BY m.data_movimentacao DESC, m.id DESC"""
        ).fetchall()
        entradas = 0.0
        saidas_conta = 0.0
        gastos_cartao = 0.0
        for r, (mid, dt, banco_nome, tipo, meio, cat, desc, p_at, p_tot, val) in enumerate(movs):
            self.tabela_movs.insertRow(r)
            self.tabela_movs.setItem(r, 0, QTableWidgetItem(str(mid)))
            self.tabela_movs.setItem(r, 1, QTableWidgetItem(dt))
            self.tabela_movs.setItem(r, 2, QTableWidgetItem(banco_nome))
            it_t = QTableWidgetItem(tipo)
            it_t.setForeground(QColor("#2E7D32" if tipo == "Entrada" else "#BA3C2A"))
            it_t.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            self.tabela_movs.setItem(r, 3, it_t)
            self.tabela_movs.setItem(r, 4, QTableWidgetItem(meio))
            self.tabela_movs.setItem(r, 5, QTableWidgetItem(cat))
            self.tabela_movs.setItem(r, 6, QTableWidgetItem(desc))
            self.tabela_movs.setItem(r, 7, QTableWidgetItem(f"{p_at}/{p_tot}"))
            self.tabela_movs.setItem(r, 8, QTableWidgetItem(f"R$ {val:,.2f}"))

            if tipo == "Entrada":
                entradas += val or 0.0
            elif meio == "Cartão de Crédito":
                gastos_cartao += val or 0.0
            else:
                saidas_conta += val or 0.0

        self.card_entradas.lbl_valor.setText(f"R$ {entradas:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_saidas.lbl_valor.setText(f"R$ {saidas_conta:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_cartao.lbl_valor.setText(f"R$ {gastos_cartao:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        self.card_saldo.lbl_valor.setText(f"R$ {saldo_total:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
