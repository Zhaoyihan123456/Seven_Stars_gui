# -*- coding: utf-8 -*-
"""AI 策略回归：统一签名、旧版行为兼容、出战招式适配（无需 pytest）。

运行：python tests/test_policy.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np  # noqa: E402

import seven_stars.policy as policy  # noqa: E402
import seven_stars.policy_legacy as legacy  # noqa: E402
from seven_stars.agent import agent_with_fixed_policy  # noqa: E402
from seven_stars.level_config.level import Level  # noqa: E402
from seven_stars.player.model import Player  # noqa: E402
from seven_stars.player.state import PlayerState  # noqa: E402


def _policies():
    return [
        'policy0', 'policy1', 'policy2', 'policy_sky_horse', 'policy3',
        'policy4', 'policy_kinfe', 'policy5', 'policy6', 'policy7',
        'policy8', 'policy_dragon', 'policy9',
    ]


def _normalize_text(text):
    if text is None:
        return None
    return text.replace('对方使用了变手', 'AI使用了变手')


def test_legacy_equivalence():
    """不传入玩家出战列表时，新旧策略的输出应一致。"""
    states = []
    for s1 in (0, 1, 2, 3, 4, 6):
        for s2 in (0, 1, 2, 3, 4, 5):
            for a2 in (0, 1, 2, 5, 17, 19, 26):
                for probability in (0, 0.3, 1):
                    states.append((
                        s1, s2, a2, probability,
                        {11: 5, 17: 2, 19: 1, 26: 1},
                        {2: 1, 13: 3, 17: 1, 19: 1},
                    ))

    for name in _policies():
        new_policy = getattr(policy, name)
        old_policy = getattr(legacy, name)
        for index, state in enumerate(states):
            np.random.seed(index % 97)
            new_action, new_text = new_policy(*state, enemy_actions=None)
            np.random.seed(index % 97)
            old_action, old_text = old_policy(*state)
            assert new_action == old_action, (name, state, new_action, old_action)
            assert _normalize_text(new_text) == _normalize_text(old_text), (
                name, state, new_text, old_text
            )


def test_fractional_enemy_cost_is_safe():
    """玩家用剁（0.2 费）后，旧版会算出 2.2 这种非法招式 id；新版应规整成合法 id。"""
    action, text = policy.policy_sky_horse(5, 0, 13, 1, {}, {})
    assert action in policy.VALID_ACTION_IDS
    assert isinstance(action, int)
    assert text is not None


def _with_basic_action(action, callback):
    original = policy.basic_policy
    policy.basic_policy = lambda s1, s2: action
    try:
        return callback()
    finally:
        policy.basic_policy = original


def test_loadout_aggression_without_small_guard():
    # 玩家没有小防：原本要出小防时，AI 改为出攻击招式
    loadout = (0, 2, 3, 4, 5)
    action, text = _with_basic_action(
        1, lambda: policy.policy0(3, 1, 0, 0, {}, {}, loadout),
    )
    assert action in policy.POLICY_ATTACK_POOLS['policy0'], action
    assert action != 1
    assert text and '出战招式' in text


def test_loadout_keeps_small_guard_when_available():
    loadout = (0, 1, 2, 3, 4, 5)
    action, _text = _with_basic_action(
        1, lambda: policy.policy0(3, 1, 0, 0, {}, {}, loadout),
    )
    assert action == 1


def test_loadout_exploits_hard_guard():
    # 玩家装备三角；光波是三角的克制招式，AI 原本要出小防时改为光波
    loadout = (0, 1, 2, 3, 4, 5, 17)
    action, _text = _with_basic_action(
        1, lambda: policy.policy0(1, 0, 0, 0, {}, {}, loadout),
    )
    assert action == 2


def test_loadout_avoids_magic_fire():
    # 玩家有魔火且付得起：AI 不再出会被魔火击穿的小防
    loadout = (1, 15)
    action, _text = _with_basic_action(
        1, lambda: policy.policy0(1, 3, 0, 0, {}, {}, loadout),
    )
    assert action != 1


def test_loadout_avoids_exposed_energy():
    # 玩家有可支付的光波：AI 的七星（energy）会被攻击直接击败，改为安全动作
    loadout = (0, 1, 2, 3, 4, 5)
    action, _text = _with_basic_action(
        0, lambda: policy.policy0(1, 1, 0, 0, {}, {}, loadout),
    )
    assert action != 0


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
            return 2, None  # 光波

    from seven_stars import ui

    player = Player(PlayerState())
    player.set_slot(1, 2)  # 把 1 号槽的小防换成光波
    recording = RecordingAgent()
    original_input = ui.input
    ui.input = lambda choices, prompt='': 0  # 七星，一回合结束
    try:
        Level(player, [], lambda: None).fight(recording, p=0)
    finally:
        ui.input = original_input

    assert recording.enemy_actions == player.equipped_actions
    assert player.equipped_actions == (0, 2, 2, 3, 4, 5)


def test_all_policies_handle_loadout():
    loadout = (0, 1, 2, 3, 4, 5, 15, 17)
    for name in _policies():
        action, _text = getattr(policy, name)(
            3, 2, 4, 1, {17: 2, 19: 1, 26: 1}, {17: 1, 19: 1}, loadout,
        )
        assert action in policy.VALID_ACTION_IDS, (name, action)

    agent = agent_with_fixed_policy(policy.policy0)
    action, _text = agent.take_action(3, 2, 4, 0, {}, {}, loadout)
    assert action in policy.VALID_ACTION_IDS


def test_backup_exists():
    backup = ROOT / 'src' / 'seven_stars' / 'policy_legacy.py'
    assert backup.is_file()
    assert 'def change(' in backup.read_text(encoding='utf-8')


def main():
    for test in (
        test_legacy_equivalence,
        test_fractional_enemy_cost_is_safe,
        test_loadout_aggression_without_small_guard,
        test_loadout_keeps_small_guard_when_available,
        test_loadout_exploits_hard_guard,
        test_loadout_avoids_magic_fire,
        test_loadout_avoids_exposed_energy,
        test_agent_and_level_pass_loadout,
        test_all_policies_handle_loadout,
        test_backup_exists,
    ):
        test()
    print('POLICY TESTS OK: 旧版兼容 / 小防缺失 / 硬防克制 / 魔火 / 能量安全 / 出战传递')


if __name__ == '__main__':
    main()
