"""AI 出招策略。

每个 policy 只由一组可用招式描述；具体出招交给同一个决策器：
1. 用 Env 的结算规则模拟每个候选招式，因此费用不足、印记不足、被硬防克制、
   被魔火/三昧真火击穿、能量被攻击击败、攻击伤害比拼等都会自然计入；
2. 本回合的立即胜负不赌概率；能赢就赢，能不死就不死；
3. 非立即胜负时按概率 P 读招：知道玩家本回合的招式就按真实结果评估，
   否则按玩家已装备且当前可支付的招式做期望评估；
4. 随机前移除被其他招式全面压制的动作（例如安全时羊角优于小防）；
5. 非读招时，再以很低概率从“未被支配但不在正常候选窗口”的招式中探索一次；
6. 剩余情况只在得分接近的招式中按概率抽取。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
from seven_stars.Env import Seven_Stars_Env
from seven_stars.basic_information import action_ids, action_info


BASE_ACTIONS = (0, 1, 2, 3, 4, 5)
# 系列策略保留基础招式 0/1/3/5；光波(2)和点金手(4)会被同费用的系列攻击替代。
SERIES_CORE_ACTIONS = (0, 1, 3, 5)

# 每个 policy 的招式集合：基础招式 + 该系列招式。
POLICY_ACTIONS = {
    'policy0': BASE_ACTIONS,
    'policy1': SERIES_CORE_ACTIONS + (6, 7, 8),
    'policy2': SERIES_CORE_ACTIONS + (6, 7, 8),
    'policy_sky_horse': SERIES_CORE_ACTIONS + (6, 7, 8),
    'policy3': SERIES_CORE_ACTIONS + (8, 9, 10),
    'policy4': SERIES_CORE_ACTIONS + (8, 9, 10, 11, 12),
    'policy_knife': SERIES_CORE_ACTIONS + (8, 9, 13, 14),
    'policy5': SERIES_CORE_ACTIONS + (8, 19, 20),
    'policy6': SERIES_CORE_ACTIONS + (8, 17, 18, 19, 20),
    'policy7': SERIES_CORE_ACTIONS + (8, 20, 26, 27),
    'policy8': SERIES_CORE_ACTIONS + (8, 17, 18, 20, 26, 27),
    'policy_dragon': SERIES_CORE_ACTIONS + (8, 17, 18, 19, 20, 26, 27, 28),
    'policy9': SERIES_CORE_ACTIONS + (8, 17, 18, 20, 26, 27),
}

VALID_ACTION_IDS = frozenset(action_ids.values())

RESULT_WIN = 'win'
RESULT_LOSS = 'loss'
RESULT_CONTINUE = 'continue'
TIER_WIN = 2
TIER_SAFE = 1
TIER_RISKY = 0

# 站位评分：自己气越多越好，对手气越少越好；印记作为未来招式的潜在价值。
WIN_SCORE = 1000.0
LOSS_SCORE = -1000.0
OWN_QI_WEIGHT = 1.5
ENEMY_QI_WEIGHT = 1.0
OWN_SIGNAL_WEIGHT = 0.08
ENEMY_SIGNAL_WEIGHT = 0.04

# 得分差超过窗口的招式不再参与随机；窗口内的招式用 softmax 取样。
SCORE_WINDOW = 1.0
SOFTMAX_TEMPERATURE = 0.5
# 非读招时，以很低概率从“未被支配但不在正常候选窗口”的招式中抽一个，
# 避免 AI 因为过度求稳而永远只有固定几种出招。
EXPLORATION_RATE = 0.05


@dataclass(frozen=True)
class BattleContext:
    """一次出招所需的双方状态。"""

    own_qi: float
    enemy_qi: float
    player_action: int
    change_prob: float
    own_signals: Mapping[int, int]
    enemy_signals: Mapping[int, int]
    enemy_actions: frozenset[int]


@dataclass(frozen=True)
class RoundOutcome:
    """模拟一回合后的结果。own 表示 AI，enemy 表示玩家。"""

    kind: str
    own_qi: float
    enemy_qi: float
    own_signals: Mapping[int, int]
    enemy_signals: Mapping[int, int]


@dataclass(frozen=True)
class RankedAction:
    action: int
    tier: int
    score: float
    outcome_scores: tuple[float, ...]


def _normalize_loadout(actions) -> frozenset[int]:
    """把玩家的出战招式列表规整为合法招式 id。"""
    if not actions:
        return frozenset()
    if isinstance(actions, (str, int, np.integer)):
        actions = (actions,)
    result = set()
    for item in actions:
        if isinstance(item, str):
            action_id = action_ids.get(item)
        else:
            try:
                action_id = int(item)
            except (TypeError, ValueError):
                action_id = None
        if action_id in VALID_ACTION_IDS:
            result.add(action_id)
    return frozenset(result)


def _available_action(action_id, qi, signals):
    """当前气与印记是否支持该招式。"""
    info = action_info[action_id]
    if info.get('cost', 0) > qi:
        return False
    for need, count in info.get('base', {}).items():
        if signals.get(need, 0) < count:
            return False
    return True


def _candidate_actions(actions, context):
    candidates = [
        action_id for action_id in actions
        if _available_action(action_id, context.own_qi, context.own_signals)
    ]
    if candidates:
        return candidates
    if _available_action(0, context.own_qi, context.own_signals):
        return [0]
    return list(actions)


def _player_actions(context):
    """玩家当前可支付的已装备招式；无法推断时退回基础招式。"""
    actions = sorted(
        action_id for action_id in context.enemy_actions
        if _available_action(action_id, context.enemy_qi, context.enemy_signals)
    )
    if actions:
        return actions
    fallback = [
        action_id for action_id in BASE_ACTIONS
        if _available_action(action_id, context.enemy_qi, context.enemy_signals)
    ]
    return fallback or [context.player_action]


def _play_round(ai_action, player_action, context):
    """按 Env 的真实规则模拟一回合，不修改真实 Env。"""
    env = Seven_Stars_Env()
    env.s1 = context.enemy_qi
    env.s2 = context.own_qi
    env.signal1 = dict(context.enemy_signals)
    env.signal2 = dict(context.own_signals)
    s1, s2, done1, done2, f1, f2, _ = env.step(player_action, ai_action)

    # Env: done1 为玩家死亡，done2 为 AI 死亡。双方同时死亡时 Level 判 AI 负。
    if done2:
        kind = RESULT_LOSS
    elif done1:
        kind = RESULT_WIN
    else:
        kind = RESULT_CONTINUE
    return RoundOutcome(
        kind=kind,
        own_qi=s2,
        enemy_qi=s1,
        own_signals=f2,
        enemy_signals=f1,
    )


def _position_score(outcome):
    return (
        OWN_QI_WEIGHT * outcome.own_qi
        - ENEMY_QI_WEIGHT * outcome.enemy_qi
        + OWN_SIGNAL_WEIGHT * sum(outcome.own_signals.values())
        - ENEMY_SIGNAL_WEIGHT * sum(outcome.enemy_signals.values())
    )


def _outcome_score(outcome):
    if outcome.kind == RESULT_WIN:
        return WIN_SCORE
    if outcome.kind == RESULT_LOSS:
        return LOSS_SCORE
    return _position_score(outcome)


def _rank_actions(candidates, context, player_actions, read_mode):
    """返回按“优先级 -> 分数”降序排列的候选。"""
    results = []
    for ai_action in candidates:
        outcomes = [
            _play_round(ai_action, player_action, context)
            for player_action in player_actions
        ]
        outcome_scores = tuple(_outcome_score(outcome) for outcome in outcomes)
        if read_mode:
            outcome = outcomes[0]
            if outcome.kind == RESULT_WIN:
                tier = TIER_WIN
            elif outcome.kind == RESULT_LOSS:
                tier = TIER_RISKY
            else:
                tier = TIER_SAFE
            score = _outcome_score(outcome)
        else:
            if all(outcome.kind == RESULT_WIN for outcome in outcomes):
                tier = TIER_WIN
            elif all(outcome.kind != RESULT_LOSS for outcome in outcomes):
                tier = TIER_SAFE
            else:
                tier = TIER_RISKY
            score = sum(_outcome_score(outcome) for outcome in outcomes) / len(outcomes)
        results.append(
            RankedAction(
                action=ai_action,
                tier=tier,
                score=score,
                outcome_scores=outcome_scores,
            )
        )
    results.sort(key=lambda item: (-item.tier, -item.score, item.action))
    return results


def _dominates(better, worse):
    """按所有玩家可能出招的结果比较，better 是否全面不差且至少一项更好。"""
    if len(better.outcome_scores) != len(worse.outcome_scores):
        return False
    return (
        all(a >= b for a, b in zip(better.outcome_scores, worse.outcome_scores))
        and any(a > b for a, b in zip(better.outcome_scores, worse.outcome_scores))
    )


def _prune_dominated(pool):
    kept = []
    for candidate in pool:
        if any(
            other.action != candidate.action and _dominates(other, candidate)
            for other in pool
        ):
            continue
        kept.append(candidate)
    return kept or pool


def _top_pool(ranking):
    top_tier = ranking[0].tier
    pool = [item for item in ranking if item.tier == top_tier]
    return top_tier, _prune_dominated(pool)


def _best_action(ranking):
    _, pool = _top_pool(ranking)
    return pool[0].action


def _selection_pool(ranking):
    top_tier, pool = _top_pool(ranking)
    if top_tier == TIER_WIN:
        return top_tier, pool

    best = pool[0].score
    pool = [item for item in pool if item.score >= best - SCORE_WINDOW]
    return top_tier, pool


def _choose_from_ranking(ranking):
    top_tier, pool = _selection_pool(ranking)
    if top_tier == TIER_WIN:
        return int(np.random.choice([item.action for item in pool]))

    if len(pool) == 1:
        return pool[0].action

    scores = np.array([item.score for item in pool], dtype=float)
    best = pool[0].score
    weights = np.exp((scores - best) / SOFTMAX_TEMPERATURE)
    weights /= weights.sum()
    return int(np.random.choice([item.action for item in pool], p=weights))


def _choose_prediction(ranking):
    """非读招决策；偶尔从非支配但正常窗口外的招式中随机一次。"""
    top_tier, pool = _selection_pool(ranking)
    if top_tier != TIER_WIN:
        normal_actions = {item.action for item in pool}
        dark_horses = [
            item for item in _prune_dominated(ranking)
            if item.action not in normal_actions
        ]
        if dark_horses and np.random.random() < EXPLORATION_RATE:
            return int(np.random.choice([item.action for item in dark_horses]))
    return _choose_from_ranking(ranking)


def _change_text(base_action, action):
    return (
        f'AI使用了变手, 他原本出的：{action_info[base_action]["name"]}, '
        f'他变成了{action_info[action]["name"]}'
    )


def _build_context(s1, s2, a2, P, f1, f2, enemy_actions):
    if isinstance(a2, (int, np.integer)) and int(a2) in VALID_ACTION_IDS:
        player_action = int(a2)
    else:
        player_action = 0
    return BattleContext(
        own_qi=s1,
        enemy_qi=s2,
        player_action=player_action,
        change_prob=float(P) if P is not None else 0.0,
        own_signals=f1 or {},
        enemy_signals=f2 or {},
        enemy_actions=_normalize_loadout(enemy_actions),
    )


def _decide(actions, context):
    candidates = _candidate_actions(actions, context)
    prediction_actions = _player_actions(context)
    prediction = _rank_actions(candidates, context, prediction_actions, read_mode=False)
    current = _rank_actions(
        candidates, context, [context.player_action], read_mode=True,
    )
    read = context.change_prob > 0 and np.random.random() <= context.change_prob
    base_action = _best_action(prediction)

    # 立即胜负不赌概率：能赢就赢，能不死就不死。
    if current[0].tier == TIER_WIN:
        winning = [
            item.action for item in current if item.tier == TIER_WIN
        ]
        action = int(np.random.choice(winning))
    else:
        if current[0].tier == TIER_SAFE:
            allowed = [
                item.action for item in current if item.tier != TIER_RISKY
            ]
        else:
            allowed = [item.action for item in current]
        if read:
            ranking = [
                item for item in current if item.action in allowed
            ]
            action = _choose_from_ranking(ranking)
        else:
            ranking = _rank_actions(
                allowed, context, prediction_actions, read_mode=False,
            )
            action = _choose_prediction(ranking)

    # 只有真正读招且动作与预判方案不同时才播报“变手”。
    text = None
    if read and action != base_action:
        text = _change_text(base_action, action)
    return action, text


def _make_policy(name, actions=None):
    policy_actions = tuple(POLICY_ACTIONS[name] if actions is None else actions)

    def policy(s1, s2, a2, P, f1, f2, enemy_actions=None):
        context = _build_context(s1, s2, a2, P, f1, f2, enemy_actions)
        return _decide(policy_actions, context)

    policy.__name__ = name
    policy.__qualname__ = name
    policy.__doc__ = (
        f'{name}；可用招式：'
        + '、'.join(action_info[action]['name'] for action in policy_actions)
    )
    policy.actions = policy_actions
    return policy


policy0 = _make_policy('policy0')
policy1 = _make_policy('policy1')
policy2 = _make_policy('policy2')
policy_sky_horse = _make_policy('policy_sky_horse')
policy3 = _make_policy('policy3')
policy4 = _make_policy('policy4')
policy_knife = _make_policy('policy_knife')
policy5 = _make_policy('policy5')
policy6 = _make_policy('policy6')
policy7 = _make_policy('policy7')
policy8 = _make_policy('policy8')
policy_dragon = _make_policy('policy_dragon')
policy9 = _make_policy('policy9')

__all__ = [
    'BattleContext',
    'POLICY_ACTIONS',
    'policy0', 'policy1', 'policy2', 'policy3', 'policy4', 'policy5',
    'policy6', 'policy7', 'policy8', 'policy9',
    'policy_sky_horse', 'policy_knife', 'policy_dragon',
]
