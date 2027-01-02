# -*- coding: utf-8 -*-
"""调试模式的多人对战入口。

这个模式由 1 个玩家和 n-1 个 AI 参与，所有参与者都只能使用基础招式。
玩家被淘汰时由本模块直接宣布失败并退出该模式；这条规则不放在
``NPlayerEnv`` 中。
"""

import unicodedata

from seven_stars import ui
from seven_stars.NPlayerEnv import (
    OUTCOME_NO_EDGE_CONTINUE,
    NPlayerEnv,
)
from seven_stars.NPlayerPolicy import NPlayerAIPolicy
from seven_stars.basic_information import action_info
from seven_stars.level_config.level import battle_gold
from seven_stars.policy import BASE_ACTIONS


PLAYER_ID = 0


def _label(player):
    if player == PLAYER_ID:
        return '你'
    return f'AI{player}'


def _labels(players):
    return '、'.join(_label(player) for player in players) if players else '无'


def _display_width(text):
    return sum(
        2 if unicodedata.east_asian_width(char) in ('W', 'F') else 1
        for char in str(text)
    )


_MAX_ACTION_WIDTH = max(
    _display_width(action_info[action]['name'])
    for action in BASE_ACTIONS
)


def _print_state(env, previous_actions=None):
    """打印当前回合的状态卡片；上一回合的出招为空时不显示“出招”。"""

    ui.print(f'第 {env.small_game_no} 小局 · 第 {env.round_no + 1} 回合')
    ui.print('')
    _print_player_lines(env, env.alive, previous_actions, env.qi)
    if env.eliminated:
        ui.print(f'已淘汰：{_labels(sorted(env.eliminated))}')


def _print_player_lines(env, players, actions, qi_values):
    label_width = max(
        _display_width(_label(player))
        for player in range(env.n)
    )
    has_actions = bool(actions)

    for player in players:
        label = _label(player)
        label += '\u00a0' * max(0, label_width - _display_width(label))
        action = actions.get(player) if actions else None
        if not has_actions:
            action_field = '\u00a0\u00a0'
        elif action is None:
            action_field = '\u00a0' * (
                _display_width('出招：') + _MAX_ACTION_WIDTH + 2
            )
        else:
            name = action_info[action]['name']
            action_field = (
                f'出招：{battle_gold(name)}'
                + '\u00a0' * (
                    _MAX_ACTION_WIDTH - _display_width(name) + 2
                )
            )
        ui.print(
            f'{label}{action_field}气：{battle_gold(qi_values[player])}'
        )


def _print_round_result(env, result):
    ui.print(
        f'第 {result.small_game_index} 小局 · 第 {result.round_index} 回合'
    )
    ui.print('')
    _print_player_lines(
        env,
        sorted(result.actions),
        result.actions,
        result.qi_after,
    )
    if env.eliminated:
        ui.print(f'已淘汰：{_labels(sorted(env.eliminated))}')
    if result.eliminated:
        ui.print(f'本轮淘汰：{_labels(sorted(result.eliminated))}')


def _ask_player_count():
    ui.cls()
    ui.header('多人对战')
    while True:
        text = ui.input_text('请输入参与人数 n（至少 2 人，输入 Q 或留空返回）')
        if not text or not str(text).strip():
            return None
        text = str(text).strip()
        if text.upper() == 'Q':
            return None
        try:
            n = int(text)
        except ValueError:
            ui.print(f'“{text}”不是合法人数，请输入整数。')
            continue
        if n < 2:
            ui.print('多人对战至少需要 2 人。')
            continue
        return n


def _basic_action_choices():
    return [
        (action_info[action]['name'], action)
        for action in BASE_ACTIONS
    ]


def _finish(message):
    ui.print(message)
    ui.input([('返回', 'ok')], '')


def _show_round_result(env, result):
    ui.cls()
    ui.header('多人对战')
    _print_round_result(env, result)


def multiplayer(player=None, ai_policy=None):
    """运行一局 1 个玩家 + n-1 个 AI 的多人对战。"""

    n = _ask_player_count()
    if n is None:
        return
    if ai_policy is None:
        ai_policy = NPlayerAIPolicy(actions=BASE_ACTIONS)

    env = NPlayerEnv(n)
    choices = _basic_action_choices()
    previous_actions = None

    while True:
        ui.cls()
        ui.header('多人对战')
        _print_state(env, previous_actions)
        ui.status(
            f'多人对战 · 存活 {len(env.alive)}/{n} · '
            f'第 {env.small_game_no} 小局'
        )
        action = ui.input(choices, prompt='请选择你的招式（基础招式）')
        if action is None:
            return
        if action not in BASE_ACTIONS:
            ui.print(f'当次选择不合法：{action!r}')
            continue

        actions = {PLAYER_ID: action}
        for player in env.alive:
            if player == PLAYER_ID:
                continue
            actions[player] = ai_policy.choose(env, player)
        result = env.step(actions)

        if PLAYER_ID not in env.alive:
            _show_round_result(env, result)
            _finish('你被淘汰，挑战失败！')
            return

        if env.winner == PLAYER_ID:
            _show_round_result(env, result)
            _finish('你击败了所有对手，获得最终胜利！')
            return

        if env.winner is not None:
            _show_round_result(env, result)
            _finish('你未能成为最终胜者，挑战失败！')
            return

        if result.outcome == OUTCOME_NO_EDGE_CONTINUE:
            previous_actions = result.actions
            continue

        # 小局结束（淘汰、僵局或全员自爆重开）时，展示这一回合的完整结果。
        _show_round_result(env, result)
        if result.stalemate:
            ui.print('本回合僵局，重开本小局。')
        if ui.input([('继续', 'ok')], '') is None:
            return
        previous_actions = None
