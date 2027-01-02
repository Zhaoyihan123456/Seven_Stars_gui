# -*- coding: utf-8 -*-
"""调试模式的多人对战入口。

这个模式由 1 个玩家和 n-1 个 AI 参与，所有参与者都只能使用基础招式。
玩家被淘汰时由本模块直接宣布失败并退出该模式；这条规则不放在
``NPlayerEnv`` 中。
"""

from seven_stars import ui
from seven_stars.NPlayerEnv import (
    OUTCOME_NO_EDGE_CONTINUE,
    OUTCOME_NORMAL_GRAND_WINNER,
    OUTCOME_NORMAL_NEXT_SMALL_GAME,
    OUTCOME_SELF_DESTRUCT_ALL_RESTART,
    OUTCOME_SELF_DESTRUCT_GRAND_WINNER,
    OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME,
    OUTCOME_STALEMATE_RESTART,
    NPlayerEnv,
)
from seven_stars.NPlayerPolicy import NPlayerAIPolicy
from seven_stars.basic_information import action_info
from seven_stars.level_config.level import battle_gold
from seven_stars.policy import BASE_ACTIONS


PLAYER_ID = 0

_OUTCOME_TEXT = {
    OUTCOME_STALEMATE_RESTART: '本回合判为僵局：无人淘汰，清空状态重开本小局。',
    OUTCOME_NORMAL_NEXT_SMALL_GAME: (
        '本小局正常结束：被击败者永久淘汰，幸存者进入下一小局。'
    ),
    OUTCOME_NORMAL_GRAND_WINNER: '本小局结束，产生了最终胜者。',
    OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME: (
        '有人自爆：自爆者永久淘汰，其余玩家进入下一小局。'
    ),
    OUTCOME_SELF_DESTRUCT_GRAND_WINNER: '自爆后只剩一名玩家，产生了最终胜者。',
    OUTCOME_SELF_DESTRUCT_ALL_RESTART: (
        '所有存活玩家都自爆：本回合无人淘汰，清空状态重开本小局。'
    ),
}


def _label(player):
    if player == PLAYER_ID:
        return '你'
    return f'AI{player}'


def _labels(players):
    return '、'.join(_label(player) for player in players) if players else '无'


def _format_signals(signals):
    parts = []
    for key, value in sorted(signals.items()):
        if not value:
            continue
        try:
            name = action_info[key]['name']
        except (IndexError, KeyError, TypeError):
            name = f'印记{key}'
        parts.append(f'{name}:{value}')
    return '、'.join(parts) if parts else '无'


def _print_state(env):
    ui.print(
        f'第 {env.small_game_no} 小局 · 第 {env.round_no + 1} 回合'
    )
    for player in env.alive:
        line = f'  {_label(player)}  气：{battle_gold(env.qi[player])}'
        if env.signals[player]:
            line += f'  印记：{_format_signals(env.signals[player])}'
        ui.print(line)
    if env.eliminated:
        ui.print(f'  已淘汰：{_labels(sorted(env.eliminated))}')
    ui.print('')


def _print_result(result):
    action_text = '，'.join(
        f'{_label(player)}出{battle_gold(action_info[action]["name"])}'
        for player, action in sorted(result.actions.items())
    )
    ui.print(f'本回合出招：{action_text}')

    if result.edges:
        ui.print(
            '有向边：'
            + '，'.join(
                f'{_label(source)}→{_label(target)}'
                for source, target in result.edges
            )
        )

    for component in result.components:
        ui.print(
            f'  分量 {_labels(component.players)}；'
            f'有入边：{_labels(component.targets)}；'
            f'合格击杀者：{_labels(component.qualifiers)}'
        )

    if result.outcome != OUTCOME_NO_EDGE_CONTINUE:
        ui.print(_OUTCOME_TEXT[result.outcome])
    if result.self_destructed:
        ui.print(f'本回合自爆：{_labels(sorted(result.self_destructed))}')
    if result.eliminated:
        ui.print(f'本回合淘汰：{_labels(sorted(result.eliminated))}')
    if result.defense_drains:
        drain_text = '，'.join(
            f'{_label(player)} 扣 {amount}'
            for player, amount in sorted(result.defense_drains.items())
        )
        ui.print(f'防御方吸气扣除：{drain_text}')
    ui.print('')


def _ask_player_count():
    ui.cls()
    ui.header('多人对战')
    ui.print('本模式由 1 个玩家和 n-1 个 AI 参与。')
    ui.print('所有参与者只能使用基础招式；建议人数不要太多。')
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


def multiplayer(player=None, ai_policy=None):
    """运行一局 1 个玩家 + n-1 个 AI 的多人对战。"""

    n = _ask_player_count()
    if n is None:
        return
    if ai_policy is None:
        ai_policy = NPlayerAIPolicy(actions=BASE_ACTIONS)

    env = NPlayerEnv(n)
    choices = _basic_action_choices()

    ui.cls()
    ui.header('多人对战')
    ui.print(f'本局共 {n} 人：你是玩家，另有 {n - 1} 个 AI。')
    ui.print(
        '本模式所有参与者只使用基础招式：'
        + '、'.join(action_info[action]['name'] for action in BASE_ACTIONS)
        + '。'
    )
    ui.print('你被淘汰时立即宣布失败，并退出本模式。')
    ui.print('')
    _print_state(env)

    while True:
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

        ui.cls()
        ui.header('多人对战')
        _print_result(result)

        if PLAYER_ID not in env.alive:
            ui.print('你被淘汰，挑战失败！')
            ui.input([('返回', 'ok')], '')
            return

        if env.winner == PLAYER_ID:
            ui.print('你击败了所有对手，获得最终胜利！')
            ui.input([('返回', 'ok')], '')
            return

        if env.winner is not None:
            ui.print('你未能成为最终胜者，挑战失败！')
            ui.input([('返回', 'ok')], '')
            return

        _print_state(env)
