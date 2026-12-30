# -*- coding: utf-8 -*-
"""第 2 章（第 11–16 关）的关卡数据。

第 17–20 关尚未实现，故不放进 `LEVELS`：`mainline` 取不到时会直接返回，
表现与改造前的空函数一致。
"""
from seven_stars.agent import agent_with_fixed_policy
from seven_stars import policy

from seven_stars.level_config.spec import (
    Round, LevelSpec, Reward, Say, Gold, Advance, UnlockMenu, UnlockPuzzle,
    UnlockSkill, Tokens, Chance,  UnlockChallenge, UnlockGame, Pass, Wait, Confirm, Run
)
from seven_stars import Display_story


def _ai(policy_fn):
    """把策略函数包成对手对象。"""
    return agent_with_fixed_policy(policy_fn)

def _chapter2_end_story(player):
    Display_story.display2()

# =============================================================================
# 第 2 章
# =============================================================================
LEVELS = {}

# -----------------------------------------------------------------------------
LEVELS[11] = LevelSpec(
    rounds=(
        Round('丁波： 你接下来面对的AI有了传说中的青龙',
              agent=_ai(policy.policy5), p=0,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy5), p=0.2,
              skills={'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.2}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得70金币!'), Say('解锁神龙转盘！'),
                  UnlockMenu('神龙转盘', '8'), Say('恭喜获得神龙令1个'),
                  Tokens('神龙令', 1), Advance(), Gold(70))),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30),
                   Chance(0.2, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)

# -----------------------------------------------------------------------------
LEVELS[12] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI青龙使用的出神入化, 概率击碎你的小防',
              agent=_ai(policy.policy5), p=0.2,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15},
                      '龙行龘龘': {'prob': 0.4}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy5), p=0.3,
              skills={'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.2},
                      '龙行龘龘': {'prob': 0.5}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得70金币!'),
                  Say('商店解锁青龙碎片！(商店需要刷新才会更新)'),
                  UnlockPuzzle('青龙'), Say('恭喜获得神龙令1个'),
                  Tokens('神龙令', 1), Advance(), Gold(70))),
    replay=Reward((Say('恭喜通关！'), Say('获得40金币!'), Gold(40),
                   Chance(0.25, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)

# -----------------------------------------------------------------------------
LEVELS[13] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI有强力防具三角，只有青龙和光波才能击碎它',
              agent=_ai(policy.policy6), p=0.1,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.1},
                      '龙行龘龘': {'prob': 0.4}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy6), p=0.3,
              skills={'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.2},
                      '龙行龘龘': {'prob': 0.5}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得80金币!'), Say('恭喜获得神龙令2个'),
                  Tokens('神龙令', 2), Advance(), Gold(80))),
    replay=Reward((Say('恭喜通关！'), Say('获得40金币!'), Gold(40),
                   Chance(0.35, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)

# -----------------------------------------------------------------------------
LEVELS[14] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI可以凭空变出三角印记',
              agent=_ai(policy.policy6), p=0.1,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.1, 'triangle': 0.2},
                      '龙行龘龘': {'prob': 0.3}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy6), p=0.3,
              skills={'失明诅咒': {'prob': 1.1}, '无中生有': {'prob': 0.15, 'triangle': 0.4},
                      '龙行龘龘': {'prob': 0.5}}),
        Round('你战胜了AI!, \n AI还是不服',
              agent=_ai(policy.policy6), p=0.35,
              skills={'失明诅咒': {'prob': 1.1}, '无中生有': {'prob': 0.2, 'triangle': 0.4},
                      '龙行龘龘': {'prob': 0.6}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得80金币!'), Say('恭喜获得神龙令2个'),
                  Tokens('神龙令', 2), Advance(), Gold(80))),
    replay=Reward((Say('恭喜通关！'), Say('获得40金币!'), Gold(40),
                   Chance(0.35, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)

# -----------------------------------------------------------------------------
LEVELS[15] = LevelSpec(
    rounds=(
        Round('丁波： 你接下来面对的AI有了传说中的赤龙',
              agent=_ai(policy.policy7), p=0.1,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15},
                      '龙行龘龘': {'prob': 0.3}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy7), p=0.3,
              skills={'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.20},
                      '龙行龘龘': {'prob': 0.5}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得70金币!'), Say('恭喜获得神龙令1个'),
                  Say('解锁技能——神龙护盾！(可在「技能」界面学习)'),
                  Tokens('神龙令', 1), UnlockSkill('神龙护盾', '4'), Advance(), Gold(70))),
    replay=Reward((Say('恭喜通关！'), Say('获得30金币!'), Gold(30),
                   Chance(0.2, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)

# -----------------------------------------------------------------------------
LEVELS[16] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI赤龙使用的出神入化, 龙息打空了概率返还气',
              agent=_ai(policy.policy7), p=0.1,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15},
                      '龙行龘龘': {'prob': 0.3}, '龙息回收': {'prob': 0.5}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy7), p=0.3,
              skills={'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.20},
                      '龙行龘龘': {'prob': 0.5}, '龙息回收': {'prob': 0.8}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得70金币!'),
                  Say('商店解锁赤龙碎片！(商店需要刷新才会更新)'),
                  UnlockPuzzle('赤龙'), Say('恭喜获得神龙令2个'),
                  Tokens('神龙令', 2), Advance(), Gold(70))),
    replay=Reward((Say('恭喜通关！'), Say('获得40金币!'), Gold(40),
                   Chance(0.25, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)
# -----------------------------------------------------------------------------
LEVELS[17] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI拥有赤龙和三角',
              agent=_ai(policy.policy8), p=0.1,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15, 'triangle': 0.2},
                      '龙行龘龘': {'prob': 0.3}, '龙息回收': {'prob': 0.5}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy8), p=0.3,
              skills={'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.2, 'triangle': 0.3},
                      '龙行龘龘': {'prob': 0.5}, '龙息回收': {'prob': 0.8}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得70金币!'),
                  Say('恭喜获得神龙令2个'),
                  Tokens('神龙令', 2), Advance(), Gold(70))),
    replay=Reward((Say('恭喜通关！'), Say('获得40金币!'), Gold(40),
                   Chance(0.25, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)

# -----------------------------------------------------------------------------
LEVELS[18] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI使用赤龙和三角炉火纯青',
              agent=_ai(policy.policy8), p=0.2,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15, 'triangle': 0.25},
                      '龙行龘龘': {'prob': 0.3}, '龙息回收': {'prob': 0.5}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy8), p=0.35,
              skills={'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.2, 'triangle': 0.45},
                      '龙行龘龘': {'prob': 0.8}, '龙息回收': {'prob': 0.9}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得70金币!'),
                  Say('恭喜获得神龙令2个'),
                  Say('恭喜解锁神龙试炼！'), UnlockChallenge('神龙试炼', announce='解锁神龙试炼！'),
                  Tokens('神龙令', 2), Advance(), Gold(70))),
    replay=Reward((Say('恭喜通关！'), Say('获得40金币!'), Gold(40),
                   Chance(0.35, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)

# -----------------------------------------------------------------------------
LEVELS[19] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI可以随机封印你的招式, 十分棘手',
              agent=_ai(policy.policy8), p=0.15,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15, 'triangle': 0.25},
                      '龙行龘龘': {'prob': 0.3}, '龙息回收': {'prob': 0.5}, '招式封印': {'prob': 0.3, 'num': 2}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy8), p=0.3,
              skills={'失明诅咒': {'prob': 0.8, 'strong': 0.3}, '无中生有': {'prob': 0.2, 'triangle': 0.35},
                      '龙行龘龘': {'prob': 0.5}, '龙息回收': {'prob': 0.8}, '招式封印': {'prob': 0.5, 'num': 3}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得80金币!'),
                  Say('恭喜获得神龙令2个'),
                  Tokens('神龙令', 2), Advance(), Gold(80))),
    replay=Reward((Say('恭喜通关！'), Say('获得40金币!'), Gold(40),
                   Chance(0.5, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)
# -----------------------------------------------------------------------------
LEVELS[20] = LevelSpec(
    rounds=(
        Round('丁波： 接下来的AI十分强大, 我也不清楚他有多少底牌, 你必须小心应对',
              agent=_ai(policy.policy9), p=0.15,
              skills={'失明诅咒': {'prob': 0.5}, '无中生有': {'prob': 0.15, 'triangle': 0.25},
                      '龙行龘龘': {'prob': 0.3}, '龙息回收': {'prob': 0.5}, '招式封印': {'prob': 0.3, 'num': 2}}),
        Round('你战胜了AI!, \n AI表示不服',
              agent=_ai(policy.policy9), p=0.3,
              skills={'失明诅咒': {'prob': 0.8, 'strong': 0.3}, '无中生有': {'prob': 0.2, 'triangle': 0.35},
                      '龙行龘龘': {'prob': 0.5}, '龙息回收': {'prob': 0.8}, '招式封印': {'prob': 0.5, 'num': 3}}),
    ),
    first=Reward((Say('******恭喜首通!******'), Say('获得120金币!'),
                  Say('恭喜获得神龙令3个'),
                  Say('之后可以花费金币在神龙转盘中抽取各种奖励！'),
                  Tokens('神龙令', 3), Advance(), Gold(120),
                  Confirm('进入章末剧情'), Run(_chapter2_end_story))),

    replay=Reward((Say('恭喜通关！'), Say('获得70金币!'), Gold(70),
                   Chance(0.9, (Say('恭喜获得神龙令1个'), Tokens('神龙令', 1))))),
)