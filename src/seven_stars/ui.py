# -*- coding: utf-8 -*-
"""
PyQt5 图形界面桥接层
=================================
为原有的终端版游戏提供一套与 print / input / os.system('cls')
等价的线程安全界面接口，游戏逻辑在后台线程运行，通过 Qt 信号与主窗口交互。
剧情文本与对战逻辑均保持不变，仅替换了人机交互方式。

本版新增：
- 每个模块独立的配色 / 图标 / 副标题主题；
- 战斗时启用「战斗实况」面板，与「其他信息」日志并排显示；
- 顶部标题、信息栏、日志、按钮、输入框统一风格。
"""
import threading
from html import escape
from string import Template

from PyQt5.QtCore import QObject, pyqtSignal, QThread, Qt
from PyQt5.QtGui import QTextBlockFormat, QTextCursor
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTextEdit, QPushButton, QLabel, QLineEdit, QFrame, QSizePolicy,
    QMessageBox,
)
from seven_stars.basic_information import action_info


BATTLE_MARK_IDS = (11, 17, 19, 22, 26)
BATTLE_STACK_IDS = (13,)


class UI(QObject):
    """线程安全的界面桥：print / cls / header / status / input / input_text"""

    append_text = pyqtSignal(str)          # 追加一行文本到日志
    append_battle = pyqtSignal(str)        # 追加一行文本到战斗实况
    set_battle_mode = pyqtSignal(bool)     # 显示/隐藏战斗实况面板
    set_battle_signals = pyqtSignal(dict, dict)  # 更新双方印记数量
    clear_round = pyqtSignal()             # 清空当前回合的两块日志（保留面板）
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

    def battle_print(self, *args, sep=' ', end='\n'):
        """追加到战斗实况（双方的气、出招、战斗结果等）。"""
        text = sep.join(str(a) for a in args) + end
        self.append_battle.emit(text)

    def battle_enter(self):
        """进入战斗：显示战斗实况面板。"""
        self.set_battle_mode.emit(True)

    def battle_signals(self, player_signals, enemy_signals):
        """更新战斗面板中双方的印记数量。"""
        self.set_battle_signals.emit(
            dict(player_signals or {}),
            dict(enemy_signals or {}),
        )

    def battle_leave(self):
        """离开战斗：隐藏战斗实况面板。"""
        self.set_battle_mode.emit(False)

    def cls(self):
        """等价于 os.system('cls')，清空界面日志区。"""
        self.clear_screen.emit()

    def round_clear(self):
        """清空本回合之前的战斗实况和其他信息（不隐藏战斗面板）。"""
        self.clear_round.emit()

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
round_clear = ui.round_clear
header = ui.header
status = ui.status
input_text = ui.input_text
quit_game = ui.quit_game
set_on_before_close = ui.set_on_before_close
battle_print = ui.battle_print
battle_enter = ui.battle_enter
battle_leave = ui.battle_leave
battle_signals = ui.battle_signals


# =============================================================================
# 模块主题
# =============================================================================
THEMES = {
    'main': {
        'icon': '✦', 'subtitle': 'SEVEN STARS · 七星',
        'accent': '#a36a00', 'accent_light': '#bf7e00',
        'accent_dim': '#ecd8a7', 'accent_soft': '#fff8e4',
    },
    'mainline': {
        'icon': '⚔', 'subtitle': 'MAIN STORY · 主线征程',
        'accent': '#c2410c', 'accent_light': '#dd5a1e',
        'accent_dim': '#f3c7b0', 'accent_soft': '#fff2ea',
    },
    'multiplayer': {
        'icon': '♜', 'subtitle': 'MULTIPLAYER · 多人对战',
        'accent': '#1d4ed8', 'accent_light': '#2563eb',
        'accent_dim': '#b8c9f5', 'accent_soft': '#eef2ff',
    },
    'codex': {
        'icon': '▤', 'subtitle': 'CODEX · 七星图鉴',
        'accent': '#0f766e', 'accent_light': '#12938a',
        'accent_dim': '#aee3dc', 'accent_soft': '#e9fbf8',
    },
    'shop': {
        'icon': '◈', 'subtitle': 'SHOP · 丁波的杂货铺',
        'accent': '#b45309', 'accent_light': '#cf6a10',
        'accent_dim': '#f0d1aa', 'accent_soft': '#fff4e6',
    },
    'outing': {
        'icon': '◎', 'subtitle': 'LOADOUT · 出战招式',
        'accent': '#4338ca', 'accent_light': '#5548e0',
        'accent_dim': '#c8cdf5', 'accent_soft': '#eef0ff',
    },
    'skill': {
        'icon': '✧', 'subtitle': 'SKILLS · 技能修行',
        'accent': '#7c3aed', 'accent_light': '#8f5bf0',
        'accent_dim': '#ddc9f7', 'accent_soft': '#f5efff',
    },
    'dragon': {
        'icon': '❂', 'subtitle': 'DRAGON WHEEL · 神龙转盘',
        'accent': '#be123c', 'accent_light': '#d62850',
        'accent_dim': '#f3bfca', 'accent_soft': '#fff0f3',
    },
    'tutorial': {
        'icon': '✎', 'subtitle': 'TUTORIAL · 新手教程',
        'accent': '#0369a1', 'accent_light': '#087ebd',
        'accent_dim': '#b6d9ee', 'accent_soft': '#e9f6ff',
    },
    'trial': {
        'icon': '⚑', 'subtitle': 'CHALLENGE · 试炼',
        'accent': '#4d7c0f', 'accent_light': '#5e9412',
        'accent_dim': '#d2e5b1', 'accent_soft': '#f3fbe7',
    },
    'minigame': {
        'icon': '◆', 'subtitle': 'MINI GAME · 小游戏',
        'accent': '#be185d', 'accent_light': '#d42a6e',
        'accent_dim': '#f1bfd5', 'accent_soft': '#fff0f7',
    },
}


def resolve_theme(title):
    """根据标题推断所属模块。"""
    title = str(title or '').strip()
    if '图鉴' in title:
        return 'codex'
    if '多人对战' in title:
        return 'multiplayer'
    if '神龙转盘' in title:
        return 'dragon'
    if '新手教程' in title:
        return 'tutorial'
    if '小游戏' in title:
        return 'minigame'
    if '试炼' in title or '冰湖迷宫' in title:
        return 'trial'
    if any(word in title for word in ('我的招式', '出战招式', '更换出战招式', '购买新槽位', '合成')):
        return 'outing'
    if any(word in title for word in ('技能', '学习成功', '升级成功', '已学习的技能')):
        return 'skill'
    if any(word in title for word in ('商店', '碎片', '出售', '购买', '确认购买', '老虎机', '魔火残魂')):
        return 'shop'
    if any(word in title for word in ('主线', '章', '神器')) or '关' in title:
        return 'mainline'
    return 'main'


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

    WINDOW_TITLE = '✦ 七 星 · SEVEN STARS'
    BATTLE_TITLE = '⚔ 七 星 · 战斗中'

    def __init__(self, runner=None):
        super().__init__()
        self.setWindowTitle(self.WINDOW_TITLE)
        self.resize(1100, 850)
        self.setMinimumSize(920, 680)
        self._runner = runner
        self._worker = None
        self._theme_key = None
        self._battle_on = False
        self._player_signals = {}
        self._enemy_signals = {}
        self._build_ui()
        self._connect()
        self._apply_theme('main')

    # ---------------- 界面构建 ----------------
    def _build_ui(self):
        central = QWidget()
        central.setObjectName('central')
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 14, 18, 12)
        root.setSpacing(8)

        # 顶部标题卡
        header_card = QFrame()
        header_card.setObjectName('headerCard')
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(22, 12, 22, 12)
        header_layout.setSpacing(2)

        self.header_label = QLabel('✦  七 星')
        self.header_label.setObjectName('header')
        self.header_label.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(self.header_label)

        self.subtitle_label = QLabel('SEVEN STARS · 七星')
        self.subtitle_label.setObjectName('subtitle')
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(self.subtitle_label)
        root.addWidget(header_card)

        # 主题色分隔线
        accent_line = QFrame()
        accent_line.setObjectName('accentLine')
        accent_line.setFixedHeight(2)
        root.addWidget(accent_line)

        # 玩家信息胶囊
        info_row = QHBoxLayout()
        info_row.setSpacing(0)
        info_row.addStretch(1)
        self.info_label = QLabel('金币: 0    关卡进度: 第1关')
        self.info_label.setObjectName('info')
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        info_row.addWidget(self.info_label)
        info_row.addStretch(1)
        root.addLayout(info_row)

        # 中部：战斗实况在上，其他信息在下（上下两块）
        center_column = QVBoxLayout()
        center_column.setSpacing(10)
        center_column.setContentsMargins(0, 0, 0, 0)

        self.battle_panel = QFrame()
        self.battle_panel.setObjectName('battlePanel')
        self.battle_panel.setMinimumWidth(280)
        battle_layout = QVBoxLayout(self.battle_panel)
        battle_layout.setContentsMargins(12, 10, 12, 12)
        battle_layout.setSpacing(4)
        battle_header = QHBoxLayout()
        battle_header.setContentsMargins(0, 0, 0, 0)
        battle_header.setSpacing(8)
        self.battle_caption = QLabel('⚔  战斗实况 · BATTLE')
        self.battle_caption.setObjectName('battleCaption')
        battle_header.addWidget(self.battle_caption)
        battle_header.addStretch(1)
        self.signals_button = QPushButton('查看印记')
        self.signals_button.setObjectName('battleInfoButton')
        self.signals_button.setMinimumHeight(28)
        self.signals_button.setCursor(Qt.PointingHandCursor)
        self.signals_button.setToolTip('查看双方当前的印记数量')
        battle_header.addWidget(self.signals_button)
        battle_layout.addLayout(battle_header)
        self.battle_log = QTextEdit()
        self.battle_log.setReadOnly(True)
        self.battle_log.setObjectName('battleLog')
        self.battle_log.setLineWrapMode(QTextEdit.WidgetWidth)
        battle_layout.addWidget(self.battle_log, 1)
        self.battle_panel.hide()
        center_column.addWidget(self.battle_panel, 2)

        log_container = QWidget()
        log_container.setObjectName('logContainer')
        log_layout = QVBoxLayout(log_container)
        log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.setSpacing(4)
        self.log_caption = QLabel('✦  信息 · LOG')
        self.log_caption.setObjectName('logCaption')
        log_layout.addWidget(self.log_caption)
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setObjectName('log')
        self.log.setLineWrapMode(QTextEdit.WidgetWidth)
        log_layout.addWidget(self.log, 1)
        center_column.addWidget(log_container, 3)
        root.addLayout(center_column, 1)

        # 提示语
        self.prompt_label = QLabel('')
        self.prompt_label.setObjectName('prompt')
        root.addWidget(self.prompt_label)

        # 按钮区
        self.choices_widget = QWidget()
        self.choices_widget.setObjectName('choices')
        self.choices_grid = QGridLayout(self.choices_widget)
        self.choices_grid.setContentsMargins(0, 0, 0, 0)
        self.choices_grid.setSpacing(8)
        root.addWidget(self.choices_widget)

        # 文本输入行（默认隐藏）
        self.input_row = QWidget()
        row = QHBoxLayout(self.input_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.input_line = QLineEdit()
        self.input_line.setPlaceholderText('在这里输入，然后回车或点击“确定”')
        self.input_ok = QPushButton('确定')
        self.input_ok.setObjectName('okButton')
        self.input_ok.setMinimumHeight(42)
        self.input_ok.setCursor(Qt.PointingHandCursor)
        row.addWidget(self.input_line, 1)
        row.addWidget(self.input_ok)
        self.input_row.hide()
        root.addWidget(self.input_row)

        # 状态栏
        self.status_label = QLabel('● 就绪')
        self.status_label.setObjectName('statusText')
        self.statusBar().addPermanentWidget(self.status_label)
        self.statusBar().setSizeGripEnabled(False)

    def _connect(self):
        ui.append_text.connect(self._on_append)
        ui.append_battle.connect(self._on_battle_append)
        ui.set_battle_mode.connect(self._on_battle_mode)
        ui.set_battle_signals.connect(self._on_battle_signals)
        ui.clear_round.connect(self._on_round_clear)
        ui.clear_screen.connect(self._on_clear)
        ui.set_header.connect(self._on_header)
        ui.set_status.connect(self.info_label.setText)
        ui.set_choices.connect(self._on_choices)
        ui.set_prompt.connect(self._on_prompt)
        ui.set_input_visible.connect(self._on_input_visible)
        ui.quit_requested.connect(self.close)
        self.input_ok.clicked.connect(self._on_submit)
        self.input_line.returnPressed.connect(self._on_submit)
        self.signals_button.clicked.connect(self._on_show_signals)

    # ---------------- 主题 ----------------
    def _apply_theme(self, key):
        if key == self._theme_key:
            return
        self._theme_key = key
        self.setStyleSheet(STYLE_TEMPLATE.substitute(**THEMES[key]))

    # ---------------- 槽函数 ----------------
    def _on_header(self, title):
        title = str(title).strip()
        key = resolve_theme(title)
        theme = THEMES[key]
        self.header_label.setText(f'{theme["icon"]}  {title}')
        self.subtitle_label.setText(theme['subtitle'])
        self._apply_theme(key)

    def _on_append(self, text):
        self._append_to(self.log, text)

    def _on_battle_append(self, text):
        self._append_to(self.battle_log, text)

    def _append_to(self, widget, text):
        widget.append(text)
        if widget is self.battle_log:
            cursor = widget.textCursor()
            cursor.movePosition(QTextCursor.End)
            block_format = cursor.blockFormat()
            block_format.setLineHeight(140, QTextBlockFormat.ProportionalHeight)
            block_format.setBottomMargin(6)
            cursor.setBlockFormat(block_format)
        scrollbar = widget.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _on_clear(self):
        self.log.clear()
        if self._battle_on:
            self._on_battle_mode(False)

    def _on_round_clear(self):
        """新回合：两块日志都只保留本回合内容，但继续显示战斗面板。"""
        self.log.clear()
        self.battle_log.clear()

    def _on_prompt(self, text):
        text = str(text)
        self.prompt_label.setText(f'▸  {text}' if text else '')

    def _on_battle_mode(self, active):
        self._battle_on = bool(active)
        if self._battle_on:
            self.battle_log.clear()
            self._player_signals = {}
            self._enemy_signals = {}
            self.battle_panel.show()
            self.log_caption.setText('✦  其他信息 · LOG')
            self.setWindowTitle(self.BATTLE_TITLE)
        else:
            self.battle_panel.hide()
            self.log_caption.setText('✦  信息 · LOG')
            self.setWindowTitle(self.WINDOW_TITLE)

    def _on_battle_signals(self, player_signals, enemy_signals):
        self._player_signals = dict(player_signals or {})
        self._enemy_signals = dict(enemy_signals or {})

    @staticmethod
    def _mark_name(action_id):
        try:
            return action_info[action_id]['name']
        except (IndexError, KeyError, TypeError):
            return str(action_id)

    def _signal_rows(self):
        known = set(BATTLE_MARK_IDS) | set(BATTLE_STACK_IDS)
        extras = sorted(
            (set(self._player_signals) | set(self._enemy_signals)) - known
        )
        rows = []
        for action_id in (*BATTLE_MARK_IDS, *BATTLE_STACK_IDS, *extras):
            name = self._mark_name(action_id)
            if action_id in BATTLE_STACK_IDS:
                label = f'{name}层数'
            else:
                label = f'{name}印记'
            rows.append((
                label,
                int(self._player_signals.get(action_id, 0)),
                int(self._enemy_signals.get(action_id, 0)),
            ))
        return rows

    def _build_signals_box(self):
        rows = self._signal_rows()
        body = ''.join(
            f'<tr><td>{escape(label)}</td>'
            f'<td align="center"><b>{player}</b></td>'
            f'<td align="center"><b>{enemy}</b></td></tr>'
            for label, player, enemy in rows
        )
        html = (
            '<table cellspacing="0" cellpadding="5">'
            '<tr><th align="left">印记</th><th align="center">你</th>'
            '<th align="center">对手</th></tr>'
            f'{body}</table>'
        )
        box = QMessageBox(self)
        box.setWindowTitle('双方印记')
        box.setIcon(QMessageBox.Information)
        box.setTextFormat(Qt.RichText)
        box.setText(html)
        box.setStandardButtons(QMessageBox.Ok)
        return box

    def _on_show_signals(self):
        self._build_signals_box().exec_()

    def _on_choices(self, choices):
        # 清除旧按钮：先隐藏再延迟删除，避免换页瞬间残留/重叠
        while self.choices_grid.count():
            item = self.choices_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        if not choices:
            self.choices_widget.hide()
            return

        self.choices_widget.show()
        labels = [str(label) for label, _ in choices]
        max_len = max(len(label) for label in labels)
        count = len(choices)

        # 按钮较多且文字短时用 4 列；长文字自动减列
        if max_len > 14:
            columns = 1
        elif max_len > 7:
            columns = 3 if count <= 3 else 2
        elif count >= 16 and max_len <= 6:
            columns = 4
        elif count in (2, 4):
            columns = 2
        elif count <= 1:
            columns = 1
        else:
            columns = 3

        # 清掉上一屏留下的列拉伸，避免少列时按钮挤在左半边
        for col in range(6):
            self.choices_grid.setColumnStretch(col, 0)
        for col in range(columns):
            self.choices_grid.setColumnStretch(col, 1)

        secondary_words = ('退出', '离开', '返回', '取消', '跳过', '否')
        for idx, (label, value) in enumerate(choices):
            btn = QPushButton(labels[idx])
            secondary = any(word in labels[idx] for word in secondary_words)
            btn.setObjectName('choiceSecondary' if secondary else 'choice')
            btn.setMinimumHeight(42)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.clicked.connect(lambda _=False, v=value: ui.on_choice(v))
            self.choices_grid.addWidget(btn, idx // columns, idx % columns)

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
        self.status_label.setText('● 游戏进行中')
        self._worker = GameThread(self._runner)
        self._worker.finished.connect(self._on_worker_done)
        self._worker.start()

    def _on_worker_done(self):
        self.status_label.setText('● 游戏结束')

    def closeEvent(self, event):
        ui.trigger_before_close()   # 关闭前先执行回调（如自动存档）
        ui.abort()
        if self._worker is not None and self._worker.isRunning():
            self._worker.terminate()
            self._worker.wait(2000)
        event.accept()
        super().closeEvent(event)


STYLE_TEMPLATE = Template("""
* {
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 14px;
    color: #243244;
}
QMainWindow {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #f1f6fc, stop:0.55 #e6eef8, stop:1 #dfe9f5);
}
QWidget#central { background: transparent; }
QFrame#headerCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 $accent_soft, stop:0.55 #f7f9fc, stop:1 #f7f9fc);
    border: 1px solid $accent_dim;
    border-radius: 14px;
}
QLabel#header {
    color: $accent;
    font-size: 27px;
    font-weight: bold;
    letter-spacing: 4px;
    padding: 2px 0;
}
QLabel#subtitle {
    color: #73849a;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 3px;
}
QFrame#accentLine {
    border: none;
    border-radius: 1px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 transparent, stop:0.5 $accent, stop:1 transparent);
}
QLabel#info {
    color: $accent;
    background: $accent_soft;
    border: 1px solid $accent_dim;
    border-radius: 16px;
    padding: 7px 20px;
    font-size: 15px;
    font-weight: bold;
}
QLabel#logCaption {
    color: $accent;
    font-size: 12px;
    font-weight: bold;
    letter-spacing: 2px;
    padding: 2px 4px;
}
QLabel#battleCaption {
    color: #b4234a;
    font-size: 12px;
    font-weight: bold;
    letter-spacing: 2px;
    padding: 2px 4px;
}
QPushButton#battleInfoButton {
    color: #8a2545;
    background: #fff7f9;
    border: 1px solid #e8b9c4;
    border-radius: 9px;
    padding: 4px 12px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton#battleInfoButton:hover { background: #fbe8ee; }
QPushButton#battleInfoButton:pressed { background: #f4d6de; }
QFrame#battlePanel {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #fbf4f5, stop:1 #fdf8f9);
    border: 1px solid #efc9d1;
    border-radius: 12px;
}
QTextEdit#log {
    background: #f5f8fb;
    color: #243244;
    border: 1px solid #d8e2ef;
    border-left: 3px solid $accent;
    border-radius: 10px;
    padding: 14px 16px;
    font-size: 15px;
    selection-background-color: $accent_dim;
    selection-color: #223247;
}
QTextEdit#battleLog {
    background: #faf5f6;
    color: #1f1f1f;
    border: 1px solid #efd2d9;
    border-left: 3px solid #d94a6a;
    border-radius: 10px;
    padding: 12px 14px;
    font-size: 18px;
    selection-background-color: #f6d7de;
    selection-color: #1f1f1f;
}
QLabel#prompt {
    color: #27384c;
    font-size: 15px;
    font-weight: bold;
    padding: 3px 4px;
}
QPushButton#choice {
    color: #26364a;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #f8fafc, stop:1 #eff4fa);
    border: 1px solid #d6e0ed;
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 14px;
    font-weight: bold;
}
QPushButton#choice:hover {
    color: #1b2738;
    background: $accent_soft;
    border: 1px solid $accent;
}
QPushButton#choice:pressed { background: #eaf1f9; }
QPushButton#choiceSecondary {
    color: #6c7c92;
    background: #edf2f8;
    border: 1px solid #dde5ef;
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 14px;
}
QPushButton#choiceSecondary:hover {
    color: #34455a;
    border: 1px solid #b9c6d8;
    background: #e7eef7;
}
QPushButton#choiceSecondary:pressed { background: #dfe7f1; }
QLineEdit {
    background: #f7f9fc;
    color: #243244;
    border: 1px solid #d6e0ed;
    border-radius: 10px;
    padding: 9px 12px;
    selection-background-color: $accent_dim;
}
QLineEdit:focus { border: 1px solid $accent; }
QPushButton#okButton {
    color: #ffffff;
    background: $accent;
    border: 1px solid $accent;
    border-radius: 10px;
    padding: 9px 22px;
    font-weight: bold;
}
QPushButton#okButton:hover {
    background: $accent_light;
    border-color: $accent_light;
}
QPushButton#okButton:pressed { background: #334155; border-color: #334155; }
QStatusBar {
    color: #6f8097;
    background: #e9f0f8;
    border-top: 1px solid #d8e2ef;
}
QStatusBar::item { border: none; }
QLabel#statusText {
    color: #6f8097;
    font-size: 12px;
    padding: 0 6px;
}
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 4px 2px;
}
QScrollBar::handle:vertical {
    background: #c5d0df;
    min-height: 28px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover { background: $accent; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal {
    background: transparent;
    height: 8px;
    margin: 2px 4px;
}
QScrollBar::handle:horizontal {
    background: #c5d0df;
    min-width: 28px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover { background: $accent; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
QToolTip {
    color: #243244;
    background: #f7f9fc;
    border: 1px solid $accent_dim;
    padding: 4px;
}
""")
