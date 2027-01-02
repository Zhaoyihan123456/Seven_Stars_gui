# -*- coding: utf-8 -*-
"""n 人同场 AI 策略。

策略不读取任何人本回合已经选定的招式，只根据当前环境状态做决策。它会：

1. 把每个候选招式放进真实 ``NPlayerEnv`` 中模拟一整个回合；
2. 对所有对手的当前可支付招式做枚举，组合太多时改为抽样；
3. 结算有向图、分量、僵局、自爆、淘汰和下一小局/最终胜者；
4. 按“自己存活/最终获胜/减少对手/保留气与印记”评估结果；对手数量惩罚
   按开局对手数归一化，无边回合的对手气与印记按对手人数取平均，自己
   气为 0 时还会额外扣分，避免评分尺度随人数增长或过度进攻；
5. 移除在每个对手样本里都被另一招式压制的候选；
6. 保留一定随机探索，避免多个 AI 在所有情况下机械地出同一招。

策略本身不限定基础招式：默认允许全部正常招式（0~28），也可以传入任意
招式集合。调试模式的“多人对战”会显式传入基础招式 ``(0, 1, 2, 3, 4, 5)``。
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from itertools import product
import math

import numpy as np

from seven_stars.NPlayerEnv import (
    OUTCOME_NO_EDGE_CONTINUE,
    NPlayerEnv,
    NPlayerRoundResult,
)
from seven_stars.basic_information import action_ids, action_info


VALID_ACTIONS = frozenset(action_ids.values())
DEFAULT_ACTIONS = tuple(sorted(action for action in VALID_ACTIONS if action >= 0))

# 终局分数与位置分保持同一量级，避免小概率终局结果支配整回合评价；
# 失败惩罚高于胜利收益，让 AI 更偏防守。
WIN_SCORE = 20.0
DEATH_SCORE = -40.0
# 对手数量按开局对手数归一化后计分，避免人数越多淘汰单个对手越值钱。
OPPONENT_PENALTY = 13.0
OWN_QI_WEIGHT = 4.0
OPPONENT_QI_WEIGHT = 0.5
OWN_SIGNAL_WEIGHT = 0.08
OPPONENT_SIGNAL_WEIGHT = 0.03
# 无边回合结束时自己无气会被对手攻击克制，额外降低评价。
LOW_QI_PENALTY = 20.0

DEFAULT_SAMPLES = 64
DEFAULT_EXHAUSTIVE_LIMIT = 256
DEFAULT_EXPLORATION = 0.12
DEFAULT_TEMPERATURE = 20.0


def _normalize_action_set(actions: Iterable[int] | None) -> tuple[int, ...]:
    if actions is None:
        actions = DEFAULT_ACTIONS
    if isinstance(actions, (str, int)):
        actions = (actions,)
    result = set()
    for item in actions:
        if isinstance(item, bool):
            continue
        try:
            action = int(item)
        except (TypeError, ValueError):
            continue
        if action in VALID_ACTIONS:
            result.add(action)
    if not result:
        raise ValueError('至少需要一个合法招式')
    return tuple(sorted(result))


def _can_pay(action: int, qi: int | float, signals: Mapping[int, int]) -> bool:
    info = action_info[action]
    if info.get('cost', 0) > qi:
        return False
    for need, count in info.get('base', {}).items():
        if signals.get(need, 0) < count:
            return False
    return True


def _candidate_actions(
    actions: tuple[int, ...],
    qi: int | float,
    signals: Mapping[int, int],
) -> tuple[int, ...]:
    affordable = tuple(
        action for action in actions if _can_pay(action, qi, signals)
    )
    return affordable or actions


def _clone_env(env: NPlayerEnv) -> NPlayerEnv:
    clone = NPlayerEnv(env.n)
    clone.qi = list(env.qi)
    clone.signals = [dict(signals) for signals in env.signals]
    clone.alive = list(env.alive)
    clone.eliminated = set(env.eliminated)
    clone.winner = env.winner
    clone.small_game_no = env.small_game_no
    clone.round_no = env.round_no
    clone.last_result = None
    return clone


class NPlayerAIPolicy:
    """一个可复用的 n 人 AI 决策器。

    ``actions`` 是该 AI 可用的招式集合。默认包含全部正常招式；调用方可以
    传入任意子集，例如调试模式的六个基础招式。``opponent_actions`` 可以
    按玩家编号为不同对手指定不同的招式集合；未指定时沿用 ``actions``。
    """

    def __init__(
        self,
        actions: Iterable[int] | None = None,
        *,
        opponent_actions: Mapping[int, Iterable[int]] | None = None,
        samples: int = DEFAULT_SAMPLES,
        exhaustive_limit: int = DEFAULT_EXHAUSTIVE_LIMIT,
        exploration: float = DEFAULT_EXPLORATION,
        temperature: float = DEFAULT_TEMPERATURE,
        rng=None,
    ):
        actions = _normalize_action_set(actions)
        self.actions = actions
        self.opponent_actions = None
        if opponent_actions is not None:
            self.opponent_actions = {
                int(player): _normalize_action_set(choices)
                for player, choices in opponent_actions.items()
            }
        self.samples = max(1, int(samples))
        self.exhaustive_limit = max(1, int(exhaustive_limit))
        self.exploration = min(1.0, max(0.0, float(exploration)))
        self.temperature = max(0.01, float(temperature))
        self.rng = rng if rng is not None else np.random

    def actions_for(self, player: int) -> tuple[int, ...]:
        if self.opponent_actions and player in self.opponent_actions:
            return self.opponent_actions[player]
        return self.actions

    def _opponent_samples(
        self,
        env: NPlayerEnv,
        player: int,
    ) -> tuple[tuple[int, ...], list[tuple[int, ...]]]:
        opponents = tuple(other for other in env.alive if other != player)
        choices = [
            _candidate_actions(
                self.actions_for(other),
                env.qi[other],
                env.signals[other],
            )
            for other in opponents
        ]
        if not choices:
            return opponents, [()]

        total = 1
        for chunk in choices:
            total *= len(chunk)
        if total <= self.exhaustive_limit:
            samples = list(product(*choices))
        else:
            samples = [
                tuple(int(self.rng.choice(chunk)) for chunk in choices)
                for _ in range(self.samples)
            ]
        return opponents, samples

    @staticmethod
    def _round_value(
        env: NPlayerEnv,
        result: NPlayerRoundResult,
        player: int,
    ) -> float:
        if player not in result.alive:
            return DEATH_SCORE
        if result.grand_winner == player:
            return WIN_SCORE
        if result.grand_winner is not None:
            return DEATH_SCORE

        opponents = [other for other in result.alive if other != player]
        value = -OPPONENT_PENALTY * len(opponents) / max(1, env.n - 1)
        if result.outcome == OUTCOME_NO_EDGE_CONTINUE:
            value += OWN_QI_WEIGHT * env.qi[player]
            if env.qi[player] <= 0:
                value -= LOW_QI_PENALTY
            if opponents:
                value -= OPPONENT_QI_WEIGHT * (
                    sum(env.qi[other] for other in opponents)
                    / len(opponents)
                )
            value += OWN_SIGNAL_WEIGHT * sum(env.signals[player].values())
            if opponents:
                value -= OPPONENT_SIGNAL_WEIGHT * (
                    sum(
                        sum(env.signals[other].values())
                        for other in opponents
                    )
                    / len(opponents)
                )
        return value

    def _choose(self, env: NPlayerEnv, player: int) -> int:
        if player not in env.alive:
            raise ValueError(f'玩家 {player} 已被淘汰')
        if env.winner is not None:
            raise RuntimeError('大局已经结束')

        candidates = _candidate_actions(
            self.actions,
            env.qi[player],
            env.signals[player],
        )
        opponents, opponent_samples = self._opponent_samples(env, player)
        if not opponents:
            return candidates[0]

        scores: dict[int, float] = {}
        sample_scores: dict[int, list[float]] = {}
        guaranteed_win_actions: list[int] = []
        for action in candidates:
            total = 0.0
            values = []
            wins_all_samples = True
            for sample in opponent_samples:
                simulated = _clone_env(env)
                selected = {player: action}
                selected.update(zip(opponents, sample))
                result = simulated.step(selected)
                if result.grand_winner != player:
                    wins_all_samples = False
                value = self._round_value(simulated, result, player)
                values.append(value)
                total += value
            sample_scores[action] = values
            scores[action] = total / len(opponent_samples)
            if wins_all_samples:
                guaranteed_win_actions.append(action)

        if guaranteed_win_actions:
            return int(self.rng.choice(guaranteed_win_actions))
        candidates = self._prune_dominated(candidates, sample_scores)
        best = max(scores[action] for action in candidates)
        if len(candidates) == 1:
            return candidates[0]
        if self.rng.random() < self.exploration:
            return int(self.rng.choice(candidates))

        weights = [
            math.exp((scores[action] - best) / self.temperature)
            for action in candidates
        ]
        weight_sum = sum(weights)
        if weight_sum <= 0:
            return int(self.rng.choice(candidates))
        weights = [weight / weight_sum for weight in weights]
        threshold = self.rng.random()
        cumulative = 0.0
        for action, weight in zip(candidates, weights):
            cumulative += weight
            if threshold < cumulative:
                return action
        return candidates[-1]

    @staticmethod
    def _prune_dominated(
        candidates: tuple[int, ...],
        sample_scores: Mapping[int, list[float]],
    ) -> tuple[int, ...]:
        """移除在所有对手样本里都不优于另一招式的候选。"""

        kept = []
        for candidate in candidates:
            candidate_values = sample_scores[candidate]
            dominated = False
            for other in candidates:
                if other == candidate:
                    continue
                other_values = sample_scores[other]
                if len(other_values) != len(candidate_values):
                    continue
                if (
                    all(a >= b for a, b in zip(other_values, candidate_values))
                    and any(
                        a > b for a, b in zip(other_values, candidate_values)
                    )
                ):
                    dominated = True
                    break
            if not dominated:
                kept.append(candidate)
        return tuple(kept) or candidates

    def choose(self, env: NPlayerEnv, player: int) -> int:
        """为 ``player`` 在当前 ``env`` 状态下选择一个招式。"""

        return self._choose(env, player)

    __call__ = choose


def choose_action(
    env: NPlayerEnv,
    player: int,
    actions: Iterable[int] | None = None,
    **kwargs,
) -> int:
    """一次性决策便捷函数。"""

    return NPlayerAIPolicy(actions=actions, **kwargs).choose(env, player)


__all__ = [
    'DEFAULT_ACTIONS',
    'NPlayerAIPolicy',
    'choose_action',
]
