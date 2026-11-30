# -*- coding: utf-8 -*-
"""
PyQt5 图形界面桥接层
=================================
为原有的终端版游戏提供一套与 print / input / os.system('cls')
等价的线程安全界面接口，游戏逻辑在后台线程运行，通过 Qt 信号与主窗口交互。
剧情文本与对战逻辑均保持不变，仅替换了人机交互方式。
"""
import threading

from PyQt5.QtCore import QObject, pyqtSignal, QThread, Qt
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTextEdit, QPushButton, QLabel, QLineEdit,
)


class UI(QObject):
    """线程安全的界面桥：print / cls / header / status / input / input_text"""

    append_text = pyqtSignal(str)          # 追加一行文本到日志
    clear_screen = pyqtSignal()            # 清空日志（对应 os.system('cls')）
    set_header = pyqtSignal(str)           # 顶部标题
    set_status = pyqtSignal(str)           # 状态栏文本
    set_choices = pyqtSignal(list)         # 显示一组按钮 [(label, value), ...]
    set_prompt = pyqtSignal(str)           # 按钮上方提示语
    set_input_visible = pyqtSignal(bool)   # 显示/隐藏文本输入行
    quit_requested = pyqtSignal()          # 请求退出游戏（关闭窗口）

    def __init__(self):
        super().__init__()
        self._mutex = threading.Lock()
        self._choice_event = threading.Event()
        self._text_event = threading.Event()
        self._choice_result = None
        self._text_result = None
        self._abort = threading.Event()
        self._on_before_close = None

    # ------------------ 供游戏逻辑（工作线程）调用 ------------------
    def print(self, *args, sep=' ', end='\n'):
        """等价于 print(...)，把内容追加到界面日志区。"""
        text = sep.join(str(a) for a in args) + end
        self.append_text.emit(text)

    def cls(self):
        """等价于 os.system('cls')，清空界面日志区。"""
        self.clear_screen.emit()

    def header(self, title):
        """更新窗口顶部标题。"""
        self.set_header.emit(str(title))

    def status(self, text):
        """更新底部状态栏。"""
        self.set_status.emit(str(text))

    def input(self, choices, prompt=''):
        """
        等价于 input()，但通过按钮选择。
        choices: [(标签, 返回值), ...]
        阻塞当前工作线程，直到用户点击某个按钮，返回对应 value。
        """
        with self._mutex:
            self._choice_result = None
        self._choice_event.clear()
        self.set_prompt.emit(prompt)
        self.set_choices.emit([(str(label), value) for label, value in choices])
        while not self._choice_event.wait(0.1):
            if self._abort.is_set():
                return None
        with self._mutex:
            return self._choice_result

    def input_text(self, prompt=''):
        """
        等价于 input(prompt)，通过文本输入框输入。
        阻塞当前工作线程，直到用户提交，返回字符串。
        """
        with self._mutex:
            self._text_result = None
        self._text_event.clear()
        self.set_prompt.emit(prompt)
        self.set_input_visible.emit(True)
        while not self._text_event.wait(0.1):
            if self._abort.is_set():
                return ''
        with self._mutex:
            return self._text_result

    # ------------------ 供主窗口（主线程）调用 ------------------
    def on_choice(self, value):
        """按钮被点击时由主窗口调用，解除 input() 阻塞。"""
        with self._mutex:
            self._choice_result = value
        self._choice_event.set()

    def on_text(self, text):
        """文本输入提交时由主窗口调用，解除 input_text() 阻塞。"""
        with self._mutex:
            self._text_result = text
        self._text_event.set()
        self.set_input_visible.emit(False)

    def abort(self):
        """窗口关闭时解除一切阻塞。"""
        self._abort.set()
        self._choice_event.set()
        self._text_event.set()

    def quit_game(self):
        """请求退出游戏：关闭主窗口，结束整个程序。"""
        self.quit_requested.emit()

    def set_on_before_close(self, callback):
        """注册窗口关闭前回调（例如自动存档），在主线程中调用。"""
        self._on_before_close = callback

    def trigger_before_close(self):
        """窗口关闭前由主窗口调用，执行已注册的回调。"""
        if self._on_before_close is not None:
            self._on_before_close()


# 全局单例，游戏模块直接 import ui 使用
ui = UI()

# 模块级快捷接口：游戏模块 `import ui` 后可直接调用 ui.print / ui.input /
# ui.cls / ui.header / ui.status / ui.input_text（等价于终端 print/input 等）
print = ui.print
input = ui.input
cls = ui.cls
header = ui.header
status = ui.status
input_text = ui.input_text
quit_game = ui.quit_game
set_on_before_close = ui.set_on_before_close


class GameThread(QThread):
    """在后台线程中运行游戏流程，避免阻塞界面。"""

    def __init__(self, target, *args, parent=None):
        super().__init__(parent)
        self._target = target
        self._args = args

    def run(self):
        try:
            self._target(*self._args)
        except Exception as e:  # 便于排错
            ui.print(f'\n[内部错误] {type(e).__name__}: {e}')
        finally:
            pass


class GameWindow(QMainWindow):
    """游戏主窗口。"""

    def __init__(self, runner=None):
        super().__init__()
        self.setWindowTitle('✦ 七 星 ✦')
        self.resize(960, 700)
        self._runner = runner
        self._worker = None
        self._build_ui()
        self._connect()

    # ---------------- 界面构建 ----------------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 10)
        root.setSpacing(10)

        # 顶部标题（居中置顶）
        self.header_label = QLabel('✦ 七 星 ✦')
        self.header_label.setObjectName('header')
        self.header_label.setAlignment(Qt.AlignCenter)
        root.addWidget(self.header_label)

        # 玩家信息栏（金币 / 关卡进度，常驻显眼显示）
        self.info_label = QLabel('金币: 0    关卡进度: 第1关')
        self.info_label.setObjectName('info')
        self.info_label.setAlignment(Qt.AlignCenter)
        root.addWidget(self.info_label)

        # 日志区
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setObjectName('log')
        self.log.setLineWrapMode(QTextEdit.WidgetWidth)
        root.addWidget(self.log, 1)

        # 提示语
        self.prompt_label = QLabel('')
        self.prompt_label.setObjectName('prompt')
        root.addWidget(self.prompt_label)

        # 按钮区
        self.choices_widget = QWidget()
        self.choices_grid = QGridLayout(self.choices_widget)
        self.choices_grid.setContentsMargins(0, 0, 0, 0)
        self.choices_grid.setSpacing(8)
        root.addWidget(self.choices_widget)

        # 文本输入行（默认隐藏）
        self.input_row = QWidget()
        row = QHBoxLayout(self.input_row)
        row.setContentsMargins(0, 0, 0, 0)
        self.input_line = QLineEdit()
        self.input_line.setPlaceholderText('在这里输入，然后回车或点击“确定”')
        self.input_ok = QPushButton('确定')
        row.addWidget(self.input_line, 1)
        row.addWidget(self.input_ok)
        self.input_row.hide()
        root.addWidget(self.input_row)

        # 状态栏
        self.status_label = QLabel('')
        self.statusBar().addPermanentWidget(self.status_label)

        self.setStyleSheet(STYLE)

    def _connect(self):
        ui.append_text.connect(self._on_append)
        ui.clear_screen.connect(self._on_clear)
        ui.set_header.connect(self.header_label.setText)
        ui.set_status.connect(self.info_label.setText)
        ui.set_status.connect(self.status_label.setText)
        ui.set_choices.connect(self._on_choices)
        ui.set_prompt.connect(self.prompt_label.setText)
        ui.set_input_visible.connect(self._on_input_visible)
        ui.quit_requested.connect(self.close)
        self.input_ok.clicked.connect(self._on_submit)
        self.input_line.returnPressed.connect(self._on_submit)

    # ---------------- 槽函数 ----------------
    def _on_append(self, text):
        self.log.append(text)
        sb = self.log.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_clear(self):
        self.log.clear()

    def _on_choices(self, choices):
        # 清除旧按钮
        while self.choices_grid.count():
            item = self.choices_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        # 每行最多 3 列
        for idx, (label, value) in enumerate(choices):
            btn = QPushButton(label)
            btn.setObjectName('choice')
            btn.setMinimumHeight(42)
            btn.clicked.connect(lambda _=False, v=value: ui.on_choice(v))
            self.choices_grid.addWidget(btn, idx // 3, idx % 3)
        self.choices_widget.show()

    def _on_input_visible(self, visible):
        if visible:
            self.choices_widget.hide()
            self.input_row.show()
            self.input_line.setFocus()
        else:
            self.input_row.hide()
            self.choices_widget.show()
            self.input_line.clear()

    def _on_submit(self):
        text = self.input_line.text()
        ui.on_text(text)

    # ---------------- 启动 ----------------
    def start_game(self):
        if self._runner is None:
            return
        self._worker = GameThread(self._runner)
        self._worker.finished.connect(self._on_worker_done)
        self._worker.start()

    def _on_worker_done(self):
        self.status_label.setText('游戏结束')

    def closeEvent(self, event):
        ui.trigger_before_close()   # 关闭前先执行回调（如自动存档）
        ui.abort()
        if self._worker is not None and self._worker.isRunning():
            self._worker.terminate()
            self._worker.wait(2000)
        event.accept()
        super().closeEvent(event)


STYLE = """
* { font-family: "Microsoft YaHei", "Microsoft YaHei UI", sans-serif; font-size: 14px; }
QMainWindow { background: #14181f; }
QLabel#header {
    color: #f5c842; font-size: 26px; font-weight: bold;
    padding: 6px 0; letter-spacing: 4px;
}
QLabel#info {
    color: #f5c842; font-size: 16px; font-weight: bold;
    background: #1c2430; border: 1px solid #2c3440; border-radius: 8px;
    padding: 6px 0;
}
QLabel#prompt { color: #aeb9c9; font-size: 15px; padding: 2px 0; }
QTextEdit#log {
    background: #0d1117; color: #d8dee9;
    border: 1px solid #2c3440; border-radius: 8px;
    padding: 12px; font-size: 15px;
}
QPushButton#choice {
    background: #212a38; color: #e6edf3;
    border: 1px solid #39465a; border-radius: 8px;
    padding: 6px 14px; font-size: 15px;
}
QPushButton#choice:hover { background: #2c3a4d; border-color: #5b7aa8; }
QPushButton#choice:pressed { background: #1a2230; }
QLineEdit {
    background: #0d1117; color: #e6edf3;
    border: 1px solid #39465a; border-radius: 8px; padding: 8px;
}
QPushButton { background: #2f3b4d; color: #e6edf3; border-radius: 8px; padding: 8px 16px; }
QPushButton:hover { background: #3a4a60; }
QStatusBar { color: #9fb0c3; background: #10141b; }
"""
