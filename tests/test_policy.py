# -*- coding: utf-8 -*-
"""AI 策略回归（无需 pytest）。

运行：python tests/test_policy.py
"""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np  # noqa: E402

from seven_stars import policy  # noqa: E402
from seven_stars.agent import agent_with_fixed_policy  # noqa: E402
from seven_stars.level_config.level import Level  # noqa: E402
from seven_stars.player.model import Player  # noqa: E402
from seven_stars.player.state import PlayerState  # noqa: E402


def test_profiles_and_spelling():
    expected = {
        'policy0', 'policy1', 'policy2', 'policy3', 'policy4', 'policy5',
        'policy6', 'policy7', 'policy8', 'policy9', 'policy_sky_horse',
        'policy_knife', 'policy_dragon',
    }
    assert set(policy.POLICY_ACTIONS) == expected
    for name in expected:
        strategy = getattr(policy, name)
        assert callable(strategy)
        assert strategy.actions == policy.POLICY_ACTIONS[name]
        action, text = strategy(2, 1, 0, 0, {}, {}, (0, 1, 2, 3, 4, 5))
        assert action in policy.VALID_ACTION_IDS
        assert text is None or '出战招式' not in text


def test_series_profiles_use_series_attacks():
    for name, actions in policy.POLICY_ACTIONS.items():
        if name == 'policy0':
            assert 2 in actions and 4 in actions
        else:
            assert 2 not in actions and 4 not in actions, name


def test_both_sides_no_qi_uses_energy():
    for probability in (0, 1):
        for _ in range(10):
            action, _ = policy.policy0(0, 0, 1, probability, {}, {}, (0, 1, 2, 3, 4, 5))
            assert action == 0
        for _ in range(10):
            action, text = policy.policy0(0, 0, 0, probability, {}, {}, (0, 1, 2, 3, 4, 5))
            assert action == 0
            assert text is None


def test_immediate_win_is_taken_when_reading():
    for _ in range(20):
        action, _ = policy.policy0(1, 0, 0, 1, {}, {}, (0, 1, 2, 3, 4, 5))
        assert action == 2  # 光波击败玩家的七星（能量）


def test_without_reading_does_not_see_current_action():
    for seed in range(200):
        np.random.seed(seed)
        first, _ = policy.policy0(1, 0, 0, 0, {}, {}, (0, 1, 2, 3, 4, 5))
        np.random.seed(seed)
        second, _ = policy.policy0(1, 0, 2, 0, {}, {}, (0, 1, 2, 3, 4, 5))
        assert first == second


def test_guaranteed_win_is_taken_without_reading():
    # 玩家当前只装备七星（且气为 0），光波对七星必胜
    action, _ = policy.policy0(1, 0, 0, 0, {}, {}, (0,))
    assert action == 2


def test_guard_drain_kill():
    # 玩家 0 气出小防；AI 用带吸气的攻击可直接把其气打到负数
    for _ in range(20):
        action, _ = policy.policy0(3, 0, 1, 1, {}, {}, (0, 1, 2, 3, 4, 5))
        assert action in (3, 4)


def test_higher_energy_gain_preferred():
    # 临时策略同时拥有七星（+1）和金碗（+5），应选择加气更多的金碗
    strategy = policy._make_policy('test_energy', (0, 1, 23))
    for _ in range(20):
        action, _ = strategy(0, 0, 1, 1, {22: 3}, {}, (0, 1))
        assert action == 23


def test_not_fully_deterministic():
    seen = set()
    np.random.seed(123)
    for _ in range(80):
        action, _ = policy.policy3(3, 0, 0, 1, {}, {}, (0, 1, 2, 3, 4, 5))
        seen.add(action)
    assert len(seen) > 1
    assert seen <= {3, 9, 10}  # 都是对七星必胜的攻击，随机挑一个


def test_hardguard_and_small_guard_dominance():
    # 玩家没有剁：小防被羊角严格支配，不能因为随机再出现。
    seen = set()
    for seed in range(200):
        np.random.seed(seed)
        action, _ = policy.policy4(
            0, 1, 0, -1, {}, {}, (0, 1, 2, 3, 4, 5),
        )
        seen.add(action)
    assert 1 not in seen
    assert 11 in seen

    # 玩家有剁时，羊角存在被剁击破的风险，小防应占主导。
    counts = Counter()
    for seed in range(200):
        np.random.seed(seed)
        action, _ = policy.policy4(
            0, 1, 0, -1, {}, {}, (0, 1, 2, 3, 4, 5, 13),
        )
        counts[action] += 1
    assert counts[1] > counts[11]

    # 三角同理：没有光波等克招时压过小防。
    seen = set()
    for seed in range(200):
        np.random.seed(seed)
        action, _ = policy.policy6(0, 1, 0, -1, {}, {}, (0, 1, 6))
        seen.add(action)
    assert 1 not in seen
    assert 17 in seen


def test_normal_distribution_includes_energy():
    # 当前存档的典型出战阵容：玩家 2 气、AI 0 气、AI 有三角。
    # 七星是风险招，但必须通过正常 softmax 分布以低概率出现，而不是独立抽取分支。
    loadout = (0, 1, 19, 3, 20, 5, 8, 15, 16, 27)
    assert not hasattr(policy, 'EXPLORATION_RATE')
    assert not hasattr(policy, '_choose_prediction')

    counts = Counter()
    for seed in range(1000):
        np.random.seed(seed)
        action, _ = policy.policy6(0, 2, 0, 0, {}, {}, loadout)
        counts[action] += 1
    assert 250 < counts[0] < 500  # 七星现在是正常候选中的主要选项之一
    assert counts[1] > 0 and counts[17] > 0
    assert 450 < counts[17] < 600

    # 未读招时不能读取玩家本回合的实际攻击，七星仍按预测分布出现。
    counts = Counter()
    for seed in range(300):
        np.random.seed(seed)
        action, _ = policy.policy6(0, 2, 6, 0, {}, {}, (0, 1, 2, 3, 4, 5))
        counts[action] += 1
    assert counts[0] > 0

    # 读招命中且玩家本回合直接攻击能击败七星时，七星会被即时失败保护排除。
    counts = Counter()
    for seed in range(300):
        np.random.seed(seed)
        action, _ = policy.policy6(0, 2, 6, 1, {}, {}, (0, 1, 2, 3, 4, 5))
        counts[action] += 1
    assert counts[0] == 0


def test_no_loadout_broadcast():
    for probability in (0, 1):
        _, text = policy.policy0(3, 1, 0, probability, {}, {}, (0, 1, 2, 3, 4, 5))
        if text is not None:
            assert text.startswith('AI使用了变手, ')


def test_loadout_changes_choice_without_broadcast():
    # 玩家有 1 气，当前出光波。若装备里有青龙（19），AI 未读招时
    # 会降低光波这种会被青龙击败的招式的权重。
    first = Counter()
    second = Counter()
    for seed in range(200):
        np.random.seed(seed)
        action, text = policy.policy0(
            1, 1, 2, 0, {11: 2, 26: 1}, {19: 4}, (0, 1, 2, 3, 4, 5),
        )
        first[action] += 1
        assert text is None
        np.random.seed(seed)
        action, text = policy.policy0(
            1, 1, 2, 0, {11: 2, 26: 1}, {19: 4}, (0, 1, 2, 3, 4, 5, 19),
        )
        second[action] += 1
        assert text is None
    assert first[2] > second[2]  # 玩家带青龙后，AI 明显减少了会被青龙击败的光波


def test_agent_and_level_pass_loadout():
    class CapturePolicy:
        def __init__(self):
            self.seen = None

        def __call__(self, s1, s2, a2, P, f1, f2, enemy_actions=None):
            self.seen = enemy_actions
            return 0, None

    capture = CapturePolicy()
    agent = agent_with_fixed_policy(capture)
    agent.take_action(0, 0, 0, 0, {}, {}, (0, 2, 3))
    assert capture.seen == (0, 2, 3)

    class RecordingAgent:
        def __init__(self):
            self.enemy_actions = None

        def take_action(self, s1, s2, a1, p, f1, f2, enemy_actions=None):
            self.enemy_actions = enemy_actions
            return 2, None

    from seven_stars import ui

    player = Player(PlayerState())
    player.set_slot(1, 2)  # 把 1 号槽的小防换成光波
    recording = RecordingAgent()
    original_input = ui.input
    ui.input = lambda choices, prompt='': 0  # 七星
    try:
        Level(player, [], lambda: None).fight(recording, p=0)
    finally:
        ui.input = original_input

    assert recording.enemy_actions == player.equipped_actions
    assert player.equipped_actions == (0, 2, 2, 3, 4, 5)


def test_backup_exists():
    backup = ROOT / 'src' / 'seven_stars' / 'policy_legacy.py'
    assert backup.is_file()


def main():
    for test in (
        test_profiles_and_spelling,
        test_series_profiles_use_series_attacks,
        test_both_sides_no_qi_uses_energy,
        test_immediate_win_is_taken_when_reading,
        test_without_reading_does_not_see_current_action,
        test_guaranteed_win_is_taken_without_reading,
        test_guard_drain_kill,
        test_higher_energy_gain_preferred,
        test_not_fully_deterministic,
        test_hardguard_and_small_guard_dominance,
        test_normal_distribution_includes_energy,
        test_no_loadout_broadcast,
        test_loadout_changes_choice_without_broadcast,
        test_agent_and_level_pass_loadout,
        test_backup_exists,
    ):
        test()
    print('POLICY TESTS OK: 策略表 / 读招 / 未读不读取当前出招 / 保命 / 加气 / 支配过滤 / 正常概率分布 / 招式传递')


if __name__ == '__main__':
    main()
