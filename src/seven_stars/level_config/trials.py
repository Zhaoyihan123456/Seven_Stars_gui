# -*- coding: utf-8 -*-
"""试炼数据
==========
结构与主线关卡一致：回合列表 + 首通奖励 + 重复通关奖励，由 `run_spec` 执行。
区别只在首通判定：试炼看"是否已持有对应凭证"，不看主线进度。
"""
from seven_stars.agent import agent_with_fixed_policy
from seven_stars import policy

from seven_stars.level_config.spec import (
    Round, LevelSpec, Reward, Say, Gold, Pass, Shards, first_clear_without, Tokens
)


def _ai(policy_fn):
    """把策略函数包成对手对象。"""
    return agent_with_fixed_policy(policy_fn)


# =============================================================================
# 丁波 · 三个战斗试炼（魔火试炼是问答场景，见 Challenge.magic_fire_trial）
# =============================================================================
TRIALS = {}

# -----------------------------------------------------------------------------
TRIALS['天马试炼'] = LevelSpec(
    rounds=(
        Round('你需要击败拥有天马的丁波，他的变手出神入化，可不像那些AI一样好对付(他可以在七星和天马之间自由切换)',
              agent=_ai(policy.policy_sky_horse), p=-1),
        Round('你击败了丁波，但他狗叫自己手感不好要求再战',
              agent=_ai(policy.policy_sky_horse), p=0.25),
        Round('你再次击败了丁波，但他说你变手，这把不算',
              agent=_ai(policy.policy_sky_horse), p=0.3),
    ),
    first=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜首通!******'),
        Say('获得天马凭证!'),
        Say('获得天马碎片5个!'),
        Say('获得40金币!'),
        Pass('天马凭证'),
        Gold(40),
        Shards('天马', 5),
    )),
    replay=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜胜利!******'),
        Say('获得天马碎片3个!'),
        Say('获得25金币!'),
        Gold(25),
        Shards('天马', 3),
    )),
    intro=('挑战开始！',),
    first_when=first_clear_without('天马凭证'),
)

# -----------------------------------------------------------------------------
TRIALS['狗爪试炼'] = LevelSpec(
    rounds=(
        Round('你需要击败拥有狗爪的丁波',
              agent=_ai(policy.policy3), p=0.25,
              skills={'无中生有': {'prob': 0.15}, '失明诅咒': {'prob': 0.5}, '大狗嚼嚼嚼': {'prob': 0.3}}),
        Round('你击败了丁波，但他狗叫自己手感不好要求再战',
              agent=_ai(policy.policy3), p=0.35,
              skills={'无中生有': {'prob': 0.25}, '失明诅咒': {'prob': 0.8}, '大狗嚼嚼嚼': {'prob': 0.6}}),
    ),
    first=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜首通!******'),
        Say('获得狗爪凭证2!'),
        Say('获得狗爪碎片5个!'),
        Say('获得60金币!'),
        Pass('狗爪凭证2'),
        Gold(60),
        Shards('狗爪', 3),
    )),
    replay=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜胜利!******'),
        Say('获得狗爪碎片3个!'),
        Say('获得35金币!'),
        Gold(35),
        Shards('狗爪', 3),
    )),
    intro=('挑战开始！',),
    first_when=first_clear_without('狗爪凭证2'),
    name='丁波',
)

# -----------------------------------------------------------------------------
TRIALS['剁试炼'] = LevelSpec(
    rounds=(
        Round('你需要击败拥有剁并且开局有一口气的丁波',
              agent=_ai(policy.policy_knife), p=0,
              skills={'先发制人': {}, '失明诅咒': {'prob': 0.4}}),
        Round('你击败了丁波，但他狗叫自己手感不好要求再战',
              agent=_ai(policy.policy_knife), p=0.25,
              skills={'先发制人': {}, '无中生有': {'prob': 0.15}, '失明诅咒': {'prob': 0.8}}),
        Round('你再次击败了丁波，但他说这把不算，并禁用了你的技能',
              agent=_ai(policy.policy_knife), p=0.3,
              skills={'先发制人': {}, '禁用技能': {}, '无中生有': {'prob': 0.15}, '失明诅咒': {'prob': 1.1}}),
    ),
    first=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜首通!******'),
        Say('获得剁凭证!'),
        Say('获得剁碎片8个!'),
        Say('获得120金币!'),
        Pass('剁凭证'),
        Gold(120),
        Shards('剁', 8),
    )),
    replay=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜胜利!******'),
        Say('获得剁碎片5个!'),
        Say('获得45金币!'),
        Gold(45),
        Shards('剁', 5),
    )),
    intro=('挑战开始！',),
    first_when=first_clear_without('剁凭证'),
    name='丁波',
)

# -----------------------------------------------------------------------------

TRIALS['神龙试炼'] = LevelSpec(
    rounds=(
        Round('你需要击败有神龙之力加持的丁波',
              agent=_ai(policy.policy_dragon), p=0,
              skills={'失明诅咒': {'prob': 0.4}, '龙行龘龘': {'prob': 0.3}, '龙息回收': {'prob': 0.5},
                      '招式封印': {'prob': 0.3, 'num': 2}}),
        Round('你击败了丁波，但他狗叫自己手感不好要求再战',
              agent=_ai(policy.policy_dragon), p=0.25,
              skills={'无中生有': {'prob': 0.15, 'triangle': 0.2, 'green_dragon': 0.2}, '失明诅咒': {'prob': 0.8, 'strong': 0.2},
                      '龙行龘龘': {'prob': 0.3}, '龙息回收': {'prob': 0.8},
                      '招式封印': {'prob': 0.5, 'num': 3}}),

        Round('你再次击败了丁波，但他说这把不算',
              agent=_ai(policy.policy_dragon), p=0.35,
              skills={'无中生有': {'prob': 0.2,'triangle': 0.3, 'green_dragon': 0.3, 'red_dragon': 0.2},
                      '失明诅咒': {'prob': 1.1, 'strong': 0.4},
                      '龙行龘龘': {'prob': 0.9}, '龙息回收': {'prob': 0.9},
                      '招式封印': {'prob': 0.6, 'num': 4}}),
    ),
    first=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜首通!******'),
        Say('获得青龙凭证和赤龙凭证!'),
        Say('获得神龙令4个!'),
        Say('获得300金币!'),
        Pass('青龙凭证'),
        Pass('赤龙凭证'),
        Gold(300),
        Tokens('神龙令', 4),
    )),
    replay=Reward((
        Say('你再再次击败了丁波，他输的心服口服'),
        Say('******恭喜胜利!******'),
        Say('获得神龙令2个!'),
        Say('获得100金币!'),
        Gold(100),
        Tokens('神龙令', 2),
    )),
    intro=('挑战开始！',),
    first_when=first_clear_without('青龙凭证'),
    name='丁波',
)
