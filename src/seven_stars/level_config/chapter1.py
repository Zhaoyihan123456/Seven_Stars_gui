# -*- coding: utf-8 -*-
"""第 1 章（第 1–10 关）的关卡数据。

每一关 = 回合列表 + 首通奖励 + 重复通关奖励；
执行逻辑见 `level_config/level.py` 的 `run_spec`，数据结构见 `spec.py`。
新增关卡只需要往 `LEVELS` 里加一条。
"""
from seven_stars.agent import agent_with_fixed_policy
from seven_stars import policy
from seven_stars.game import frozen, Lunarlander
from seven_stars import ui
from seven_stars import Display_story

from seven_stars.level_config.spec import (
    Round, LevelSpec, Reward, Say, Gold, Advance, UnlockMenu, UnlockPuzzle,
    UnlockChallenge, UnlockGame, Pass, Wait, Confirm, Run, Chance,
)


def _ai(policy_fn):
    """把策略函数包成对手对象。"""
    return agent_with_fixed_policy(policy_fn)


# =============================================================================
# 小游戏回合 / 章末剧情
# =============================================================================
def _smallgame_frozen(player):
    return frozen.run_frozen_game(6, p = 0.8)


def _smallgame_lunar(player):
    ui.print('该小游戏较难可支付50金币跳过')
    y = ui.input([('跳过 (50金币)', 'Y'), ('不跳过，开始游戏', 'N')], prompt='是否支付50金币跳过月球降落者？')
    if y == 'Y':
        if player.gold < 50: ui.print('金币不足')
        else:
            ui.print('跳过成功')
            player.gold -= 50
            return True
    return Lunarlander.run_game()


def _chapter1_end_story(player):
    Display_story.display1()


def _unlock_lunar_after(player):
    UnlockGame('月球降落者', '2', announce='解锁小游戏月球降落者！(该游戏难度较大，可以先在小游戏中进行练习)').apply(player)


# =============================================================================
# 第 1 章
# =============================================================================
LEVELS = {}

# -----------------------------------------------------------------------------
LEVELS[1] = LevelSpec(
    rounds=(
        Round('下面你要挑战的是01号AI, 你需要击败他两次来证明你的实力',
              agent=_ai(policy.policy0), p=-1),
        Round('你战胜了01号AI!, \n 01号AI表示不服, 要求再战',
              agent=_ai(policy.policy0), p=-1),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得20金币!'), Say('解锁商店'),
                  Advance(), Gold(20), UnlockMenu('商店', '4'))),
    replay=Reward((Say('恭喜通关！'), Say('获得15金币!'), Gold(15))),
)

# -----------------------------------------------------------------------------
LEVELS[2] = LevelSpec(
    rounds=(
        Round('下面你要挑战的是02号AI, 他平平无奇, 不过似乎也有一些压箱底的宝贝',
              agent=_ai(policy.policy1), p=-1),
        Round('你战胜了02号AI!, \n 02号AI表示不服, 想和你在其他游戏上比拼, 在冰湖迷宫游戏中AI有十分优异的表现',
              agent=None, p=-1, smallgame=_smallgame_frozen),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得30金币!'), Say('解锁小游戏!'),
                  Advance(), Gold(30), UnlockMenu('小游戏', '5'),
                  UnlockGame('冰湖迷宫', '1'))),
    replay=Reward((Say('恭喜通关！'), Say('获得20金币!'), Gold(20))),
)

# -----------------------------------------------------------------------------
LEVELS[3] = LevelSpec(
    rounds=(
        Round('丁波：不好! 你接下来面对的03号AI有些棘手。他之前是我的手下败将, 不过他好像学到了一点这东西，总之多加小心！',
              agent=_ai(policy.policy2), p=0.25),
        Round('你战胜了03号AI!, \n 03号AI表示不服, 并加大了变手力度！',
              agent=_ai(policy.policy2), p=0.4),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得40金币!'), Say('解锁技能！'),
                  Say('解锁试炼'), Say('(你现在可以在‘技能’界面学习《忍耐》)'),
                  UnlockChallenge('天马试炼'), Advance(), Gold(40),
                  UnlockMenu('技能', '6'), UnlockMenu('试炼', '7'))),
    replay=Reward((Say('恭喜通关！'), Say('获得20金币!'), Gold(20))),
)

# -----------------------------------------------------------------------------
LEVELS[4] = LevelSpec(
    rounds=(
        Round('丁波：不好! 你接下来面对的04号AI似乎又有了新的技能, 多加小心!',
              agent=_ai(policy.policy2), p=-1,
              skills={'无中生有': {'prob': 0.25}}),
        Round('你战胜了04号AI!, \n 04号AI表示不服, 并加大了变手和无中生有的力度!',
              agent=_ai(policy.policy2), p=-1,
              skills={'无中生有': {'prob': 0.3}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得50金币!'), Advance(), Gold(50))),
    replay=Reward((Say('恭喜通关！'), Say('获得25金币!'), Gold(25))),
)

# -----------------------------------------------------------------------------
LEVELS[5] = LevelSpec(
    rounds=(
        Round('丁波：不好! 接下的05号AI同时掌握两种技能, 多加小心!',
              agent=_ai(policy.policy2), p=0.25,
              skills={'无中生有': {'prob': 0.25}}),
        Round('你战胜了05号AI!, \n 05号AI表示不服, 并加大了变手和无中生有的力度!',
              agent=_ai(policy.policy2), p=0.4,
              skills={'无中生有': {'prob': 0.35}}),
        Round('05号AI逃到了月球上, 快去追捕他！',
              agent=None, p=0, smallgame=_smallgame_lunar),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得60金币!'),
                  Advance(), Gold(60),
                  UnlockGame('月球降落者', '2', announce='解锁小游戏月球降落者！'), Wait(2))),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30))),
    after=_unlock_lunar_after,
)

# -----------------------------------------------------------------------------
LEVELS[6] = LevelSpec(
    rounds=(
        Round('丁波： 你接下来面对的06号AI有了强势招式狗爪',
              agent=_ai(policy.policy3), p=0.25),
        Round('你战胜了06号AI!, \n 06号AI表示不服',
              agent=_ai(policy.policy3), p=0.35),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得60金币!'),
                  Say('商店解锁狗爪碎片！(商店需要刷新才会更新)'),
                  UnlockPuzzle('狗爪'),
                  UnlockChallenge('狗爪试炼', announce='解锁狗爪试炼！'),
                  Advance(), Gold(60))),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30))),
)

# -----------------------------------------------------------------------------
_LEVEL7_DROP = Chance(0.4, (Say('获得狗爪凭证1'), Pass('狗爪凭证1')), unless_pass='狗爪凭证1')

LEVELS[7] = LevelSpec(
    rounds=(
        Round('丁波： 你接下来面对的07号AI有了新的技能, 多加小心, 本关概率获得狗爪凭证1',
              agent=_ai(policy.policy3), p=0.25,
              skills={'失明诅咒': {'prob': 0.5}}),
        Round('你战胜了07号AI!, \n 07号AI表示不服, 使用永夜诅咒使你一直失明',
              agent=_ai(policy.policy3), p=0.35,
              skills={'失明诅咒': {'prob': 1.1}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得60金币!'),
                  Advance(), Gold(60), _LEVEL7_DROP)),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30), _LEVEL7_DROP)),
)

# -----------------------------------------------------------------------------
LEVELS[8] = LevelSpec(
    rounds=(
        Round('丁波： 你接下来要面对的08号AI掌握多种技能, 多加小心',
              agent=_ai(policy.policy3), p=0.25,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.25}}),
        Round('你战胜了08号AI!, \n 08号AI表示不服, 要求再战',
              agent=_ai(policy.policy3), p=0.35,
              skills={'失明诅咒': {'prob': 1.1}, '无中生有': {'prob': 0.35}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得60金币!'), Advance(), Gold(60))),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30))),
)

# -----------------------------------------------------------------------------
LEVELS[9] = LevelSpec(
    rounds=(
        Round('丁波： 你接下来要面对的09号AI有超强防具羊角',
              agent=_ai(policy.policy4), p=-1,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15}}),
        Round('你战胜了09号AI!, \n 09号AI表示不服, 要求再战',
              agent=_ai(policy.policy4), p=-1,
              skills={'失明诅咒': {'prob': 1.1}, '无中生有': {'prob': 0.2}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得70金币!'),
                  Say('商店解锁剁碎片！(商店需要刷新才会更新)'),
                  UnlockPuzzle('剁'),
                  UnlockChallenge('剁试炼', announce='解锁剁试炼！'),
                  Advance(), Gold(70))),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30))),
)

# -----------------------------------------------------------------------------
LEVELS[10] = LevelSpec(
    rounds=(
        Round('丁波： 你接下来要面对10号AI, 本关概率获得刀柄',
              agent=_ai(policy.policy4), p=-1,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15}}),
        Round('你战胜了10号AI!, \n 10号AI表示不服, 要求再战',
              agent=_ai(policy.policy4), p=0.2,
              skills={'失明诅咒': {'prob': 1.1}, '无中生有': {'prob': 0.2, 'prob_sheep': 0.2}}),
        Round('你战胜了10号AI!, \n 10号AI表示不服, 要求再战',
              agent=_ai(policy.policy4), p=0.3,
              skills={'失明诅咒': {'prob': 1.1}, '无中生有': {'prob': 0.2, 'prob_sheep': 0.4}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得80金币!'),
                  Advance(), Gold(80),
                  Confirm('进入章末剧情'), Run(_chapter1_end_story))),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30),
                   Chance(0.4, (Say('恭喜获得刀柄!!'), Pass('刀柄')), unless_pass='刀柄'))),
)
