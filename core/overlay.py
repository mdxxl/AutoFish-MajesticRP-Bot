"""
Majestic RP Fishing Bot - Overlay UI
Сверхлёгкий оверлей поверх GTA V с поддержкой сквозного клика (WS_EX_TRANSPARENT)
и предотвращением перехвата фокуса ввода (WS_EX_NOACTIVATE).
Компактный размер под виджеты интерфейса Majestic RP.

Оформление: графитовый оверлей в духе Majestic RP — почти чёрные поверхности,
фирменный малиновый акцент, крупные цифры улова и тихий журнал событий.
"""
import os
import sys
import json
import time
import html
import ctypes
from ctypes import wintypes
from PyQt6.QtCore import Qt, QPoint, pyqtSlot, QTimer, QRectF, QSize
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPen, QPalette
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTextBrowser, QPushButton, QFrame, QGraphicsDropShadowEffect, QSizePolicy
)

try:
    from bot_bridge import get_bridge
except ImportError:
    from core.bot_bridge import get_bridge

user32 = ctypes.windll.user32
LONG_PTR = ctypes.c_int64

user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
user32.SetWindowLongPtrW.restype = LONG_PTR

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE = 0x08000000

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "overlay_config.json")
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(PROJECT_DIR, "assets", "fonts")

DEFAULT_CONFIG = {
    "x": 2134,
    "y": 398,
    "width": 414,
    "height": 355,
    "click_through": True,
    "opacity": 0.98
}

# Палитра: графит Majestic RP + фирменный малиновый акцент.
C_BG = "#0e0d0c"
C_READOUT = "#131211"
C_READOUT_BORDER = "#242120"
C_LOG_BG = "#101010"
C_SURFACE = "#1a1817"
C_SURFACE_HOVER = "#211e1c"
C_BORDER = "#292624"
C_DIVIDER = "#2a2724"
C_TEXT = "#f2efe9"
C_SECONDARY = "#a8a39c"
C_MUTED = "#8a857f"
C_FAINT = "#807b75"
C_KEY_TEXT = "#b8b2ab"
C_ACCENT = "#e81c5a"
C_ACCENT_BTN = "#e01552"
C_ACCENT_BTN_HOVER = "#d9124e"
C_ACCENT_BTN_PRESS = "#c60b44"
C_GREEN = "#63bf82"
C_AMBER = "#d7a44a"
C_RED = "#ff5c86"

FONT_UI = "'Golos Text', 'Segoe UI'"
FONT_MONO = "'PT Mono', 'Consolas', 'Courier New'"
FONT_FILES = ("GolosText-Variable.ttf", "PTMono-Regular.ttf")


def load_interface_fonts():
    """Подключает шрифты из assets/fonts; без них Qt использует системные."""
    for filename in FONT_FILES:
        path = os.path.join(FONT_DIR, filename)
        if os.path.exists(path):
            try:
                QFontDatabase.addApplicationFont(path)
            except Exception:
                pass


def load_overlay_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return {**DEFAULT_CONFIG, **json.load(f)}
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_overlay_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4, ensure_ascii=False)
    except Exception:
        pass


class KeyCap(QLabel):
    """Компактный кейкап для горячей клавиши."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("keyCap")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(16)
        self.setMinimumWidth(24)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)


class ActionButton(QPushButton):
    """Главная кнопка оверлея: текстовая, без иконок и системного хрома."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._hover = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(36)
        self.setMinimumWidth(196)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFlat(True)
        self.set_running(False)

    def set_running(self, running: bool):
        self._running = bool(running)
        self.setText("Пауза" if self._running else "Старт")
        self.setAccessibleName("Поставить на паузу" if self._running else "Запустить бота")
        self.setToolTip("Пауза · F5" if self._running else "Старт · F5")
        self.update()

    def sizeHint(self):
        return QSize(232, 36)

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        pressed = self.isDown()

        if self._running:
            fill = C_ACCENT_BTN_PRESS if pressed else (C_SURFACE_HOVER if self._hover else C_SURFACE)
            border = "#423c37" if self._hover else "#37322f"
            fg = C_TEXT
            key_bg = QColor("#262220")
            key_border = QColor("#3b3632")
            key_fg = QColor("#c2bcb4")
        else:
            fill = C_ACCENT_BTN_PRESS if pressed else (C_ACCENT_BTN_HOVER if self._hover else C_ACCENT_BTN)
            border = C_ACCENT
            fg = "#ffffff"
            key_bg = QColor(255, 255, 255, 45)
            key_border = QColor(255, 255, 255, 100)
            key_fg = QColor("#ffffff")

        painter.setPen(QPen(QColor(border), 1))
        painter.setBrush(QColor(fill))
        painter.drawRoundedRect(rect, 6, 6)

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#ffffff"), 1))
            painter.drawRoundedRect(rect.adjusted(2, 2, -2, -2), 4, 4)

        # Подпись.
        label_font = QFont()
        label_font.setFamilies(["Golos Text", "Segoe UI"])
        label_font.setPixelSize(13)
        label_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(label_font)
        painter.setPen(QColor(fg))
        label_rect = QRectF(16, 0, self.width() - 16 - 72, self.height())
        painter.drawText(
            label_rect,
            int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
            self.text()
        )

        # Кейкап F5 внутри кнопки.
        key_width = 28.0
        key_height = 18.0
        key_rect = QRectF(self.width() - 16 - key_width, (self.height() - key_height) / 2, key_width, key_height)
        painter.setPen(QPen(key_border, 1))
        painter.setBrush(key_bg)
        painter.drawRoundedRect(key_rect, 3, 3)

        key_font = QFont()
        key_font.setFamilies(["Golos Text", "Segoe UI"])
        key_font.setPixelSize(10)
        key_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(key_font)
        painter.setPen(key_fg)
        painter.drawText(key_rect, int(Qt.AlignmentFlag.AlignCenter), "F5")


class FishingOverlay(QWidget):
    def __init__(self):
        super().__init__()

        self.cfg = load_overlay_config()
        self.click_through = self.cfg.get("click_through", True)
        self.caught_count = 0
        self.released_count = 0
        self.is_running = False
        self.current_mode = "take"
        self.game_active = False

        # Перемещение окна мышью (когда режим кликов выключен)
        self.drag_position = QPoint()
        self.is_dragging = False

        self._init_window()
        load_interface_fonts()
        self._init_ui()
        self._connect_signals()

        width = max(414, int(self.cfg.get("width", 414)))
        height = max(355, int(self.cfg.get("height", 355)))
        self.setMinimumSize(414, 355)
        self.resize(width, height)
        self.move(self.cfg.get("x", 2134), self.cfg.get("y", 398))

        self.update_window_styles()

        # Локальный таймер для периодической проверки хоткея F3 (переключение режима кликов)
        self.hotkey_timer = QTimer(self)
        self.hotkey_timer.timeout.connect(self._check_hotkeys)
        self.hotkey_timer.start(100)

    def _init_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle("Majestic RP Fishing Overlay")

    def update_window_styles(self):
        """Применяет Win32 стили для click-through и non-activation."""
        try:
            hwnd = int(self.winId())
            cur_style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)

            # Базовые стили: слоистое окно + никогда не перехватывает фокус ввода у GTA V
            new_style = cur_style | WS_EX_LAYERED | WS_EX_NOACTIVATE

            if self.click_through:
                # В сквозном режиме клики проходят прямо сквозь окно в игру
                new_style |= WS_EX_TRANSPARENT
            else:
                # В режиме перемещения окно можно перетаскивать мышкой
                new_style &= ~WS_EX_TRANSPARENT

            user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, new_style)
        except Exception as e:
            print(f"[Overlay] Ошибка применения стилей Win32: {e}")

    def toggle_click_through(self):
        """Переключает режим сквозных кликов (F3) и гарантированно сохраняет позицию."""
        self.click_through = not self.click_through
        self.cfg["click_through"] = self.click_through
        self.cfg["x"] = self.pos().x()
        self.cfg["y"] = self.pos().y()
        self.cfg["width"] = self.width()
        self.cfg["height"] = self.height()
        save_overlay_config(self.cfg)
        self.update_window_styles()
        self._update_click_indicator()

        if self.click_through:
            self.append_log("System", "Позиция сохранена. Клики снова проходят в игру (F3)", "system")
        else:
            self.append_log("System", "Режим настройки. Перетащите окно и нажмите F3", "system")

    def _check_hotkeys(self):
        """Проверка нажатия F3 для переключения режима оверлея."""
        try:
            # 0x72 = VK_F3
            if user32.GetAsyncKeyState(0x72) & 0x0001:
                self.toggle_click_through()
        except Exception:
            pass

    def _init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(8, 8, 8, 8)
        root_layout.setSpacing(0)

        self.bg_frame = QFrame(self)
        self.bg_frame.setObjectName("bgFrame")

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 170))
        shadow.setOffset(0, 4)
        self.bg_frame.setGraphicsEffect(shadow)

        bg_layout = QVBoxLayout(self.bg_frame)
        bg_layout.setContentsMargins(16, 16, 16, 16)
        bg_layout.setSpacing(12)

        # ── Шапка ────────────────────────────────────────────────────────────
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)

        title_layout = QVBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(0)

        self.title_label = QLabel("Рыбалка")
        self.title_label.setObjectName("pageTitle")
        title_layout.addWidget(self.title_label)

        self.brand_sub = QLabel("Majestic RP")
        self.brand_sub.setObjectName("pageSub")
        title_layout.addWidget(self.brand_sub)

        header_layout.addLayout(title_layout)
        header_layout.addStretch(1)

        status_layout = QHBoxLayout()
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setSpacing(6)

        self.status_dot = QLabel(self)
        self.status_dot.setFixedSize(8, 8)
        self.status_dot.setStyleSheet(
            f"background-color: {C_SECONDARY}; border-radius: 4px;"
        )
        status_layout.addWidget(self.status_dot, 0, Qt.AlignmentFlag.AlignVCenter)

        self.badge_status = QLabel("На паузе")
        self.badge_status.setObjectName("statusText")
        status_layout.addWidget(self.badge_status, 0, Qt.AlignmentFlag.AlignVCenter)

        header_layout.addLayout(status_layout)
        bg_layout.addLayout(header_layout)

        # ── Показания улова ──────────────────────────────────────────────────
        readout = QFrame(self)
        readout.setObjectName("readout")
        readout_layout = QHBoxLayout(readout)
        readout_layout.setContentsMargins(12, 8, 12, 8)
        readout_layout.setSpacing(12)

        caught_column = QVBoxLayout()
        caught_column.setContentsMargins(0, 0, 0, 0)
        caught_column.setSpacing(2)
        caught_title = QLabel("В садке")
        caught_title.setObjectName("metricLabel")
        caught_column.addWidget(caught_title)
        self.lbl_caught_val = QLabel(self._count_html(0))
        self.lbl_caught_val.setObjectName("metricValue")
        self.lbl_caught_val.setTextFormat(Qt.TextFormat.RichText)
        caught_column.addWidget(self.lbl_caught_val)

        released_column = QVBoxLayout()
        released_column.setContentsMargins(0, 0, 0, 0)
        released_column.setSpacing(2)
        released_title = QLabel("Отпущено")
        released_title.setObjectName("metricLabel")
        released_column.addWidget(released_title)
        self.lbl_released_val = QLabel(self._count_html(0))
        self.lbl_released_val.setObjectName("metricValue")
        self.lbl_released_val.setTextFormat(Qt.TextFormat.RichText)
        released_column.addWidget(self.lbl_released_val)

        mode_column = QVBoxLayout()
        mode_column.setContentsMargins(0, 0, 0, 0)
        mode_column.setSpacing(2)
        mode_title_row = QHBoxLayout()
        mode_title_row.setContentsMargins(0, 0, 0, 0)
        mode_title_row.setSpacing(6)
        mode_title = QLabel("Режим")
        mode_title.setObjectName("metricLabel")
        mode_title_row.addWidget(mode_title, 0, Qt.AlignmentFlag.AlignVCenter)
        self.key_mode = KeyCap("F9", self)
        self.key_mode.setToolTip("Переключить режим улова (F9)")
        mode_title_row.addWidget(self.key_mode, 0, Qt.AlignmentFlag.AlignVCenter)
        mode_title_row.addStretch(1)
        mode_column.addLayout(mode_title_row)
        self.lbl_mode_val = QLabel("Забирать")
        self.lbl_mode_val.setObjectName("modeValue")
        mode_column.addWidget(self.lbl_mode_val)

        divider_1 = QFrame(self)
        divider_1.setObjectName("divider")
        divider_1.setFixedWidth(1)
        divider_1.setFixedHeight(36)

        divider_2 = QFrame(self)
        divider_2.setObjectName("divider")
        divider_2.setFixedWidth(1)
        divider_2.setFixedHeight(36)

        readout_layout.addLayout(caught_column, 4)
        readout_layout.addWidget(divider_1, 0, Qt.AlignmentFlag.AlignVCenter)
        readout_layout.addLayout(released_column, 4)
        readout_layout.addWidget(divider_2, 0, Qt.AlignmentFlag.AlignVCenter)
        readout_layout.addLayout(mode_column, 5)

        bg_layout.addWidget(readout)

        # ── Журнал ───────────────────────────────────────────────────────────
        self.log_console = QTextBrowser(self)
        self.log_console.setObjectName("logConsole")
        self.log_console.setAccessibleName("Журнал событий")
        self.log_console.setAccessibleDescription("Время, категория и сообщение события")
        self.log_console.setOpenExternalLinks(False)
        self.log_console.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.log_console.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.log_console.setPlaceholderText("События появятся после запуска")
        self.log_console.document().setDocumentMargin(0)
        self.log_console.setViewportMargins(12, 8, 4, 8)
        self._log_html = []

        palette = self.log_console.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(C_FAINT))
        self.log_console.setPalette(palette)

        bg_layout.addWidget(self.log_console, 1)

        # ── Нижняя строка ────────────────────────────────────────────────────
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, 0, 0, 0)
        footer_layout.setSpacing(12)

        self.btn_pause = ActionButton(self)
        self.btn_pause.clicked.connect(self._on_pause_clicked)
        footer_layout.addWidget(self.btn_pause, 1)

        self.click_hint = QWidget(self)
        click_layout = QHBoxLayout(self.click_hint)
        click_layout.setContentsMargins(0, 0, 0, 0)
        click_layout.setSpacing(6)

        self.click_dot = QLabel(self.click_hint)
        self.click_dot.setFixedSize(8, 8)
        self.click_dot.setStyleSheet(
            f"background-color: {C_GREEN}; border-radius: 4px;"
        )
        click_layout.addWidget(self.click_dot, 0, Qt.AlignmentFlag.AlignVCenter)

        self.lbl_click = QLabel("Сквозной клик")
        self.lbl_click.setObjectName("hintText")
        self.lbl_click.setMinimumWidth(88)
        click_layout.addWidget(self.lbl_click, 0, Qt.AlignmentFlag.AlignVCenter)

        self.key_click = KeyCap("F3", self.click_hint)
        click_layout.addWidget(self.key_click, 0, Qt.AlignmentFlag.AlignVCenter)

        self.click_hint.setMinimumWidth(136)
        footer_layout.addWidget(self.click_hint, 0, Qt.AlignmentFlag.AlignVCenter)

        bg_layout.addLayout(footer_layout)

        root_layout.addWidget(self.bg_frame)

        self.setStyleSheet(self._build_stylesheet())
        self._update_click_indicator()

    def _build_stylesheet(self):
        return f"""
            QFrame#bgFrame {{
                background-color: {C_BG};
                border: 1px solid {C_BORDER};
                border-radius: 12px;
            }}
            QFrame#readout {{
                background-color: {C_READOUT};
                border: 1px solid {C_READOUT_BORDER};
                border-radius: 8px;
            }}
            QFrame#divider {{
                background-color: {C_DIVIDER};
                border: none;
            }}
            QLabel {{
                color: {C_TEXT};
                background: transparent;
                font-family: {FONT_UI};
                font-size: 10.5px;
            }}
            QLabel#pageTitle {{
                color: {C_TEXT};
                font-family: {FONT_UI};
                font-size: 16px;
                font-weight: 600;
            }}
            QLabel#pageSub {{
                color: {C_MUTED};
                font-family: {FONT_UI};
                font-size: 10.5px;
                font-weight: 400;
            }}
            QLabel#statusText {{
                color: {C_SECONDARY};
                font-size: 11px;
                font-weight: 500;
            }}
            QLabel#metricLabel {{
                color: {C_MUTED};
                font-size: 10.5px;
                font-weight: 500;
            }}
            QLabel#metricValue {{
                color: {C_TEXT};
                background: transparent;
            }}
            QLabel#modeValue {{
                color: {C_TEXT};
                font-family: {FONT_UI};
                font-size: 14px;
                font-weight: 600;
            }}
            QLabel#hintText {{
                color: {C_MUTED};
                font-size: 10.5px;
                font-weight: 400;
            }}
            QLabel#keyCap {{
                background-color: #1b1918;
                border: 1px solid #34302d;
                border-radius: 3px;
                color: {C_KEY_TEXT};
                font-family: {FONT_UI};
                font-size: 10px;
                font-weight: 600;
                padding: 0 5px;
            }}
            QTextBrowser#logConsole {{
                background-color: {C_LOG_BG};
                border: 1px solid {C_READOUT_BORDER};
                border-radius: 8px;
                color: #d9d6d1;
                font-family: {FONT_UI};
                font-size: 10.5px;
                padding: 0;
                selection-background-color: {C_ACCENT_BTN};
                selection-color: #ffffff;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 2px 1px 2px 0;
            }}
            QScrollBar::handle:vertical {{
                background: #34302d;
                min-height: 18px;
                border-radius: 3px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: #4a4540;
            }}
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0;
            }}
            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
            QToolTip {{
                background-color: {C_SURFACE};
                color: {C_TEXT};
                border: 1px solid #34302d;
                border-radius: 6px;
                padding: 5px 8px;
                font-family: {FONT_UI};
                font-size: 10px;
            }}
        """

    @staticmethod
    def _count_html(value: int) -> str:
        return (
            f'<span style="font-family:\'Golos Text\',\'Segoe UI\'; '
            f'font-size:26px; font-weight:600; color:{C_TEXT};">{value}</span>'
            f'<span style="font-family:\'Golos Text\',\'Segoe UI\'; font-size:10.5px; color:{C_MUTED};">'
            f'&nbsp;шт.</span>'
        )

    def _update_click_indicator(self):
        if self.click_through:
            self.click_dot.setStyleSheet(
                f"background-color: {C_GREEN}; border-radius: 4px;"
            )
            self.lbl_click.setText("Сквозной клик")
            tip = "Клики проходят в игру. F3 — переместить окно"
        else:
            self.click_dot.setStyleSheet(
                f"background-color: {C_AMBER}; border-radius: 4px;"
            )
            self.lbl_click.setText("Настройка окна")
            tip = "Перетащите окно. F3 — зафиксировать позицию"

        self.click_hint.setToolTip(tip)
        self.lbl_click.setToolTip(tip)
        self.key_click.setToolTip(tip)

    def _connect_signals(self):
        bridge = get_bridge()
        bridge.sig_log.connect(self.append_log)
        bridge.sig_state_changed.connect(self.on_state_changed)
        bridge.sig_fish_updated.connect(self.on_fish_updated)
        bridge.sig_progress_updated.connect(self.on_progress_updated)

    @pyqtSlot(str, str, str)
    def append_log(self, tag: str, message: str, level: str = "info"):
        t_str = time.strftime("%H:%M:%S")

        if level == "warn":
            tag_color = C_AMBER
        elif level in ("success", "catch"):
            tag_color = C_GREEN
        elif level == "error":
            tag_color = C_RED
        else:
            tag_color = "#98928b"

        safe_tag = html.escape(tag or "System")
        safe_message = html.escape(message)

        line = f"""
        <table width="100%" cellspacing="0" cellpadding="0" style="margin:0 0 3px 0;">
            <tr>
                <td width="56" style="color:{C_FAINT}; font-family:'PT Mono'; font-size:10px; white-space:nowrap;">{t_str}</td>
                <td width="60" style="color:{tag_color}; font-weight:600; white-space:nowrap;">{safe_tag}</td>
                <td style="color:#d9d6d1;">{safe_message}</td>
            </tr>
        </table>
        """

        # Храним последние 200 записей и разом пересобираем журнал при переполнении.
        self._log_html.append(line)
        if len(self._log_html) > 200:
            self._log_html = self._log_html[-150:]
            self.log_console.setHtml("".join(self._log_html))
            self.log_console.document().setDocumentMargin(0)
        else:
            self.log_console.append(line)

        self.log_console.verticalScrollBar().setValue(
            self.log_console.verticalScrollBar().maximum()
        )

    @pyqtSlot(str, bool, bool)
    def on_state_changed(self, state: str, is_running: bool, game_active: bool):
        self.is_running = is_running
        self.game_active = game_active

        if not is_running:
            status_text = "На паузе"
            dot_color = C_SECONDARY
        elif not game_active:
            status_text = "Ждёт GTA"
            dot_color = C_AMBER
        else:
            status_text = "Работает"
            dot_color = C_GREEN

        self.badge_status.setText(status_text)
        self.status_dot.setStyleSheet(
            f"background-color: {dot_color}; border-radius: 4px;"
        )
        self.status_dot.setToolTip(status_text)
        self.btn_pause.set_running(is_running)

    @pyqtSlot(int, int, str)
    def on_fish_updated(self, caught: int, released: int, mode: str):
        self.caught_count = caught
        self.released_count = released
        self.current_mode = mode

        self.lbl_caught_val.setText(self._count_html(caught))
        self.lbl_released_val.setText(self._count_html(released))

        mode_ru = "Забирать" if mode == "take" else "Отпускать"
        self.lbl_mode_val.setText(mode_ru)

    @pyqtSlot(int, int)
    def on_progress_updated(self, current: int, max_cap: int):
        pass

    def _on_pause_clicked(self):
        bridge = get_bridge()
        bridge.sig_request_toggle_running.emit()

    def mousePressEvent(self, event):
        if not self.click_through and event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = True
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if not self.click_through and self.is_dragging and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        if self.is_dragging:
            self.is_dragging = False
            self.cfg["x"] = self.pos().x()
            self.cfg["y"] = self.pos().y()
            save_overlay_config(self.cfg)
            event.accept()

    def closeEvent(self, event):
        self.cfg["x"] = self.pos().x()
        self.cfg["y"] = self.pos().y()
        self.cfg["width"] = self.width()
        self.cfg["height"] = self.height()
        save_overlay_config(self.cfg)
        super().closeEvent(event)


def start_overlay():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    overlay = FishingOverlay()
    overlay.show()
    return app, overlay


if __name__ == "__main__":
    app, overlay = start_overlay()

    bridge = get_bridge()
    bridge.sig_log.emit("Core", "Клиент подключен к окну Majestic RP (2560×1440)", "info")
    bridge.sig_log.emit("Vision", "Калибровка зон (шкала, поплавок): [OK]", "info")
    bridge.sig_log.emit("Success", "Поклёвка. Подсечка [SPACE], задержка 34 ms", "success")
    bridge.sig_log.emit("Catch", "Поймана форель радужная, 3.8 кг", "catch")
    bridge.sig_log.emit("Safety", "Анти-AFK: микродвижение камеры на 2°", "warn")
    bridge.sig_fish_updated.emit(15, 6, "take")
    bridge.sig_state_changed.emit("STATE_CAST", True, True)

    sys.exit(app.exec())
