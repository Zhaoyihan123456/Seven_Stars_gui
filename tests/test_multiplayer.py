# -*- coding: utf-8 -*-
"""多人对战调试模式的界面流程回归（无需 pytest）。

运行：python tests/test_multiplayer.py
"""
import os
import sys
import html
import re
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from seven_stars import main as game_main  # noqa: E402
from seven_stars import ui  # noqa: E402
from seven_stars import Multiplayer  # noqa: E402
from seven_stars.NPlayerEnv import NPlayerEnv  # noqa: E402
from seven_stars.level_config.level import battle_gold  # noqa: E402
from seven_stars.policy import BASE_ACTIONS  # noqa: E402


class FixedPolicy:
    def __init__(self, action):
        self.action = action

    def choose(self, env, player):
        return self.action


def _visible_text(line):
    return html.unescape(re.sub(r'<[^>]+>', '', line))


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
    for extra in ('有向边：', '分量 ', '本回合', '自爆', '防御方', '进入下一', '本小局'):
        assert not any(extra in line for line in logs), extra
    assert any(battle_gold('七星') in line for line in logs)
    assert any(f'气：{battle_gold(0)}' in line for line in logs)
    assert action_choices[0][1][0] == ('七星', 0)
    assert action_choices[1][1] == action_choices[0][1]
    assert action_choices[-1][1] == [('返回', 'ok')]
    assert closed == []


def test_state_card_layout_and_conditional_lines():
    class DummyEnv:
        n = 3
        small_game_no = 2
        round_no = 1
        alive = [0, 1]
        eliminated = {2}
        qi = [1, 2, 0]
        signals = [{}, {}, {}]

    original_print = ui.print
    logs = []
    ui.print = lambda *args, **kwargs: logs.append(
        ' '.join(str(arg) for arg in args)
    )
    try:
        Multiplayer._print_state(DummyEnv(), {0: 0, 1: 1})
    finally:
        ui.print = original_print

    assert logs[0] == '第 2 小局 · 第 2 回合'
    assert logs[1] == ''
    assert '出招：' + battle_gold('七星') in logs[2]
    assert '气：' + battle_gold(1) in logs[2]
    assert '出招：' + battle_gold('小防') in logs[3]
    assert '气：' + battle_gold(2) in logs[3]
    assert logs[4] == '已淘汰：AI2'
    assert len(logs) == 5

    prefixes = [
        _visible_text(line).split('气：')[0]
        for line in logs[2:4]
    ]
    assert len({Multiplayer._display_width(prefix) for prefix in prefixes}) == 1

    class FirstRoundEnv:
        n = 3
        small_game_no = 1
        round_no = 0
        alive = [0, 1, 2]
        eliminated = set()
        qi = [0, 0, 0]
        signals = [{}, {}, {}]

    logs.clear()
    ui.print = lambda *args, **kwargs: logs.append(
        ' '.join(str(arg) for arg in args)
    )
    try:
        Multiplayer._print_state(FirstRoundEnv())
    finally:
        ui.print = original_print

    assert logs[0] == '第 1 小局 · 第 1 回合'
    assert logs[1] == ''
    assert len(logs) == 5
    assert not any('出招：' in line for line in logs)
    assert not any('已淘汰：' in line for line in logs)
    assert '气：' + battle_gold(0) in logs[2]


def test_elimination_broadcast_waits_for_continue_before_next_small_game():
    names = (
        'print', 'cls', 'header', 'status', 'input', 'input_text', 'quit_game'
    )
    originals = {name: getattr(ui, name) for name in names}
    logs = []
    events = []
    inputs = iter([0, 2, 'ok', 2, 'ok'])

    def fake_print(*args, **kwargs):
        text = ' '.join(str(arg) for arg in args)
        logs.append(text)
        events.append(('print', text))

    ui.print = fake_print
    ui.cls = lambda: events.append(('cls',))
    ui.header = lambda title: None
    ui.status = lambda text: None
    ui.input_text = lambda prompt='': '3'
    ui.quit_game = lambda: None

    def fake_input(choices, prompt=''):
        event = ('input', prompt, [(str(label), value) for label, value in choices])
        events.append(event)
        return next(inputs)

    class ScriptedPolicy:
        def choose(self, env, player):
            if player == 1 and env.qi[player] >= 1:
                return 2  # 光波
            return 0  # 七星

    ui.input = fake_input
    try:
        Multiplayer.multiplayer(None, ai_policy=ScriptedPolicy())
    finally:
        for name, value in originals.items():
            setattr(ui, name, value)

    # 第 1 回合全员七星；第 2 回合你与 AI1 光波击败 AI2，AI2 淘汰。
    assert any('已淘汰：AI2' in line for line in logs)

    input_events = [
        (index, event)
        for index, event in enumerate(events)
        if event[0] == 'input'
    ]
    action_events = [
        (index, event)
        for index, event in input_events
        if len(event[2]) == 6
    ]
    continue_event = next(
        (index, event)
        for index, event in input_events
        if event[2] == [('继续', 'ok')]
    )
    # 淘汰后先显示当前回合结算卡，再等待“继续”；显示后不能再次清屏。
    result_events = events[action_events[1][0] + 1 : continue_event[0]]
    assert result_events and result_events[0] == ('cls',)
    assert all(event[0] == 'print' for event in result_events[1:])
    result_texts = [
        event[1] for event in result_events if event[0] == 'print'
    ]
    assert result_texts[0] == '第 1 小局 · 第 2 回合'
    assert any(
        '出招：' + battle_gold('光波') in line
        and '气：' + battle_gold(0) in line
        for line in result_texts[2:4]
    )
    assert any(
        'AI2' in line
        and '出招：' + battle_gold('七星') in line
        and '气：' + battle_gold(2) in line
        for line in result_texts
    )
    assert result_texts[-2] == '已淘汰：AI2'
    assert result_texts[-1] == '本轮淘汰：AI2'
    assert events[continue_event[0] + 1] == ('cls',)

    # 点击继续后进入第 2 小局第 1 回合，随后玩家自爆失败并返回。
    assert any('第 2 小局 · 第 1 回合' in line for line in logs)
    assert any('挑战失败' in line for line in logs)


def test_stalemate_result_card_uses_current_actions_and_qi():
    env = NPlayerEnv(3)
    env.qi[:] = [0, 1, 1]
    result = env.step({0: 11, 1: 2, 2: 13})
    assert result.stalemate
    assert result.qi_after == {0: 0, 1: 0, 2: 0.8}

    original_print = ui.print
    logs = []
    ui.print = lambda *args, **kwargs: logs.append(
        ' '.join(str(arg) for arg in args)
    )
    try:
        Multiplayer._print_round_result(env, result)
    finally:
        ui.print = original_print

    assert logs[0] == '第 1 小局 · 第 1 回合'
    assert logs[1] == ''
    assert '出招：' + battle_gold('羊角') in logs[2]
    assert '出招：' + battle_gold('光波') in logs[3]
    assert '出招：' + battle_gold('剁') in logs[4]
    assert '气：' + battle_gold(0.8) in logs[4]
    assert not any('已淘汰：' in line for line in logs)


def test_final_victory_keeps_last_round_result_visible():
    names = (
        'print', 'cls', 'header', 'status', 'input', 'input_text', 'quit_game'
    )
    originals = {name: getattr(ui, name) for name in names}
    events = []
    inputs = iter([0, 2, 'ok'])

    def fake_print(*args, **kwargs):
        events.append(('print', ' '.join(str(arg) for arg in args)))

    ui.print = fake_print
    ui.cls = lambda: events.append(('cls',))
    ui.header = lambda title: None
    ui.status = lambda text: None
    ui.input_text = lambda prompt='': '2'
    ui.quit_game = lambda: None

    def fake_input(choices, prompt=''):
        events.append(('input', prompt, [(str(label), value) for label, value in choices]))
        return next(inputs)

    ui.input = fake_input
    try:
        Multiplayer.multiplayer(None, ai_policy=FixedPolicy(0))
    finally:
        for name, value in originals.items():
            setattr(ui, name, value)

    input_events = [
        (index, event)
        for index, event in enumerate(events)
        if event[0] == 'input'
    ]
    action_events = [
        (index, event)
        for index, event in input_events
        if len(event[2]) == 6
    ]
    return_event = next(
        (index, event)
        for index, event in input_events
        if event[2] == [('返回', 'ok')]
    )
    final_events = events[action_events[1][0] + 1 : return_event[0]]
    assert final_events and final_events[0] == ('cls',)
    assert all(event[0] == 'print' for event in final_events[1:])
    final_texts = [
        event[1] for event in final_events if event[0] == 'print'
    ]
    assert any('最终胜利' in line for line in final_texts)

    round_result_texts = final_texts[:-1]
    assert round_result_texts[0] == '第 1 小局 · 第 2 回合'
    assert any(
        '你' in line
        and '出招：' + battle_gold('光波') in line
        and '气：' + battle_gold(0) in line
        for line in round_result_texts
    )
    assert any(
        'AI1' in line
        and '出招：' + battle_gold('七星') in line
        and '气：' + battle_gold(2) in line
        for line in round_result_texts
    )
    assert round_result_texts[-2] == '已淘汰：AI1'
    assert round_result_texts[-1] == '本轮淘汰：AI1'


def main():
    for test in (
        test_debug_menu_has_multiplayer_entry,
        test_multiplayer_uses_only_basic_actions_for_everyone,
        test_player_elimination_announces_failure_and_waits_for_return,
        test_player_winning_grand_game_shows_victory_and_returns,
        test_state_card_layout_and_conditional_lines,
        test_elimination_broadcast_waits_for_continue_before_next_small_game,
        test_stalemate_result_card_uses_current_actions_and_qi,
        test_final_victory_keeps_last_round_result_visible,
    ):
        test()
    print(
        'MULTIPLAYER TESTS OK: '
        '调试菜单入口 / 仅基础招式 / 淘汰即失败 / 点击返回退出模式 / 最终胜利'
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
