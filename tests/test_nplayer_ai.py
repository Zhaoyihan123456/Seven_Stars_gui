# -*- coding: utf-8 -*-
"""n 人 AI 策略回归（无需 pytest）。

运行：python tests/test_nplayer_ai.py
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np  # noqa: E402

from seven_stars.NPlayerEnv import NPlayerEnv  # noqa: E402
from seven_stars.NPlayerPolicy import (  # noqa: E402
    DEFAULT_ACTIONS,
    NPlayerAIPolicy,
    _candidate_actions,
    _clone_env,
)
from seven_stars.policy import BASE_ACTIONS  # noqa: E402


def _snapshot(env):
    return (
        list(env.qi),
        [dict(signals) for signals in env.signals],
        list(env.alive),
        set(env.eliminated),
        env.winner,
        env.small_game_no,
        env.round_no,
    )


def test_policy_supports_all_normal_actions_by_default():
    assert set(DEFAULT_ACTIONS) == set(range(29))
    assert -1 not in DEFAULT_ACTIONS
    policy = NPlayerAIPolicy()
    assert policy.actions == DEFAULT_ACTIONS

    # 策略可以只接受一个非基础招式，说明策略本身不是硬编码为 0~5。
    env = NPlayerEnv(2)
    env.qi[:] = [3, 3]
    non_basic = NPlayerAIPolicy(
        actions=(14,),
        opponent_actions={1: (0,)},
        samples=8,
        exhaustive_limit=8,
        exploration=0.0,
    )
    assert non_basic.actions_for(1) == (0,)
    assert non_basic.choose(env, 0) == 14


def test_policy_avoids_unaffordable_actions_and_does_not_mutate_env():
    env = NPlayerEnv(3)
    env.qi[:] = [0, 0, 0]
    before = _snapshot(env)
    policy = NPlayerAIPolicy(
        actions=BASE_ACTIONS,
        samples=16,
        exhaustive_limit=64,
        exploration=0.25,
    )

    np.random.seed(123)
    for _ in range(20):
        action = policy.choose(env, 0)
        assert action in (0, 1), action
    assert _snapshot(env) == before


def test_policy_opens_with_energy_for_every_ai():
    # 0 气时七星严格优于小防；即使探索概率拉满，也不应该随机出小防。
    for n in (2, 3, 4, 5):
        for seed in range(50):
            np.random.seed(seed)
            env = NPlayerEnv(n)
            policy = NPlayerAIPolicy(
                actions=BASE_ACTIONS,
                samples=16,
                exhaustive_limit=64,
                exploration=1.0,
            )
            assert [policy.choose(env, player) for player in env.alive] == [0] * n


def test_policy_prefers_guaranteed_win_even_with_exploration_enabled():
    env = NPlayerEnv(2)
    env.qi[:] = [1, 1]
    policy = NPlayerAIPolicy(
        actions=BASE_ACTIONS,
        opponent_actions={1: (0,)},  # 对手只会七星
        samples=8,
        exhaustive_limit=16,
        exploration=1.0,  # 即使探索概率 100%，确定的最终胜利也不应放过
    )
    action = policy.choose(env, 0)
    assert action == 2  # 光波击败七星，直接成为最终胜者


def test_policy_handles_base_mark_shortage():
    env = NPlayerEnv(2)
    env.qi[:] = [1, 1]
    policy = NPlayerAIPolicy(
        actions=(18, 1),
        samples=8,
        exhaustive_limit=16,
        exploration=0.0,
    )
    # 18 七零八落缺少 17 印记时不可支付，只有小防可选。
    assert policy.choose(env, 0) == 1

    only_self_destruct = NPlayerAIPolicy(
        actions=(18,),
        samples=4,
        exhaustive_limit=8,
        exploration=0.0,
    )
    env2 = NPlayerEnv(2)
    env2.qi[:] = [1, 1]
    assert only_self_destruct.choose(env2, 0) == 18


def test_round_value_normalizes_opponent_count_and_resources():
    # 同一对手状态重复出现在不同人数里时，评分尺度不应该随人数变大。
    for n in (2, 3):
        env = NPlayerEnv(n)
        env.qi[:] = [0] + [5] * (n - 1)
        actions = {0: 0}
        actions.update({player: 1 for player in range(1, n)})
        result = env.step(actions)
        assert result.outcome == 'no_edge_continue'
        value = NPlayerAIPolicy._round_value(env, result, 0)
        assert round(value, 6) == -11.5

        marked_env = NPlayerEnv(n)
        marked_result = marked_env.step(
            {player: 11 for player in range(n)}
        )
        assert marked_result.outcome == 'no_edge_continue'
        marked_value = NPlayerAIPolicy._round_value(
            marked_env, marked_result, 0
        )
        assert round(marked_value, 6) == -32.95


def _mean_candidate_scores(n, qis):
    env = NPlayerEnv(n)
    env.qi[:] = qis
    policy = NPlayerAIPolicy(actions=BASE_ACTIONS, exploration=0.0)
    opponents, samples = policy._opponent_samples(env, 0)
    candidates = _candidate_actions(
        policy.actions, env.qi[0], env.signals[0]
    )
    scores = {}
    values = {}
    for action in candidates:
        action_values = []
        for sample in samples:
            simulated = _clone_env(env)
            selected = {0: action}
            selected.update(zip(opponents, sample))
            result = simulated.step(selected)
            action_values.append(
                NPlayerAIPolicy._round_value(simulated, result, 0)
            )
        values[action] = action_values
        scores[action] = sum(action_values) / len(action_values)
    kept = NPlayerAIPolicy._prune_dominated(candidates, values)
    return policy, scores, kept


def test_policy_balances_attack_and_guard():
    # 只有自己有 1 气时，七星和光波的概率应接近。
    policy, scores, kept = _mean_candidate_scores(
        5, [1, 0, 0, 0, 0]
    )
    assert kept == (0, 2)
    gap = scores[0] - scores[2]
    p_energy = 1 / (1 + math.exp(-gap / policy.temperature))
    assert 0.45 < p_energy < 0.55

    # 全员 1 气时，小防要优于光波。
    _, scores, kept = _mean_candidate_scores(5, [1] * 5)
    assert kept == (0, 1, 2)
    assert scores[1] > scores[2]
    assert scores[1] > scores[0]


def test_policy_can_play_multiple_rounds_with_basic_actions():
    env = NPlayerEnv(4)
    policy = NPlayerAIPolicy(
        actions=BASE_ACTIONS,
        samples=24,
        exhaustive_limit=128,
        exploration=0.2,
    )
    np.random.seed(2027)
    for _ in range(20):
        if env.is_over:
            break
        before = _snapshot(env)
        actions = {
            player: policy.choose(env, player)
            for player in env.alive
        }
        assert set(actions.values()) <= set(BASE_ACTIONS)
        # 策略选择本身不能改变环境；真正的 step 才推进状态。
        assert _snapshot(env) == before
        env.step(actions)


def main():
    for test in (
        test_policy_supports_all_normal_actions_by_default,
        test_policy_avoids_unaffordable_actions_and_does_not_mutate_env,
        test_policy_opens_with_energy_for_every_ai,
        test_policy_prefers_guaranteed_win_even_with_exploration_enabled,
        test_policy_handles_base_mark_shortage,
        test_round_value_normalizes_opponent_count_and_resources,
        test_policy_balances_attack_and_guard,
        test_policy_can_play_multiple_rounds_with_basic_actions,
    ):
        test()
    print(
        'NPLAYER AI TESTS OK: '
        '全招式支持 / 自爆保护 / 不修改环境 / 确定胜利 / 印记不足 / '
        '攻防平衡 / 连续对局'
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
