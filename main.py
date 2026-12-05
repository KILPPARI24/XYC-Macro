import ctypes
import sys
import time
from ctypes import wintypes

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QKeySequence, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)


BACKGROUND = "#090909"
PANEL = "#171717"
CARD = "#252525"
CARD_HIGHLIGHT = "#303030"
BORDER = "#555555"
TEXT = "#f2f2f2"
MUTED = "#a5a5a5"
DIM = "#707070"
DELAY_MAX_MS = 100
MOUSE_FLAGS = {
    "Left": (0x0002, 0x0004),
    "Right": (0x0008, 0x0010),
    "Middle": (0x0020, 0x0040),
}

APP_STYLE = """
QWidget {
    color: #f2f2f2;
    font-family: "Segoe UI";
    font-size: 10px;
}
QWidget#appRoot {
    background: transparent;
}
QFrame#surface {
    background: rgba(23, 23, 23, 185);
    border: 1px solid rgba(220, 220, 220, 105);
    border-radius: 28px;
}
QFrame#settingCard, QFrame#delayCard {
    background: rgba(64, 64, 64, 112);
    border: 1px solid rgba(220, 220, 220, 90);
    border-radius: 16px;
}
QFrame#settingCard:hover {
    border-color: rgba(245, 245, 245, 155);
}
QLabel#badge {
    color: #f2f2f2;
    background: rgba(90, 90, 90, 145);
    border-radius: 16px;
    font-size: 9px;
    font-weight: 700;
}
QLabel#cardTitle, QLabel#delayTitle {
    color: #a5a5a5;
    font-size: 8px;
    font-weight: 700;
}
QLabel#cardValue {
    color: #f2f2f2;
    font-size: 16px;
}
QLabel#cardAction {
    color: #707070;
    font-size: 7px;
    font-weight: 700;
}
QLabel#delayValue {
    color: #f2f2f2;
    font-size: 9px;
    font-weight: 700;
}
QPushButton#windowButton {
    background: rgba(64, 64, 64, 115);
    border: 1px solid rgba(220, 220, 220, 100);
    border-radius: 9px;
    padding: 0;
}
QPushButton#windowButton:hover {
    background: rgba(112, 112, 112, 165);
    border-color: rgba(245, 245, 245, 180);
}
QPushButton#actionButton {
    color: #171717;
    background: rgba(226, 226, 226, 210);
    border: 1px solid rgba(255, 255, 255, 225);
    border-radius: 14px;
    font-size: 10px;
    font-weight: 700;
}
QPushButton#actionButton:hover {
    background: rgba(255, 255, 255, 235);
}
QSlider::groove:horizontal {
    height: 4px;
    background: rgba(150, 150, 150, 120);
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: rgba(245, 245, 245, 210);
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -6px 0;
    background: #f2f2f2;
    border: 1px solid #ffffff;
    border-radius: 7px;
}
QSlider::handle:horizontal:hover {
    background: #ffffff;
}
QMenu {
    color: #f2f2f2;
    background: rgba(37, 37, 37, 230);
    border: 1px solid rgba(220, 220, 220, 110);
    padding: 4px;
}
QMenu::item {
    padding: 7px 22px;
    border-radius: 5px;
}
QMenu::item:selected {
    background: rgba(112, 112, 112, 170);
}
"""


class SettingCard(QFrame):
    clicked = pyqtSignal()

    def __init__(self, badge, title, value, action, parent=None):
        super().__init__(parent)
        self.setObjectName("settingCard")
        self.setMinimumHeight(116)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(title)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 10)
        layout.setSpacing(7)

        header = QHBoxLayout()
        header.setSpacing(10)
        badge_label = QLabel(badge)
        badge_label.setObjectName("badge")
        badge_label.setAlignment(Qt.AlignCenter)
        badge_label.setFixedSize(32, 32)
        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")
        header.addWidget(badge_label)
        header.addWidget(title_label)
        header.addStretch(1)
        layout.addLayout(header)

        self.value_label = QLabel(value)
        self.value_label.setObjectName("cardValue")
        self.value_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(self.value_label)

        action_label = QLabel(action)
        action_label.setObjectName("cardAction")
        action_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(action_label)

        for label in (badge_label, title_label, action_label):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)

    def set_value(self, value):
        self.value_label.setText(value)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)


def make_icon(kind):
    pixmap = QPixmap(18, 18)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(TEXT), 2, Qt.SolidLine, Qt.RoundCap))
    if kind == "minimize":
        painter.drawLine(4, 9, 14, 9)
    else:
        painter.drawLine(5, 5, 13, 13)
        painter.drawLine(5, 13, 13, 5)
    painter.end()
    return QIcon(pixmap)


class DragHandle(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.drag_offset = None
        self.setMinimumHeight(32)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.SizeAllCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_offset = event.globalPos() - self.window.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.window.move(event.globalPos() - self.drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.drag_offset = None
        super().mouseReleaseEvent(event)


class HoldClickWindow(QWidget):
    def __init__(self):
        super().__init__()
        if sys.platform != "win32":
            raise OSError("This macro currently supports Windows only.")

        self.user32 = ctypes.windll.user32
        self.user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        self.user32.GetAsyncKeyState.restype = ctypes.c_short
        self.user32.mouse_event.argtypes = [
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.c_size_t,
        ]
        self.user32.mouse_event.restype = None

        self.enabled = True
        self.mouse_held = False
        self.closed = False
        self.trigger_vk = 0x46
        self.trigger_name = "F"
        self.awaiting_key = False
        self.mouse_button = "Left"
        self.press_delay_ms = 0
        self.trigger_started_at = None

        self.setObjectName("appRoot")
        self.setWindowTitle("Hold Click")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(500, 520)
        self.resize(560, 540)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet(APP_STYLE)
        self.build_ui()

        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(10)
        self.poll_timer.timeout.connect(self.poll_keys)
        self.poll_timer.start()

    def build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)

        self.surface = QFrame()
        self.surface.setObjectName("surface")
        outer.addWidget(self.surface)

        panel = QVBoxLayout(self.surface)
        panel.setContentsMargins(20, 14, 20, 18)
        panel.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel("XYC Macro")
        title.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: 600;")
        header.addWidget(title)
        header.addWidget(DragHandle(self), 1)
        minimize = QPushButton()
        minimize.setObjectName("windowButton")
        minimize.setIcon(make_icon("minimize"))
        minimize.setIconSize(minimize.iconSize())
        minimize.setFixedSize(36, 32)
        minimize.setToolTip("Minimize")
        minimize.setAccessibleName("Minimize window")
        minimize.clicked.connect(self.showMinimized)
        close = QPushButton()
        close.setObjectName("windowButton")
        close.setIcon(make_icon("close"))
        close.setFixedSize(32, 32)
        close.setToolTip("Close")
        close.setAccessibleName("Close window")
        close.clicked.connect(self.close)
        header.addWidget(minimize)
        header.addWidget(close)
        panel.addLayout(header)

        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.trigger_card = SettingCard("KEY", "TRIGGER KEY", "F key", "CLICK TO REBIND")
        self.trigger_card.clicked.connect(self.begin_rebind)
        self.output_card = SettingCard("◉", "OUTPUT", "Left mouse", "CLICK TO CHOOSE")
        self.output_card.clicked.connect(self.choose_output)
        cards.addWidget(self.trigger_card)
        cards.addWidget(self.output_card)
        panel.addLayout(cards)

        delay_card = QFrame()
        delay_card.setObjectName("delayCard")
        delay_layout = QVBoxLayout(delay_card)
        delay_layout.setContentsMargins(18, 12, 18, 12)
        delay_layout.setSpacing(10)
        delay_header = QHBoxLayout()
        delay_title = QLabel("PRESS DELAY")
        delay_title.setObjectName("delayTitle")
        self.delay_value = QLabel("0 ms")
        self.delay_value.setObjectName("delayValue")
        delay_header.addWidget(delay_title)
        delay_header.addStretch(1)
        delay_header.addWidget(self.delay_value)
        delay_layout.addLayout(delay_header)

        self.delay_slider = QSlider(Qt.Horizontal)
        self.delay_slider.setRange(0, DELAY_MAX_MS)
        self.delay_slider.setSingleStep(1)
        self.delay_slider.setPageStep(1)
        self.delay_slider.setValue(self.press_delay_ms)
        self.delay_slider.setAccessibleName("Press delay in milliseconds")
        self.delay_slider.valueChanged.connect(self.set_delay)
        delay_layout.addWidget(self.delay_slider)
        panel.addWidget(delay_card)

        self.action_button = QPushButton("PAUSE MACRO")
        self.action_button.setObjectName("actionButton")
        self.action_button.setMinimumHeight(56)
        self.action_button.clicked.connect(self.toggle_macro)
        panel.addWidget(self.action_button)

        self.help_label = QLabel(self.help_message())
        self.help_label.setAlignment(Qt.AlignCenter)
        self.help_label.setStyleSheet(f"color: {DIM}; font-size: 9px;")
        panel.addWidget(self.help_label)
        panel.addStretch(1)

        footer = QLabel("LOCAL ONLY   ·   NO CLICKING WHILE PAUSED")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("color: #777777; font-size: 8px; font-weight: 700;")
        panel.addWidget(footer)

    def begin_rebind(self):
        self.awaiting_key = True
        self.trigger_started_at = None
        self.set_mouse(False)
        self.trigger_card.set_value("PRESS A KEY")
        self.help_label.setText("Press a key to set the trigger. Escape cancels.")
        self.setFocus(Qt.MouseFocusReason)

    def keyPressEvent(self, event):
        if not self.awaiting_key:
            super().keyPressEvent(event)
            return
        if event.key() == Qt.Key_Escape:
            self.awaiting_key = False
            self.trigger_card.set_value(f"{self.trigger_name} key")
            self.help_label.setText(self.help_message())
            event.accept()
            return
        if event.key() in {
            Qt.Key_Shift,
            Qt.Key_Control,
            Qt.Key_Alt,
            Qt.Key_Meta,
            Qt.Key_CapsLock,
            Qt.Key_NumLock,
            Qt.Key_ScrollLock,
        }:
            event.accept()
            return

        virtual_key = event.nativeVirtualKey()
        if not virtual_key:
            event.accept()
            return
        self.trigger_vk = int(virtual_key)
        key_name = QKeySequence(event.key()).toString()
        self.trigger_name = self.format_key_name(key_name or event.text())
        self.awaiting_key = False
        self.trigger_card.set_value(f"{self.trigger_name} key")
        self.help_label.setText(self.help_message())
        event.accept()

    @staticmethod
    def format_key_name(key_name):
        names = {
            " ": "SPACE",
            "Space": "SPACE",
            "Return": "ENTER",
            "Backspace": "BACKSPACE",
            "PageUp": "PAGE UP",
            "PageDown": "PAGE DOWN",
        }
        return names.get(key_name, key_name.upper())

    def choose_output(self):
        menu = QMenu(self)
        for button in MOUSE_FLAGS:
            action = menu.addAction(f"{button} mouse button")
            action.triggered.connect(lambda _checked=False, selected=button: self.set_output(selected))
        menu.exec_(self.output_card.mapToGlobal(self.output_card.rect().bottomLeft()))

    def set_output(self, button):
        self.set_mouse(False)
        self.mouse_button = button
        self.output_card.set_value(f"{button} mouse")

    def set_delay(self, value):
        self.press_delay_ms = int(value)
        self.delay_value.setText(f"{self.press_delay_ms} ms")

    def toggle_macro(self):
        self.enabled = not self.enabled
        if not self.enabled:
            self.trigger_started_at = None
            self.set_mouse(False)
        self.action_button.setText("PAUSE MACRO" if self.enabled else "RESUME MACRO")

    def set_mouse(self, pressed):
        if pressed == self.mouse_held:
            return
        down_flag, up_flag = MOUSE_FLAGS[self.mouse_button]
        self.user32.mouse_event(down_flag if pressed else up_flag, 0, 0, 0, 0)
        self.mouse_held = pressed

    def poll_keys(self):
        if self.closed:
            return
        try:
            key_down = bool(self.user32.GetAsyncKeyState(self.trigger_vk) & 0x8000)
            trigger_active = self.enabled and not self.awaiting_key and key_down
            if not trigger_active:
                self.trigger_started_at = None
                self.set_mouse(False)
            elif not self.mouse_held:
                now = time.monotonic()
                if self.trigger_started_at is None:
                    self.trigger_started_at = now
                if (now - self.trigger_started_at) * 1000 >= self.press_delay_ms:
                    self.set_mouse(True)
        except Exception:
            self.enabled = False
            self.trigger_started_at = None
            try:
                self.set_mouse(False)
            except Exception:
                self.mouse_held = False
            self.action_button.setText("RESUME MACRO")
        
    def help_message(self):
        if self.awaiting_key:
            return "Press a key to set the trigger. Escape cancels."
        return f"Hold {self.trigger_name} anywhere. Release to let go."

    def closeEvent(self, event):
        self.closed = True
        self.poll_timer.stop()
        try:
            self.set_mouse(False)
        except Exception:
            pass
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    try:
        window = HoldClickWindow()
    except OSError as error:
        QMessageBox.critical(None, "Hold Click", str(error))
        return 1
    window.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
