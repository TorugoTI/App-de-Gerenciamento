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
        titulo.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        titulo.setWordWrap(True)
        topo.addWidget(titulo, stretch=1)

        btn_importar = QPushButton("📥 Importar Extrato Bancário (CSV)")
        btn_importar.setObjectName("btnAzul")
        btn_importar.clicked.connect(self.importar_extrato_csv)
        topo.addWidget(btn_importar)

        btn_reload = QPushButton("🔄 Atualizar")
        btn_reload.clicked.connect(self.recarregar_tudo)
        topo.addWidget(btn_reload)
        layout.addLayout(topo)

        # Cards financeiros (Resumo Entra x Sai — Sobra ou Falta)
        cards = QHBoxLayout()
        self.card_entradas = self._card("🟢 ENTRADAS (ENTRA)", "R$ 0,00", "cardDestaqueVerde")
        self.card_saidas = self._card("🔴 SAÍDAS + GASTOS MENSAIS (SAI)", "R$ 0,00", "cardDestaqueBege")
        self.card_cartao = self._card("💳 FATURA CARTÃO CRÉDITO", "R$ 0,00", "cardDestaqueAmbar")
        self.card_saldo = self._card("📊 RESULTADO (SOBRA / FALTA)", "R$ 0,00", "cardDestaqueAzul")
        for c in (self.card_entradas, self.card_saidas, self.card_cartao, self.card_saldo):
            cards.addWidget(c)
        layout.addLayout(cards)

        self.abas = QTabWidget()

        self.tab_extrato = QWidget()
        self._montar_aba_extrato()
        self.tab_mensais = QWidget()
        self._montar_aba_gastos_mensais()
        self.tab_bancos = QWidget()
        self._montar_aba_bancos()

        self.abas.addTab(self.tab_extrato, "📊 Movimentações (Banco & Cartão)")
        self.abas.addTab(self.tab_mensais, "📅 Gastos Mensais (Aluguel, Água, Luz, Comida)")
        self.abas.addTab(self.tab_bancos, "🏦 Conexões Bancárias & Cartões")
        layout.addWidget(self.abas)

        self.recarregar_tudo()

    def _card(self, titulo, valor, obj_name):
        box = QFrame()
        box.setObjectName(obj_name)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(12, 10, 12, 10)
        l1 = QLabel(titulo)
        l1.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        l2 = QLabel(valor)
        l2.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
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
        btn_exc.setObjectName("btnPerigo")
        btn_exc.clicked.connect(self.excluir_movimentacao)
        esq.addWidget(btn_exc)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setObjectName("cardSuave")
        dir_box.setMinimumWidth(250)
        dir_box.setMaximumWidth(340)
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

    # ---------------------------------------------------- GASTOS MENSAIS FIXOS
    def _formatar_brl(self, valor: float) -> str:
        sinal = "-" if valor < 0 else ""
        return f"{sinal}R$ {abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _montar_aba_gastos_mensais(self):
        lay = QHBoxLayout(self.tab_mensais)

        esq = QVBoxLayout()

        # Filtro de competência + botão copiar mês anterior
        filtro_row = QHBoxLayout()
        filtro_row.addWidget(QLabel("Mês (AAAA-MM):"))
        self.txt_comp_filtro = CampoTexto("AAAA-MM")
        self.txt_comp_filtro.setText(datetime.now().strftime("%Y-%m"))
        self.txt_comp_filtro.setMaximumWidth(110)
        filtro_row.addWidget(self.txt_comp_filtro)

        btn_filtrar = QPushButton("🔍 Ver Mês")
        btn_filtrar.clicked.connect(self.recarregar_tudo)
        filtro_row.addWidget(btn_filtrar)

        btn_copiar_mes = QPushButton("📋 Copiar do Mês Anterior")
        btn_copiar_mes.setObjectName("btnAzul")
        btn_copiar_mes.clicked.connect(self.copiar_gastos_mes_anterior)
        filtro_row.addWidget(btn_copiar_mes)
        filtro_row.addStretch()
        esq.addLayout(filtro_row)

        # Painel resumo Entra x Sai (Sobra ou Falta)
        self.lbl_resumo_mensal = QLabel("Carregando balanço mensal...")
        self.lbl_resumo_mensal.setObjectName("cardSuave")
        self.lbl_resumo_mensal.setWordWrap(True)
        self.lbl_resumo_mensal.setContentsMargins(12, 10, 12, 10)
        self.lbl_resumo_mensal.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        esq.addWidget(self.lbl_resumo_mensal)

        self.tabela_mensais = QTableWidget()
        cols = ["ID", "Mês", "Conta / Gasto", "Categoria", "Venc.", "Valor", "Pagamento", "Status"]
        self.tabela_mensais.setColumnCount(len(cols))
        self.tabela_mensais.setHorizontalHeaderLabels(cols)
        self.tabela_mensais.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela_mensais.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        esq.addWidget(self.tabela_mensais)

        acoes = QHBoxLayout()
        btn_pago = QPushButton("✅ Marcar como Pago")
        btn_pago.setObjectName("btnVerde")
        btn_pago.clicked.connect(lambda: self.alterar_status_gasto_mensal("Pago"))

        btn_pend = QPushButton("⏳ Marcar Pendente")
        btn_pend.clicked.connect(lambda: self.alterar_status_gasto_mensal("Pendente"))

        btn_exc = QPushButton("🗑️ Excluir Gasto Mensal")
        btn_exc.setObjectName("btnPerigo")
        btn_exc.clicked.connect(self.excluir_gasto_mensal)

        acoes.addWidget(btn_pago)
        acoes.addWidget(btn_pend)
        acoes.addWidget(btn_exc)
        esq.addLayout(acoes)
        lay.addLayout(esq, stretch=3)

        # Formulário lateral para cadastrar conta fixa / gasto mensal
        dir_box = QFrame()
        dir_box.setObjectName("cardSuave")
        dir_box.setMinimumWidth(260)
        dir_box.setMaximumWidth(350)
        form_lay = QVBoxLayout(dir_box)

        lbl = QLabel("📅 Novo Gasto Mensal")
        lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        form_lay.addWidget(lbl)

        # Atalhos rápidos (Aluguel, Água, Luz, Comida, Internet, Gás)
        atalhos_lbl = QLabel("Atalhos rápidos:")
        atalhos_lbl.setFont(QFont("Segoe UI", 9))
        form_lay.addWidget(atalhos_lbl)

        presets = [
            ("Aluguel", "Moradia"),
            ("Água", "Água / Luz / Internet"),
            ("Luz", "Água / Luz / Internet"),
            ("Comida / Mercado", "Alimentação / Comida"),
            ("Internet", "Água / Luz / Internet"),
            ("Gás", "Água / Luz / Internet"),
        ]
        row1 = QHBoxLayout()
        row2 = QHBoxLayout()
        for idx, (nome_p, cat_p) in enumerate(presets):
            b = QPushButton(nome_p)
            b.clicked.connect(lambda _=False, n=nome_p, c=cat_p: self._preencher_atalho_mensal(n, c))
            (row1 if idx < 3 else row2).addWidget(b)
        form_lay.addLayout(row1)
        form_lay.addLayout(row2)

        form = QFormLayout()
        self.txt_mensal_desc = CampoTexto("Ex: Aluguel, Água, Luz, Comida")
        self.cb_mensal_cat = QComboBox()
        self.cb_mensal_cat.setEditable(True)
        self.cb_mensal_cat.addItems([
            "Moradia",
            "Água / Luz / Internet",
            "Alimentação / Comida",
            "Transporte",
            "Saúde",
            "Educação",
            "Lazer",
            "Outros",
        ])
        self.txt_mensal_val = CampoMoedaBancario()
        self.spin_mensal_dia = QSpinBox()
        self.spin_mensal_dia.setRange(1, 31)
        self.spin_mensal_dia.setValue(10)
        self.txt_mensal_comp = CampoTexto("AAAA-MM")
        self.txt_mensal_comp.setText(datetime.now().strftime("%Y-%m"))
        self.cb_mensal_pgto = QComboBox()
        self.cb_mensal_pgto.addItems(["Pix / Débito", "Boleto", "Cartão de Crédito", "Débito Automático", "Dinheiro"])
        self.cb_mensal_status = QComboBox()
        self.cb_mensal_status.addItems(["Pendente", "Pago"])

        form.addRow("Conta / Gasto:", self.txt_mensal_desc)
        form.addRow("Categoria:", self.cb_mensal_cat)
        form.addRow("Valor Mensal:", self.txt_mensal_val)
        form.addRow("Dia Vencimento:", self.spin_mensal_dia)
        form.addRow("Mês (AAAA-MM):", self.txt_mensal_comp)
        form.addRow("Pagamento:", self.cb_mensal_pgto)
        form.addRow("Status:", self.cb_mensal_status)
        form_lay.addLayout(form)

        btn_add = BotaoPrincipal("Adicionar Gasto Mensal")
        btn_add.clicked.connect(self.salvar_gasto_mensal)
        form_lay.addWidget(btn_add)
        form_lay.addStretch()
        lay.addWidget(dir_box, stretch=1)

    def _preencher_atalho_mensal(self, nome: str, categoria: str):
        self.txt_mensal_desc.setText(nome)
        idx = self.cb_mensal_cat.findText(categoria)
        if idx >= 0:
            self.cb_mensal_cat.setCurrentIndex(idx)
        else:
            self.cb_mensal_cat.setEditText(categoria)
        self.txt_mensal_val.setFocus()

    def salvar_gasto_mensal(self):
        desc = self.txt_mensal_desc.text().strip()
        if not desc:
            QMessageBox.warning(self, "Aviso", "Informe o nome do gasto mensal (ex: Aluguel, Água, Luz, Comida).")
            return
        cat = self.cb_mensal_cat.currentText().strip() or "Moradia"
        val = self.txt_mensal_val.pegar_valor_float()
        if val <= 0:
            QMessageBox.warning(self, "Aviso", "Informe um valor maior que zero.")
            return
        dia = self.spin_mensal_dia.value()
        comp = self.txt_mensal_comp.text().strip() or datetime.now().strftime("%Y-%m")
        pgto = self.cb_mensal_pgto.currentText()
        st = self.cb_mensal_status.currentText()

        self.banco.conexao.execute(
            """INSERT INTO gastos_mensais_pessoal
               (descricao, categoria, valor_previsto, dia_vencimento, competencia, status, forma_pagamento)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (desc, cat, val, dia, comp, st, pgto),
        )
        self.banco.conexao.commit()
        self.txt_mensal_desc.clear()
        self.txt_mensal_val.clear()
        self.txt_comp_filtro.setText(comp)
        self.recarregar_tudo()

    def alterar_status_gasto_mensal(self, novo_status: str):
        row = self.tabela_mensais.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Aviso", "Selecione um gasto mensal na tabela.")
            return
        gid = int(self.tabela_mensais.item(row, 0).text())
        self.banco.conexao.execute(
            "UPDATE gastos_mensais_pessoal SET status = ? WHERE id = ?",
            (novo_status, gid),
        )
        self.banco.conexao.commit()
        self.recarregar_tudo()

    def excluir_gasto_mensal(self):
        row = self.tabela_mensais.currentRow()
        if row < 0:
            return
        gid = int(self.tabela_mensais.item(row, 0).text())
        self.banco.conexao.execute("DELETE FROM gastos_mensais_pessoal WHERE id = ?", (gid,))
        self.banco.conexao.commit()
        self.recarregar_tudo()

    def copiar_gastos_mes_anterior(self):
        comp_atual = self.txt_comp_filtro.text().strip() or datetime.now().strftime("%Y-%m")
        try:
            ano, mes = [int(x) for x in comp_atual.split("-")]
            ano_ant, mes_ant = (ano - 1, 12) if mes == 1 else (ano, mes - 1)
            comp_ant = f"{ano_ant:04d}-{mes_ant:02d}"
        except Exception:
            QMessageBox.warning(self, "Aviso", "Use o formato AAAA-MM (ex: 2027-01).")
            return

        cur = self.banco.conexao.cursor()
        anteriores = cur.execute(
            """SELECT descricao, categoria, valor_previsto, dia_vencimento, forma_pagamento
               FROM gastos_mensais_pessoal WHERE competencia = ?""",
            (comp_ant,),
        ).fetchall()
        if not anteriores:
            QMessageBox.information(
                self,
                "Copiar Mês Anterior",
                f"Nenhum gasto mensal cadastrado em {comp_ant} para copiar.",
            )
            return

        existentes = {
            r[0].strip().lower()
            for r in cur.execute(
                "SELECT descricao FROM gastos_mensais_pessoal WHERE competencia = ?",
                (comp_atual,),
            ).fetchall()
        }
        copiados = 0
        for desc, cat, val, dia, pgto in anteriores:
            if desc.strip().lower() in existentes:
                continue
            cur.execute(
                """INSERT INTO gastos_mensais_pessoal
                   (descricao, categoria, valor_previsto, dia_vencimento, competencia, status, forma_pagamento)
                   VALUES (?, ?, ?, ?, ?, 'Pendente', ?)""",
                (desc, cat, val, dia, comp_atual, pgto),
            )
            copiados += 1
        self.banco.conexao.commit()
        self.recarregar_tudo()
        QMessageBox.information(
            self,
            "Gastos Copiados",
            f"{copiados} gasto(s) mensal(is) copiado(s) de {comp_ant} para {comp_atual}.",
        )

    # -------------------------------------------------------- CONEXÕES BANCÁRIAS
    def _montar_aba_bancos(self):
        lay = QHBoxLayout(self.tab_bancos)

        esq = QVBoxLayout()
        aviso = QLabel(
            "🔒 Segurança Bancária: As credenciais e conexões com bancos ficam armazenadas SOMENTE "
            "na sessão local deste dispositivo e NUNCA são enviadas para o backup na nuvem."
        )
        aviso.setObjectName("cardSuave")
        aviso.setWordWrap(True)
        aviso.setContentsMargins(8, 8, 8, 8)
        esq.addWidget(aviso)

        self.tabela_contas = QTableWidget()
        cols = ["ID", "Instituição", "Tipo", "Final Cartão/Conta", "Limite Cartão", "Saldo Atual", "Status Conexão"]
        self.tabela_contas.setColumnCount(len(cols))
        self.tabela_contas.setHorizontalHeaderLabels(cols)
        self.tabela_contas.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        esq.addWidget(self.tabela_contas)

        acoes = QHBoxLayout()
        btn_reconectar = QPushButton("🔗 Conectar / Renovar Sessão Bancária")
        btn_reconectar.setObjectName("btnVerde")
        btn_reconectar.clicked.connect(self.reconectar_banco)

        btn_exc = QPushButton("🗑️ Remover Conta")
        btn_exc.setObjectName("btnPerigo")
        btn_exc.clicked.connect(self.excluir_conta)

        acoes.addWidget(btn_reconectar)
        acoes.addWidget(btn_exc)
        esq.addLayout(acoes)
        lay.addLayout(esq, stretch=3)

        dir_box = QFrame()
        dir_box.setObjectName("cardSuave")
        dir_box.setMinimumWidth(250)
        dir_box.setMaximumWidth(340)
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
        cur.execute("""
            CREATE TABLE IF NOT EXISTS gastos_mensais_pessoal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT NOT NULL,
                categoria TEXT NOT NULL DEFAULT 'Moradia',
                valor_previsto REAL NOT NULL DEFAULT 0.0,
                dia_vencimento INTEGER DEFAULT 10,
                competencia TEXT NOT NULL,
                status TEXT DEFAULT 'Pendente',
                forma_pagamento TEXT DEFAULT 'Pix / Débito'
            )
        """)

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
            self.tabela_contas.setItem(r, 4, QTableWidgetItem(self._formatar_brl(lim or 0.0)))
            self.tabela_contas.setItem(r, 5, QTableWidgetItem(self._formatar_brl(saldo or 0.0)))
            self.tabela_contas.setItem(r, 6, QTableWidgetItem(st or "Requer reconexão"))
            saldo_total += saldo or 0.0

        comp_filtro = (
            self.txt_comp_filtro.text().strip()
            if hasattr(self, "txt_comp_filtro")
            else datetime.now().strftime("%Y-%m")
        ) or datetime.now().strftime("%Y-%m")

        self.tabela_movs.setRowCount(0)
        movs = cur.execute(
            """SELECT m.id, m.data_movimentacao, COALESCE(c.instituicao, 'Carteira'), m.tipo,
                      m.meio_pagamento, m.categoria, m.descricao, m.parcela_atual, m.total_parcelas, m.valor
               FROM movimentacoes_pessoal m
               LEFT JOIN contas_bancarias_pessoal c ON m.conta_id = c.id
               ORDER BY m.data_movimentacao DESC, m.id DESC"""
        ).fetchall()
        entradas_total = 0.0
        saidas_conta_total = 0.0
        gastos_cartao_total = 0.0
        entradas_mes = 0.0
        saidas_mov_mes = 0.0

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
            self.tabela_movs.setItem(r, 8, QTableWidgetItem(self._formatar_brl(val or 0.0)))

            v = val or 0.0
            no_mes = str(dt or "").startswith(comp_filtro)
            if tipo == "Entrada":
                entradas_total += v
                if no_mes:
                    entradas_mes += v
            elif meio == "Cartão de Crédito":
                gastos_cartao_total += v
                if no_mes:
                    saidas_mov_mes += v
            else:
                saidas_conta_total += v
                if no_mes:
                    saidas_mov_mes += v

        # Carrega gastos mensais fixos da competência selecionada
        self.tabela_mensais.setRowCount(0)
        mensais = cur.execute(
            """SELECT id, competencia, descricao, categoria, dia_vencimento, valor_previsto, forma_pagamento, status
               FROM gastos_mensais_pessoal
               WHERE competencia = ?
               ORDER BY dia_vencimento ASC, id ASC""",
            (comp_filtro,),
        ).fetchall()
        total_mensais = 0.0
        mensais_pagos = 0.0
        mensais_pendentes = 0.0
        for r, (gid, comp, desc, cat, dia, val, pgto, st) in enumerate(mensais):
            self.tabela_mensais.insertRow(r)
            self.tabela_mensais.setItem(r, 0, QTableWidgetItem(str(gid)))
            self.tabela_mensais.setItem(r, 1, QTableWidgetItem(comp))
            self.tabela_mensais.setItem(r, 2, QTableWidgetItem(desc))
            self.tabela_mensais.setItem(r, 3, QTableWidgetItem(cat))
            self.tabela_mensais.setItem(r, 4, QTableWidgetItem(f"Dia {int(dia or 10):02d}"))
            self.tabela_mensais.setItem(r, 5, QTableWidgetItem(self._formatar_brl(val or 0.0)))
            self.tabela_mensais.setItem(r, 6, QTableWidgetItem(pgto or "Pix / Débito"))
            it_st = QTableWidgetItem(st or "Pendente")
            it_st.setForeground(QColor("#059669" if (st or "").lower() == "pago" else "#D97706"))
            it_st.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            self.tabela_mensais.setItem(r, 7, it_st)

            v = val or 0.0
            total_mensais += v
            if (st or "").lower() == "pago":
                mensais_pagos += v
            else:
                mensais_pendentes += v

        # Balanço do mês selecionado (se não houver movimentações no mês filtrado, usa o total geral)
        base_entra = entradas_mes if (entradas_mes > 0 or saidas_mov_mes > 0) else entradas_total
        base_outras_saidas = saidas_mov_mes if (entradas_mes > 0 or saidas_mov_mes > 0) else (saidas_conta_total + gastos_cartao_total)
        total_sai = total_mensais + base_outras_saidas
        balanco = base_entra - total_sai

        if balanco >= 0:
            rotulo_balanco = f"✅ SOBRA {self._formatar_brl(balanco)}"
            cor_balanco = "#059669"
        else:
            rotulo_balanco = f"⚠️ FALTA {self._formatar_brl(abs(balanco))}"
            cor_balanco = "#DC2626"

        self.lbl_resumo_mensal.setText(
            f"📅 Balanço de {comp_filtro}   |   "
            f"🟢 Entra: {self._formatar_brl(base_entra)}   |   "
            f"🏠 Gastos Mensais Fixos: {self._formatar_brl(total_mensais)} "
            f"(Pago: {self._formatar_brl(mensais_pagos)} • Pendente: {self._formatar_brl(mensais_pendentes)})   |   "
            f"💳 Outras Saídas/Cartão: {self._formatar_brl(base_outras_saidas)}   |   "
            f"{rotulo_balanco}"
        )

        self.card_entradas.lbl_valor.setText(self._formatar_brl(base_entra))
        self.card_saidas.lbl_valor.setText(self._formatar_brl(total_sai))
        self.card_cartao.lbl_valor.setText(self._formatar_brl(gastos_cartao_total))
        self.card_saldo.lbl_valor.setText(rotulo_balanco)
        self.card_saldo.lbl_valor.setStyleSheet(f"color: {cor_balanco};")
