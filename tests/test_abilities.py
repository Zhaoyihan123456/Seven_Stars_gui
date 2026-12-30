# -*- coding: utf-8 -*-
"""敌方能力「招式封印」回归（无需 pytest）。

运行：python tests/test_abilities.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np

from seven_stars import ui
from seven_stars.level_config.level import Level, seal_choices
from seven_stars.player.model import Player
from seven_stars.player.state import PlayerState

ui.print = lambda *args, **kwargs: None
ui.cls = lambda: None
ui.header = lambda title: None


def _patch_rng(roll=0.0, indexes=(0, 1)):
    np.random.random = lambda: roll
    np.random.choice = lambda n, size, replace=False: np.array(indexes[:size])


def test_seal_choices_unit():
    choices = [('七星', 0), ('小防', 1), ('光波', 2), ('六线', 3), ('点金手', 4), ('踏', 5)]
    skill = {'招式封印': {'prob': 1.0, 'num': 2}}

    _patch_rng(0.0, (0, 1))
    result, count = seal_choices(skill, list(choices))
    assert count == 2
    assert len(result) == 4
    assert {value for _, value in result} == {2, 3, 4, 5}

    # 概率不触发
    _patch_rng(0.99, (0, 1))
    result, count = seal_choices({'招式封印': {'prob': 0.3, 'num': 2}}, list(choices))
    assert count == 0 and len(result) == 6

    # num 超过可用数量时，至少保留 1 个
    _patch_rng(0.0, tuple(range(6)))
    result, count = seal_choices({'招式封印': {'prob': 1.0, 'num': 99}}, list(choices))
    assert count == 5 and len(result) == 1

    # 只有一个选项时无法封印
    result, count = seal_choices(skill, [('七星', 0)])
    assert count == 0 and len(result) == 1


def test_seal_in_real_fight():
    logs = []
    seen = {}

    def fake_print(*args, **kwargs):
        logs.append(' '.join(str(a) for a in args))

    def fake_input(choices, prompt=''):
        seen['choices'] = list(choices)
        return 2  # 光波：0 气出 1 费招，直接判负，保证只打一回合

    class Agent:
        def __init__(self):
            self.calls = 0

        def take_action(self, s1, s2, a1, p, f1, f2, enemy_actions=None):
            self.calls += 1
            return 1, None  # 小防

    ui.print = fake_print
    ui.input = fake_input
    _patch_rng(0.0, (0, 1))
    player = Player(PlayerState())
    level = Level(player, [], lambda: None)

    result = level.fight(Agent(), p=0, skill={'招式封印': {'prob': 1.0, 'num': 2}})

    assert result is False
    assert len(seen['choices']) == 4, '本回合可选招式应少 2 个'
    text = '\n'.join(logs)
    assert '招式封印' in text
    assert '2个' in text


def main():
    original_random = np.random.random
    original_choice = np.random.choice
    try:
        test_seal_choices_unit()
        test_seal_in_real_fight()
    finally:
        np.random.random = original_random
        np.random.choice = original_choice
    print('ABILITY TESTS OK: 招式封印 概率 / 个数 / 至少保留一个 / 真实战斗')
    return 0


if __name__ == '__main__':
    sys.exit(main())
