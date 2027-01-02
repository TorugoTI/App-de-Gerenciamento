"""Motor centralizado de Tema (Claro / Escuro) e ajuste responsivo de tela para PyQt6.

Paleta moderna SaaS (Slate + Esmeralda/Teal + Índigo + Âmbar) com alto contraste:
1. Impede que o Modo Escuro do Windows faça o Qt6 desenhar letras brancas em fundos claros
   (estilo Fusion + QPalette completo + QSS global explícito).
2. Verifica `availableGeometry()` do monitor atual (respeitando barra de tarefas e DPI)
   para que o launcher e as telas nunca fiquem maiores que monitores menores.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QPalette, QPixmap
from PyQt6.QtWidgets import QApplication, QFrame, QScrollArea, QWidget

from core.paths import pasta_dados, raiz_recursos

TEMAS: dict[str, dict[str, str]] = {
    "claro": {
        "nome": "claro",
        "bg_app": "#F1F5F9",
        "bg_sidebar": "#FFFFFF",
        "bg_surface": "#FFFFFF",
        "bg_card_soft": "#F8FAFC",
        "bg_input": "#FFFFFF",
        "bg_table_alt": "#F8FAFC",
        "bg_header": "#E2E8F0",
        "bg_tab": "#E2E8F0",
        "bg_btn": "#E2E8F0",
        "bg_btn_hover": "#CBD5E1",
        "bg_btn_pressed": "#94A3B8",
        "border": "#CBD5E1",
        "border_input": "#94A3B8",
        "text": "#0F172A",
        "text_muted": "#475569",
        "text_placeholder": "#64748B",
        "text_on_accent": "#FFFFFF",
        "accent": "#0D9488",
        "accent_hover": "#0F766E",
        "selection_bg": "#CCFBF1",
        "selection_text": "#0F172A",
        "danger": "#DC2626",
        "danger_hover": "#B91C1C",
        "success": "#059669",
        "success_hover": "#047857",
        "info": "#2563EB",
        "info_hover": "#1D4ED8",
        "card_verde": "#0F766E",
        "card_bege": "#475569",
        "card_ambar": "#D97706",
        "card_azul": "#2563EB",
        "card_texto": "#FFFFFF",
        "nav_hover": "#F1F5F9",
        "sair_hover": "#FEE2E2",
        "badge_bg": "#CCFBF1",
        "badge_text": "#115E59",
    },
    "escuro": {
        "nome": "escuro",
        "bg_app": "#0B1120",
        "bg_sidebar": "#111827",
        "bg_surface": "#1E293B",
        "bg_card_soft": "#162032",
        "bg_input": "#0F172A",
        "bg_table_alt": "#172033",
        "bg_header": "#0F172A",
        "bg_tab": "#162032",
        "bg_btn": "#283548",
        "bg_btn_hover": "#334155",
        "bg_btn_pressed": "#1E293B",
        "border": "#334155",
        "border_input": "#475569",
        "text": "#F8FAFC",
        "text_muted": "#94A3B8",
        "text_placeholder": "#64748B",
        "text_on_accent": "#FFFFFF",
        "accent": "#14B8A6",
        "accent_hover": "#0D9488",
        "selection_bg": "#115E59",
        "selection_text": "#F0FDFA",
        "danger": "#EF4444",
        "danger_hover": "#DC2626",
        "success": "#10B981",
        "success_hover": "#059669",
        "info": "#3B82F6",
        "info_hover": "#2563EB",
        "card_verde": "#0F766E",
        "card_bege": "#334155",
        "card_ambar": "#B45309",
        "card_azul": "#1D4ED8",
        "card_texto": "#F8FAFC",
        "nav_hover": "#1E293B",
        "sair_hover": "#3B1820",
        "badge_bg": "#134E4A",
        "badge_text": "#5EEAD4",
    },
}

_TEMA_ATUAL = "claro"
_LISTENERS: list[Callable[[str], None]] = []


def caminho_logo_png() -> Path:
    return raiz_recursos() / "ui" / "assets" / "logo.png"


def caminho_icone_app() -> Path:
    ico = raiz_recursos() / "icone.ico"
    if ico.is_file():
        return ico
    return caminho_logo_png()


def carregar_icone_app() -> QIcon:
    caminho = caminho_icone_app()
    if caminho.is_file():
        return QIcon(str(caminho))
    return QIcon()


def carregar_pixmap_logo(tamanho: int = 56) -> QPixmap | None:
    caminho = caminho_logo_png()
    if not caminho.is_file():
        return None
    pix = QPixmap(str(caminho))
    if pix.isNull():
        return None
    return pix.scaled(
        tamanho,
        tamanho,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


def _arquivo_preferencias() -> Path:
    return pasta_dados() / "preferencias.json"


def carregar_tema_salvo() -> str:
    try:
        arq = _arquivo_preferencias()
        if arq.is_file():
            dados = json.loads(arq.read_text(encoding="utf-8"))
            tema = str(dados.get("tema", "claro")).lower().strip()
            if tema in TEMAS:
                return tema
    except Exception:
        pass
    return "claro"


def salvar_tema(tema: str) -> None:
    if tema not in TEMAS:
        return
    try:
        arq = _arquivo_preferencias()
        dados: dict[str, Any] = {}
        if arq.is_file():
            try:
                dados = json.loads(arq.read_text(encoding="utf-8"))
            except Exception:
                dados = {}
        dados["tema"] = tema
        arq.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def tema_atual() -> str:
    return _TEMA_ATUAL


def cores_tema(tema: str | None = None) -> dict[str, str]:
    chave = tema if tema in TEMAS else _TEMA_ATUAL
    return TEMAS[chave]


def registrar_listener_tema(fn: Callable[[str], None]) -> None:
    if fn not in _LISTENERS:
        _LISTENERS.append(fn)


def remover_listener_tema(fn: Callable[[str], None]) -> None:
    if fn in _LISTENERS:
        _LISTENERS.remove(fn)


def construir_paleta(tema: str) -> QPalette:
    c = cores_tema(tema)
    pal = QPalette()

    bg_app = QColor(c["bg_app"])
    bg_surface = QColor(c["bg_surface"])
    bg_alt = QColor(c["bg_table_alt"])
    bg_btn = QColor(c["bg_btn"])
    txt = QColor(c["text"])
    txt_muted = QColor(c["text_muted"])
    txt_ph = QColor(c["text_placeholder"])
    sel_bg = QColor(c["selection_bg"])
    sel_txt = QColor(c["selection_text"])

    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
        pal.setColor(group, QPalette.ColorRole.Window, bg_app)
        pal.setColor(group, QPalette.ColorRole.WindowText, txt)
        pal.setColor(group, QPalette.ColorRole.Base, bg_surface)
        pal.setColor(group, QPalette.ColorRole.AlternateBase, bg_alt)
        pal.setColor(group, QPalette.ColorRole.ToolTipBase, bg_surface)
        pal.setColor(group, QPalette.ColorRole.ToolTipText, txt)
        pal.setColor(group, QPalette.ColorRole.Text, txt)
        pal.setColor(group, QPalette.ColorRole.PlaceholderText, txt_ph)
        pal.setColor(group, QPalette.ColorRole.Button, bg_btn)
        pal.setColor(group, QPalette.ColorRole.ButtonText, txt)
        pal.setColor(group, QPalette.ColorRole.BrightText, QColor("#FFFFFF"))
        pal.setColor(group, QPalette.ColorRole.Highlight, sel_bg)
        pal.setColor(group, QPalette.ColorRole.HighlightedText, sel_txt)
        pal.setColor(group, QPalette.ColorRole.Link, QColor(c["info"]))

    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, txt_muted)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, txt_muted)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, txt_muted)
    return pal


def construir_qss_global(tema: str) -> str:
    c = cores_tema(tema)
    return f"""
        QWidget {{
            color: {c['text']};
            font-family: "Segoe UI", Arial, sans-serif;
        }}
        QMainWindow, QDialog {{
            background-color: {c['bg_app']};
            color: {c['text']};
        }}
        QMessageBox, QInputDialog {{
            background-color: {c['bg_app']};
            color: {c['text']};
        }}
        QMessageBox QLabel, QInputDialog QLabel {{
            color: {c['text']};
            background: transparent;
        }}
        QLabel {{
            color: {c['text']};
            background: transparent;
        }}
        QLabel#lblMuted {{
            color: {c['text_muted']};
        }}
        QLabel#lblErro {{
            color: {c['danger']};
            font-weight: bold;
        }}
        QLabel#lblVersaoBadge {{
            background-color: {c['badge_bg']};
            color: {c['badge_text']};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: bold;
        }}
        QLabel#caixaCodigo {{
            background-color: {c['bg_surface']};
            color: {c['text']};
            border: 1px solid {c['border']};
            border-radius: 8px;
            padding: 14px;
        }}
        QFrame#sidebar {{
            background-color: {c['bg_sidebar']};
            border-right: 1px solid {c['border']};
        }}
        QFrame#cardSuave, QWidget#cardSuave {{
            background-color: {c['bg_card_soft']};
            border: 1px solid {c['border']};
            border-radius: 10px;
        }}
        QFrame#cardSurface, QWidget#cardSurface {{
            background-color: {c['bg_surface']};
            border: 1px solid {c['border']};
            border-radius: 10px;
        }}
        QFrame#cardDestaqueVerde, QWidget#cardDestaqueVerde {{
            background-color: {c['card_verde']};
            border-radius: 10px;
        }}
        QFrame#cardDestaqueBege, QWidget#cardDestaqueBege {{
            background-color: {c['card_bege']};
            border-radius: 10px;
        }}
        QFrame#cardDestaqueAmbar, QWidget#cardDestaqueAmbar {{
            background-color: {c['card_ambar']};
            border-radius: 10px;
        }}
        QFrame#cardDestaqueAzul, QWidget#cardDestaqueAzul {{
            background-color: {c['card_azul']};
            border-radius: 10px;
        }}
        QFrame#cardDestaqueVerde QLabel, QWidget#cardDestaqueVerde QLabel,
        QFrame#cardDestaqueBege QLabel, QWidget#cardDestaqueBege QLabel,
        QFrame#cardDestaqueAmbar QLabel, QWidget#cardDestaqueAmbar QLabel,
        QFrame#cardDestaqueAzul QLabel, QWidget#cardDestaqueAzul QLabel {{
            color: {c['card_texto']};
            background: transparent;
        }}
        QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit {{
            background-color: {c['bg_input']};
            color: {c['text']};
            border: 1px solid {c['border_input']};
            border-radius: 7px;
            padding: 8px 11px;
            selection-background-color: {c['selection_bg']};
            selection-color: {c['selection_text']};
        }}
        QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QTimeEdit:focus {{
            border: 2px solid {c['accent']};
        }}
        QComboBox {{
            background-color: {c['bg_input']};
            color: {c['text']};
            border: 1px solid {c['border_input']};
            border-radius: 7px;
            padding: 8px 11px;
            font-weight: 600;
        }}
        QComboBox:focus {{
            border: 2px solid {c['accent']};
        }}
        QComboBox QAbstractItemView {{
            background-color: {c['bg_surface']};
            color: {c['text']};
            border: 1px solid {c['border']};
            selection-background-color: {c['selection_bg']};
            selection-color: {c['selection_text']};
        }}
        QTableWidget, QTableView, QListWidget {{
            background-color: {c['bg_surface']};
            alternate-background-color: {c['bg_table_alt']};
            color: {c['text']};
            gridline-color: {c['border']};
            border: 1px solid {c['border']};
            border-radius: 8px;
            selection-background-color: {c['selection_bg']};
            selection-color: {c['selection_text']};
        }}
        QTableWidget::item, QListWidget::item {{
            color: {c['text']};
            padding: 5px;
        }}
        QTableWidget::item:selected, QListWidget::item:selected {{
            background-color: {c['selection_bg']};
            color: {c['selection_text']};
        }}
        QHeaderView::section {{
            background-color: {c['bg_header']};
            color: {c['text']};
            padding: 8px;
            font-weight: bold;
            border: none;
            border-right: 1px solid {c['border']};
            border-bottom: 1px solid {c['border']};
        }}
        QTabWidget::pane {{
            border: 1px solid {c['border']};
            background-color: {c['bg_surface']};
            border-radius: 8px;
        }}
        QTabBar::tab {{
            background-color: {c['bg_tab']};
            color: {c['text_muted']};
            padding: 9px 16px;
            border-top-left-radius: 7px;
            border-top-right-radius: 7px;
            font-weight: bold;
            margin-right: 3px;
        }}
        QTabBar::tab:selected {{
            background-color: {c['bg_surface']};
            color: {c['text']};
            border-bottom: 3px solid {c['accent']};
        }}
        QCheckBox, QRadioButton {{
            color: {c['text']};
            background: transparent;
            spacing: 6px;
        }}
        QPushButton {{
            background-color: {c['bg_btn']};
            color: {c['text']};
            border: 1px solid {c['border']};
            border-radius: 7px;
            padding: 9px 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {c['bg_btn_hover']};
        }}
        QPushButton:pressed {{
            background-color: {c['bg_btn_pressed']};
        }}
        QPushButton:disabled {{
            color: {c['text_muted']};
        }}
        QPushButton#btnAccent {{
            background-color: {c['accent']};
            color: {c['text_on_accent']};
            border: none;
        }}
        QPushButton#btnAccent:hover {{
            background-color: {c['accent_hover']};
        }}
        QPushButton#btnVerde {{
            background-color: {c['success']};
            color: #FFFFFF;
            border: none;
        }}
        QPushButton#btnVerde:hover {{
            background-color: {c['success_hover']};
        }}
        QPushButton#btnAzul {{
            background-color: {c['info']};
            color: #FFFFFF;
            border: none;
        }}
        QPushButton#btnAzul:hover {{
            background-color: {c['info_hover']};
        }}
        QPushButton#btnPerigo {{
            background-color: {c['danger']};
            color: #FFFFFF;
            border: none;
        }}
        QPushButton#btnPerigo:hover {{
            background-color: {c['danger_hover']};
        }}
        QPushButton#btnLink {{
            background-color: transparent;
            color: {c['info']};
            border: none;
            text-decoration: underline;
            font-weight: 600;
            padding: 4px;
        }}
        QPushButton#btnLink:hover {{
            color: {c['accent']};
            background-color: transparent;
        }}
        QMenu {{
            background-color: {c['bg_surface']};
            color: {c['text']};
            border: 1px solid {c['border']};
        }}
        QMenu::item:selected {{
            background-color: {c['selection_bg']};
            color: {c['selection_text']};
        }}
        QScrollArea {{
            background: transparent;
            border: none;
        }}
        QScrollBar:vertical {{
            background: {c['bg_app']};
            width: 10px;
            border-radius: 5px;
        }}
        QScrollBar::handle:vertical {{
            background: {c['border_input']};
            min-height: 24px;
            border-radius: 5px;
        }}
        QScrollBar:horizontal {{
            background: {c['bg_app']};
            height: 10px;
            border-radius: 5px;
        }}
        QScrollBar::handle:horizontal {{
            background: {c['border_input']};
            min-width: 24px;
            border-radius: 5px;
        }}
    """


def aplicar_tema(app: QApplication | None = None, tema: str | None = None, salvar: bool = False) -> str:
    global _TEMA_ATUAL
    alvo = tema if tema in TEMAS else carregar_tema_salvo()
    _TEMA_ATUAL = alvo
    if salvar:
        salvar_tema(alvo)

    inst = app or QApplication.instance()
    if isinstance(inst, QApplication):
        inst.setStyle("Fusion")
        inst.setPalette(construir_paleta(alvo))
        inst.setStyleSheet(construir_qss_global(alvo))

    for fn in list(_LISTENERS):
        try:
            fn(alvo)
        except Exception:
            pass
    return alvo


def alternar_tema(app: QApplication | None = None) -> str:
    proximo = "escuro" if _TEMA_ATUAL == "claro" else "claro"
    return aplicar_tema(app=app, tema=proximo, salvar=True)


def rotulo_botao_tema() -> str:
    return "☀️  Modo Claro" if _TEMA_ATUAL == "escuro" else "🌙  Modo Escuro"


# ------------------------------------------------------------------
# Ajuste automático de janelas para monitores menores e DPI alto
# ------------------------------------------------------------------
def calcular_geometria_segura(
    avail_w: int,
    avail_h: int,
    largura_ideal: int,
    altura_ideal: int,
    *,
    fator_w: float = 0.94,
    fator_h: float = 0.90,
) -> tuple[int, int, bool]:
    """Retorna (largura_final, altura_final, deve_maximizar) cabendo na tela disponível."""
    max_w = max(320, int(avail_w * fator_w))
    max_h = max(240, int(avail_h * fator_h))
    w = min(largura_ideal, max_w)
    h = min(altura_ideal, max_h)
    tela_pequena = avail_w <= 1366 or avail_h <= 780 or w < largura_ideal or h < altura_ideal
    return w, h, tela_pequena


def obter_geometria_tela_disponivel(widget: QWidget | None = None) -> QRect:
    screen = None
    if widget is not None and widget.screen() is not None:
        screen = widget.screen()
    if screen is None:
        screen = QGuiApplication.primaryScreen()
    if screen is None:
        return QRect(0, 0, 1280, 720)
    return screen.availableGeometry()


def ajustar_janela_na_tela(
    widget: QWidget,
    largura_ideal: int,
    altura_ideal: int,
    *,
    min_w: int = 360,
    min_h: int = 260,
    maximizar_em_tela_pequena: bool = False,
) -> bool:
    """Dimensiona e centraliza a janela dentro de availableGeometry() sem cortar barras/botões."""
    avail = obter_geometria_tela_disponivel(widget)
    w, h, tela_pequena = calcular_geometria_segura(
        avail.width(), avail.height(), largura_ideal, altura_ideal
    )

    widget.setMinimumSize(min(min_w, w), min(min_h, h))
    widget.resize(w, h)

    x = avail.left() + max(0, (avail.width() - w) // 2)
    y = avail.top() + max(0, (avail.height() - h) // 2)
    widget.move(x, y)

    if maximizar_em_tela_pequena and tela_pequena:
        widget.setWindowState(widget.windowState() | Qt.WindowState.WindowMaximized)
        return True
    return False


def envolver_em_scroll(widget: QWidget) -> QScrollArea:
    """Envolve qualquer widget em um QScrollArea limpo para telas com pouca altura."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    scroll.setWidget(widget)
    return scroll
