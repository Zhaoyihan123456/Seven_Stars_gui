# -*- coding: utf-8 -*-
"""界面回归：模块主题、战斗双栏路由、回合清屏、新手教程标准战斗（无需 pytest）。

运行：python tests/test_ui.py
"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from PyQt5.QtCore import qInstallMessageHandler  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

# 离屏渲染没有字体目录时 Qt 会反复警告，这里静默掉
qInstallMessageHandler(lambda *args: None)

from seven_stars import ui  # noqa: E402
from seven_stars.Env import Seven_Stars_Env  # noqa: E402
from seven_stars.level_config.level import Level  # noqa: E402
from seven_stars.player.model import Player  # noqa: E402
from seven_stars.player.state import PlayerState  # noqa: E402
from seven_stars.ui import GameWindow, STYLE_TEMPLATE, THEMES, resolve_theme  # noqa: E402


def test_theme_mapping():
    expected = {
        '主界面': 'main',
        '主线': 'mainline',
        '第 3 关': 'mainline',
        '第一章章末剧情': 'mainline',
        '图鉴 · 招式': 'codex',
        '商店': 'shop',
        '我的碎片': 'shop',
        '出售碎片': 'shop',
        '出战招式': 'outing',
        '我的招式': 'outing',
        '合成天马': 'outing',
        '技能': 'skill',
        '技能学习': 'skill',
        '学习成功': 'skill',
        '神龙转盘': 'dragon',
        '新手教程': 'tutorial',
        '试炼': 'trial',
        '冰湖迷宫': 'trial',
        '小游戏': 'minigame',
        '多人对战': 'multiplayer',
    }
    for title, key in expected.items():
        assert resolve_theme(title) == key, (title, resolve_theme(title), key)

    for key, theme in THEMES.items():
        assert {'icon', 'subtitle', 'accent', 'accent_light', 'accent_dim', 'accent_soft'} <= set(theme)
        STYLE_TEMPLATE.substitute(**theme)


def test_battle_panel_and_theme(app):
    window = GameWindow()
    window.show()
    window._on_header('第 3 关')
    assert window._theme_key == 'mainline'
    assert '第 3 关' in window.header_label.text()
    ui.print('OLD INFO')

    inputs = [1, 2]  # 第 1 回合小防，第 2 回合光波
    snapshots = []

    def fake_input(choices, prompt=''):
        snapshots.append({
            'panel': window.battle_panel.isVisible(),
            'caption': window.log_caption.text(),
            'battle': window.battle_log.toPlainText(),
            'log': window.log.toPlainText(),
        })
        return inputs.pop(0)

    class Agent:
        def take_action(self, *args):
            return 1, None  # 小防

    original_input = ui.input
    original_reset = Seven_Stars_Env.reset

    def boosted_reset(env):
        s1, s2, f1, f2 = original_reset(env)
        env.s2 = 10  # 否则对手用光波会先把自己耗死
        return env.s1, env.s2, env.signal1, env.signal2

    ui.input = fake_input
    Seven_Stars_Env.reset = boosted_reset
    try:
        result = Level(Player(PlayerState()), [], lambda: None).fight(Agent(), p=0)
    finally:
        ui.input = original_input
        Seven_Stars_Env.reset = original_reset
    app.processEvents()

    assert result is False
    assert len(snapshots) == 2
    assert snapshots[0]['panel'] is True, '战斗时战斗实况面板应该显示'
    assert '其他信息' in snapshots[0]['caption']
    assert '战斗开始' in snapshots[0]['battle']
    assert '你的气: 0' in snapshots[0]['battle']
    assert 'OLD INFO' in snapshots[0]['log']
    # 第 1 回合输入后清屏：进入第 2 回合时只保留第 1 回合的出招，OLD INFO 也不在了
    assert snapshots[1]['panel'] is True
    assert '你使用: 小防' in snapshots[1]['battle']
    assert '战斗开始' not in snapshots[1]['battle']
    assert '你的气: 0' in snapshots[1]['battle']
    assert 'OLD INFO' not in snapshots[1]['log']

    # 第 2 回合输入后再次清屏：最终只留下本回合的出招和结果
    battle_text = window.battle_log.toPlainText()
    assert '你使用: 小防' not in battle_text
    assert '你的气' not in battle_text
    assert '你使用: 光波' in battle_text
    assert '战斗失败' in battle_text
    assert '#a36a00' in window.battle_log.toHtml(), '出招/气应使用金色'
    assert 'font-weight' in window.battle_log.toHtml(), '出招/气应加粗'
    assert 'font-size: 18px' in window.styleSheet(), '战斗实况字体应调大'
    assert window.battle_panel.isVisible() is True, '战斗结果应保留到下一次清屏'
    assert '其他信息' in window.log_caption.text()
    assert '你爆气了' in window.log.toPlainText()
    assert 'OLD INFO' not in window.log.toPlainText()

    ui.cls()
    app.processEvents()
    assert window.battle_panel.isVisible() is False, '清屏后战斗面板应收起'
    assert '信息' in window.log_caption.text()

    window._on_choices([('七星', 0), ('离开', 'Q')])
    names = []
    for index in range(window.choices_grid.count()):
        widget = window.choices_grid.itemAt(index).widget()
        if widget is not None:
            names.append(widget.objectName())
    assert names == ['choice', 'choiceSecondary']
    window.close()


def test_battle_signals_button_and_dialog(app):
    window = GameWindow()
    window.show()
    window._on_battle_mode(True)
    assert window.signals_button.text() == '查看印记'
    assert window.signals_button.objectName() == 'battleInfoButton'

    ui.battle_signals({11: 3, 13: 2}, {17: 1, 19: 4})
    app.processEvents()
    assert window._player_signals == {11: 3, 13: 2}
    assert window._enemy_signals == {17: 1, 19: 4}

    rows = {label: (player, enemy) for label, player, enemy in window._signal_rows()}
    assert rows['羊角印记'] == (3, 0)
    assert rows['三角印记'] == (0, 1)
    assert rows['青龙印记'] == (0, 4)
    assert rows['剁层数'] == (2, 0)

    box = window._build_signals_box()
    text = box.text()
    assert '羊角印记' in text
    assert '三角印记' in text
    assert '剁层数' in text
    assert '对手' in text
    box.close()
    box.deleteLater()

    opened = []

    class DummyBox:
        def exec_(self):
            opened.append(True)

    original = window._build_signals_box
    window._build_signals_box = lambda: DummyBox()
    window.signals_button.click()
    assert opened
    window._build_signals_box = original
    window.close()


def test_level_publishes_signal_marks(app):
    calls = []
    original_signals = ui.battle_signals
    original_input = ui.input
    ui.battle_signals = lambda player, enemy: calls.append((dict(player), dict(enemy)))
    inputs = [1, 2]  # 小防，然后 0 气光波结束战斗
    ui.input = lambda choices, prompt='': inputs.pop(0)

    class Agent:
        def take_action(self, *args):
            return 17, None  # 三角，会获得三角印记

    try:
        Level(Player(PlayerState()), [], lambda: None).fight(Agent(), p=0)
    finally:
        ui.battle_signals = original_signals
        ui.input = original_input
    app.processEvents()

    assert inputs == []
    assert calls and calls[0] == ({}, {})
    assert any(enemy.get(17) == 1 for _, enemy in calls)


def test_tutorial_uses_standard_battle(app):
    from seven_stars import main

    logs = []
    original_print = ui.print
    original_input = ui.input
    original_cls = ui.cls
    original_header = ui.header
    original_sleep = time.sleep

    ui.print = lambda *args, **kwargs: logs.append(' '.join(str(a) for a in args))
    ui.input = lambda choices, prompt='': 2  # 光波：0 气直接爆气，战斗结束
    ui.cls = lambda: None
    ui.header = lambda title: None
    time.sleep = lambda seconds: None
    try:
        main.Beginner_Tutorial()
    finally:
        ui.print = original_print
        ui.input = original_input
        ui.cls = original_cls
        ui.header = original_header
        time.sleep = original_sleep
    app.processEvents()

    source = main.Beginner_Tutorial.__code__.co_names
    assert 'try_with_agent' not in source
    assert 'Level' in source
    assert 'policy' in source or 'policy0' in str(main.Beginner_Tutorial.__code__.co_names)


def main():
    app = QApplication.instance() or QApplication([])
    for test in (test_theme_mapping,):
        test()
    test_battle_panel_and_theme(app)
    test_battle_signals_button_and_dialog(app)
    test_level_publishes_signal_marks(app)
    test_tutorial_uses_standard_battle(app)
    print('UI TESTS OK: 主题 / 战斗双栏 / 回合清屏 / 印记弹窗 / 新手教程标准战斗')
    return 0


if __name__ == '__main__':
    sys.exit(main())
