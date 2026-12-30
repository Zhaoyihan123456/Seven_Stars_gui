# -*- coding: utf-8 -*-
"""玩家技能回归：神龙护盾的解锁、学习/升级与减益计算（无需 pytest）。

运行：python tests/test_skills.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from seven_stars import ui

ui.print = lambda *args, **kwargs: None
ui.cls = lambda: None
ui.header = lambda title: None
ui.input = lambda *args, **kwargs: 'ok'

from seven_stars.Skill import (  # noqa: E402
    SKILL,
    improve_price,
    improve_skill,
    skill,
    study_price,
    study_skill,
    success4,
    success_improve4,
    sync_skill_unlocks,
)
from seven_stars.Env import Seven_Stars_Env  # noqa: E402
from seven_stars.level_config.level import Level, add_shield_choice, dragon_break_chance  # noqa: E402
from seven_stars.player.model import Player  # noqa: E402
from seven_stars.player.state import PlayerState  # noqa: E402


def test_unlock_by_progress():
    player = Player(PlayerState())
    player.progress = 15
    sync_skill_unlocks(player)
    assert '神龙护盾' not in player.skill_info.allskill, '没通关 15 时不应解锁'

    player.progress = 16
    sync_skill_unlocks(player)
    assert player.skill_info.allskill.get('神龙护盾') == '4'

    sync_skill_unlocks(player)
    assert list(player.skill_info.allskill.values()).count('4') == 1


def test_skill_menu_unlocks():
    player = Player(PlayerState())
    player.progress = 16
    ui.input = lambda *args, **kwargs: 'Q'
    skill(player)
    assert '神龙护盾' in player.skill_info.allskill


def test_learn_and_upgrade():
    player = Player(PlayerState())
    success4(player)
    info = player.skill_info.my_skill['神龙护盾']
    assert info == {'prob': 0.3, 'level': 1, 'maxlevel': 5}

    success_improve4(player)
    assert info['level'] == 2
    assert abs(info['prob'] - 0.4) < 1e-9

    assert SKILL['4'] == '神龙护盾'
    assert study_price['4'] == 250
    assert improve_price['4'] == 80


def test_break_chance():
    player = Player(PlayerState())
    assert abs(dragon_break_chance(player, 0.6) - 0.6) < 1e-9

    player.skill_info.my_skill['神龙护盾'] = {'prob': 0.3, 'level': 1, 'maxlevel': 5}
    assert abs(dragon_break_chance(player, 0.6) - 0.3) < 1e-9

    player.skill_info.my_skill['神龙护盾']['prob'] = 0.5
    assert abs(dragon_break_chance(player, 0.8) - 0.3) < 1e-9

    # 直接相减，减成负数就不会触发
    assert dragon_break_chance(player, 0.4) < 0

    # 被「禁用技能」时护盾不生效
    assert abs(dragon_break_chance(player, 0.6, use_skill=False) - 0.6) < 1e-9


def test_level15_unlocks_skill():
    from seven_stars.level_config.chapter2 import LEVELS

    player = Player(PlayerState())
    player.progress = 15

    messages = []
    original_print = ui.print
    ui.print = lambda *args, **kwargs: messages.append(' '.join(str(a) for a in args))
    try:
        LEVELS[15].first.apply(player)
    finally:
        ui.print = original_print

    assert player.skill_info.allskill.get('神龙护盾') == '4'
    assert player.progress == 16
    assert any('神龙护盾' in message for message in messages), '首通没有播报技能解锁'


def test_shield_affects_real_fight():
    """真实 Level.fight：护盾把龙行龘龘的概率从 0.6 降到 0.3。"""

    class Agent:
        def __init__(self):
            self.calls = 0

        def take_action(self, s1, s2, a1, p, f1, f2, enemy_actions=None):
            self.calls += 1
            return 19, None  # 青龙

    import numpy as np

    original_reset = Seven_Stars_Env.reset
    original_random = np.random.random

    def boosted_reset(self):
        s1, s2, f1, f2 = original_reset(self)
        self.s2 = 10  # 避免敌方因气不足而先输
        return self.s1, self.s2, self.signal1, self.signal2

    Seven_Stars_Env.reset = boosted_reset
    ui.input = lambda *args, **kwargs: 1  # 每回合出小防
    skill_data = {'龙行龘龘': {'prob': 0.6}}

    try:
        # 没有护盾：0.4 <= 0.6，第一回合就被击碎
        np.random.random = lambda: 0.4
        player = Player(PlayerState())
        agent = Agent()
        assert Level(player, [], lambda: None).fight(agent, p=0, skill=skill_data) is False
        assert agent.calls == 1

        # 有 50% 减益：实际 0.1，0.4 抗住，第二回合 0.05 才被击碎
        np.random.random = iter([0.4, 0.05]).__next__
        player = Player(PlayerState())
        player.skill_info.my_skill['神龙护盾'] = {'prob': 0.5, 'level': 5, 'maxlevel': 5}
        agent = Agent()
        assert Level(player, [], lambda: None).fight(agent, p=0, skill=skill_data) is False
        assert agent.calls == 2
    finally:
        np.random.random = original_random
        Seven_Stars_Env.reset = original_reset


def test_shield_choice():
    player = Player(PlayerState())
    player.skill_info.my_skill['神龙护盾'] = {'prob': 0.3, 'level': 1, 'maxlevel': 5}

    # 本回合已有小防：不追加
    choices = [('小防', 1), ('光波', 2)]
    assert add_shield_choice(player, list(choices)) == choices

    # 小防不在本回合选项里：补一个 action id 1（等同小防）
    choices = [('七星', 0), ('光波', 2)]
    add_shield_choice(player, choices)
    assert ('神龙护盾', 1) in choices

    # 小防被换到 3 号槽：仍按 action id 1 补
    player.set_slot(1, 2)
    player.set_slot(3, 1)
    choices = [('七星', 0)]
    add_shield_choice(player, choices)
    assert ('神龙护盾', 1) in choices

    # 配装里没有小防：不追加
    player.set_slot(3, 2)
    choices = [('七星', 0)]
    add_shield_choice(player, choices)
    assert choices == [('七星', 0)]

    # 没学技能：不追加
    other = Player(PlayerState())
    choices = [('七星', 0)]
    add_shield_choice(other, choices)
    assert choices == [('七星', 0)]


def test_shield_choice_in_fight():
    seen = {}

    def fake_input(choices, prompt=''):
        seen['choices'] = list(choices)
        return 1  # 神龙护盾（等同小防）

    class Agent:
        def take_action(self, *args):
            return 15, None  # 魔火，小防必败

    import numpy as np

    original_random, original_choice = np.random.random, np.random.choice
    original_reset = Seven_Stars_Env.reset

    def boosted_reset(self):
        s1, s2, f1, f2 = original_reset(self)
        self.s2 = 10  # 避免敌方用魔火后自己先没气
        return self.s1, self.s2, self.signal1, self.signal2

    np.random.random = lambda: 0.0
    np.random.choice = lambda n, size, replace=False: np.array([1])  # 封印小防
    Seven_Stars_Env.reset = boosted_reset
    ui.input = fake_input
    try:
        player = Player(PlayerState())
        player.skill_info.my_skill['神龙护盾'] = {'prob': 0.3, 'level': 1, 'maxlevel': 5}
        result = Level(player, [], lambda: None).fight(
            Agent(), p=0, skill={'招式封印': {'prob': 1.0, 'num': 1}}
        )
    finally:
        np.random.random, np.random.choice = original_random, original_choice
        Seven_Stars_Env.reset = original_reset

    assert result is False
    assert ('神龙护盾', 1) in seen['choices']
    assert ('小防', 1) not in seen['choices']


def test_study_menu_filters_learned():
    player = Player(PlayerState())
    player.skill_info.allskill = {'忍耐': '1', '天马回收': '2'}
    player.skill_info.my_skill['忍耐'] = {'prob': 0.15, 'level': 1, 'maxlevel': 4}

    seen = []
    ui.input = lambda choices, prompt='': (seen.append(list(choices)), 'Q')[1]
    study_skill(player, player.skill_info)

    labels = [label for label, _ in seen[0]]
    assert labels == ['天马回收', '退出'], labels


def test_upgrade_menu_filters_full_and_unlearned():
    player = Player(PlayerState())
    player.skill_info.allskill = {'忍耐': '1', '天马回收': '2', '旌旗': '3'}
    player.skill_info.my_skill['忍耐'] = {'prob': 0.3, 'level': 2, 'maxlevel': 4}
    player.skill_info.my_skill['旌旗'] = {'prob': 0.2, 'level': 3, 'maxlevel': 3}

    seen = []
    ui.input = lambda choices, prompt='': (seen.append(list(choices)), 'Q')[1]
    improve_skill(player, player.skill_info)

    labels = [label for label, _ in seen[0]]
    assert labels == ['忍耐', '退出'], labels


def test_skill_menus_when_empty():
    player = Player(PlayerState())
    player.skill_info.allskill = {'忍耐': '1'}
    player.skill_info.my_skill['忍耐'] = {'prob': 0.3, 'level': 4, 'maxlevel': 4}

    seen = []
    ui.input = lambda choices, prompt='': (seen.append(list(choices)), 'ok')[1]

    study_skill(player, player.skill_info)
    assert seen[-1] == [('返回', 'ok')], '没有可学习技能时应直接显示返回'

    improve_skill(player, player.skill_info)
    assert seen[-1] == [('返回', 'ok')], '没有可升级技能时应直接显示返回'


def main():
    for test in (test_unlock_by_progress, test_skill_menu_unlocks,
                 test_learn_and_upgrade, test_break_chance,
                 test_level15_unlocks_skill, test_shield_choice,
                 test_shield_choice_in_fight, test_shield_affects_real_fight,
                 test_study_menu_filters_learned,
                 test_upgrade_menu_filters_full_and_unlearned,
                 test_skill_menus_when_empty):
        test()
    print('SKILL TESTS OK: 解锁 / 首通播报 / 学习 / 升级 / 减益 / 护盾选项 / 菜单过滤 / 真实战斗')
    return 0


if __name__ == '__main__':
    sys.exit(main())
