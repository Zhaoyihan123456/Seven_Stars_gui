# -*- coding: utf-8 -*-
"""多人对战调试模式的界面流程回归（无需 pytest）。

运行：python tests/test_multiplayer.py
"""
import os
import sys
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from seven_stars import main as game_main  # noqa: E402
from seven_stars import ui  # noqa: E402
from seven_stars import Multiplayer  # noqa: E402
from seven_stars.level_config.level import battle_gold  # noqa: E402
from seven_stars.policy import BASE_ACTIONS  # noqa: E402


class FixedPolicy:
    def __init__(self, action):
        self.action = action

    def choose(self, env, player):
        return self.action


def _patch_ui(input_text_value, input_values):
    logs = []
    action_choices = []
    text_prompts = []
    statuses = []
    closed = []
    values = list(input_values)

    def fake_input(choices, prompt=''):
        action_choices.append((prompt, list(choices)))
        return values.pop(0)

    def fake_input_text(prompt=''):
        text_prompts.append(prompt)
        return input_text_value()

    originals = {
        'print': ui.print,
        'cls': ui.cls,
        'header': ui.header,
        'status': ui.status,
        'input': ui.input,
        'input_text': ui.input_text,
        'quit_game': ui.quit_game,
    }
    ui.print = lambda *args, **kwargs: logs.append(
        ' '.join(str(arg) for arg in args)
    )
    ui.cls = lambda: None
    ui.header = lambda title: None
    ui.status = lambda text: statuses.append(text)
    ui.input = fake_input
    ui.input_text = fake_input_text
    ui.quit_game = lambda: closed.append(True)
    return originals, logs, action_choices, text_prompts, statuses, closed


def _restore_ui(originals):
    for name, value in originals.items():
        setattr(ui, name, value)


def test_debug_menu_has_multiplayer_entry():
    originals = {
        'print': ui.print,
        'cls': ui.cls,
        'header': ui.header,
        'status': ui.status,
        'input': ui.input,
        'quit_game': ui.quit_game,
    }
    choice_screens = []
    inputs = iter(['M', 'Q'])
    calls = []
    original_multiplayer = game_main.multiplayer

    ui.print = lambda *args, **kwargs: None
    ui.cls = lambda: None
    ui.header = lambda title: None
    ui.status = lambda text: None
    ui.quit_game = lambda: calls.append('quit')

    def fake_input(choices, prompt=''):
        choice_screens.append([(str(label), value) for label, value in choices])
        return next(inputs)

    ui.input = fake_input
    game_main.multiplayer = lambda player: calls.append('multiplayer')
    try:
        game_main.test()
    finally:
        game_main.multiplayer = original_multiplayer
        for name, value in originals.items():
            setattr(ui, name, value)

    assert ('多人对战', 'M') in choice_screens[0]
    assert calls == ['multiplayer', 'quit']


def test_multiplayer_uses_only_basic_actions_for_everyone():
    originals, logs, action_choices, text_prompts, statuses, closed = _patch_ui(
        lambda: '2',
        [2, 'ok'],
    )
    seen = {}

    class SpyPolicy:
        def __init__(self, actions=None, **kwargs):
            seen['actions'] = actions

        def choose(self, env, player):
            return 1

    original_policy = Multiplayer.NPlayerAIPolicy
    Multiplayer.NPlayerAIPolicy = SpyPolicy
    try:
        Multiplayer.multiplayer(None)
    finally:
        Multiplayer.NPlayerAIPolicy = original_policy
        _restore_ui(originals)

    assert seen['actions'] == BASE_ACTIONS
    labels = {label for label, _ in action_choices[0][1]}
    assert labels == {'七星', '小防', '光波', '六线', '点金手', '踏'}
    assert {value for _, value in action_choices[0][1]} == set(BASE_ACTIONS)
    assert action_choices[1][1] == [('返回', 'ok')]
    assert any('挑战失败' in line for line in logs)
    assert not closed


def test_player_elimination_announces_failure_and_waits_for_return():
    originals, logs, action_choices, text_prompts, statuses, closed = _patch_ui(
        lambda: '2',
        [2, 'ok'],
    )
    try:
        Multiplayer.multiplayer(None, ai_policy=FixedPolicy(1))
    finally:
        _restore_ui(originals)

    assert action_choices[-1][0] == ''
    assert action_choices[-1][1] == [('返回', 'ok')]
    assert any('你被淘汰，挑战失败' in line for line in logs)
    assert text_prompts and '请输入参与人数' in text_prompts[0]
    assert closed == []


def test_player_winning_grand_game_shows_victory_and_returns():
    originals, logs, action_choices, text_prompts, statuses, closed = _patch_ui(
        lambda: '2',
        [0, 2, 'ok'],
    )
    try:
        Multiplayer.multiplayer(None, ai_policy=FixedPolicy(0))
    finally:
        _restore_ui(originals)

    # 第一回合双方七星蓄气；第二回合玩家光波击败 AI 的七星。
    assert any('最终胜利' in line for line in logs)
    assert not any('有向边：无' in line for line in logs)
    assert not any('没有有向边' in line for line in logs)
    assert any(battle_gold('七星') in line for line in logs)
    assert any(f'气：{battle_gold(0)}' in line for line in logs)
    assert action_choices[0][1][0] == ('七星', 0)
    assert action_choices[1][1] == action_choices[0][1]
    assert action_choices[-1][1] == [('返回', 'ok')]
    assert closed == []


def main():
    for test in (
        test_debug_menu_has_multiplayer_entry,
        test_multiplayer_uses_only_basic_actions_for_everyone,
        test_player_elimination_announces_failure_and_waits_for_return,
        test_player_winning_grand_game_shows_victory_and_returns,
    ):
        test()
    print(
        'MULTIPLAYER TESTS OK: '
        '调试菜单入口 / 仅基础招式 / 淘汰即失败 / 点击返回退出模式 / 最终胜利'
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
