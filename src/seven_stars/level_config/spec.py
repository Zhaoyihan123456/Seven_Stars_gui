# -*- coding: utf-8 -*-
"""关卡数据结构
================
把"一关"描述成纯数据：回合列表 + 首通奖励 + 重复通关奖励。

改造前每个关卡都是一个 30 行的函数，里面重复着同样的
`Level(player, epoch, agentlist, probs, smallgame, texts, success, skills)`
调用和 `if player.progress == N` 的首通分支；现在关卡文件只写数据，
由 `level_config.level.run_spec` 统一执行。

设计约定
--------
1. 奖励用 `Op` 列表按声明顺序执行，打印与状态变化的先后关系与旧代码一致；
2. `Op` 只依赖 player 与 ui，不依赖 Qt；
3. 加一关 = 往 `LEVELS` 里加一条 `LevelSpec`；
4. 加一种奖励 = 新增一个 `Op` 子类，不需要改执行器。
"""
from dataclasses import dataclass
from typing import Any, Callable, Optional

import time

import numpy as np

from seven_stars import ui
from seven_stars.utils import add


# =============================================================================
# 回合
# =============================================================================
@dataclass(frozen=True)
class Round:
    """一个回合：先播报文本，再战斗（agent 为 None 时改跑小游戏）。"""

    text: str
    agent: Any = None                 # None 表示本回合是小游戏
    p: float = -1.0                   # 对手"变手"概率，-1 表示从不
    skills: Optional[dict] = None     # 本回合对手携带的技能
    smallgame: Optional[Callable[[Any], bool]] = None  # agent 为 None 时调用


# =============================================================================
# 奖励操作
# =============================================================================
class Op:
    """一条可执行的奖励操作。"""

    def apply(self, player):
        raise NotImplementedError


@dataclass(frozen=True)
class Say(Op):
    """向日志区输出一行。"""

    text: str

    def apply(self, player):
        ui.print(self.text)


@dataclass(frozen=True)
class Gold(Op):
    """增减金币。"""

    amount: int

    def apply(self, player):
        player.gold += self.amount


@dataclass(frozen=True)
class Advance(Op):
    """主线进度 +1。"""

    def apply(self, player):
        player.progress += 1


@dataclass(frozen=True)
class UnlockMenu(Op):
    """解锁主界面菜单项。"""

    label: str
    key: str

    def apply(self, player):
        player.maindict[self.label] = self.key


@dataclass(frozen=True)
class UnlockPuzzle(Op):
    """把一种碎片加入商店/合成列表（与原实现一致，不做去重）。"""

    name: str

    def apply(self, player):
        player.shop_info.puzzle_list.append(self.name)


@dataclass(frozen=True)
class UnlockChallenge(Op):
    """解锁试炼；重复解锁时静默跳过。"""

    name: str
    announce: str = ''

    def apply(self, player):
        if self.name in player.challenge_list:
            return
        if self.announce:
            ui.print(self.announce)
        player.challenge_list.append(self.name)


@dataclass(frozen=True)
class UnlockGame(Op):
    """解锁小游戏；已解锁时静默跳过。"""

    name: str
    key: str
    announce: str = ''

    def apply(self, player):
        if self.name in player.gamedict:
            return
        if self.announce:
            ui.print(self.announce)
        player.gamedict[self.name] = self.key


@dataclass(frozen=True)
class Pass(Op):
    """获得凭证 / 标记（布尔值）。"""

    name: str

    def apply(self, player):
        player.Certificate[self.name] = True


@dataclass(frozen=True)
class UnlockSkill(Op):
    """把一个技能加入「可学习」列表（技能界面可见，仍需花钱学习）。"""

    name: str
    skill_id: str

    def apply(self, player):
        player.skill_info.allskill[self.name] = self.skill_id


@dataclass(frozen=True)
class Tokens(Op):
    """增减令牌类道具（如神龙令）。"""

    name: str
    amount: int = 1

    def apply(self, player):
        add(player.Certificate, self.name, self.amount)


@dataclass(frozen=True)
class Shards(Op):
    """增减招式碎片。"""

    name: str
    amount: int

    def apply(self, player):
        add(player.shop_info.my_puzzle, self.name, self.amount)


@dataclass(frozen=True)
class Wait(Op):
    """等待（保留旧节奏）。"""

    seconds: float

    def apply(self, player):
        time.sleep(self.seconds)


@dataclass(frozen=True)
class Confirm(Op):
    """一次单按钮确认。"""

    label: str = '确定'
    value: str = 'ok'
    prompt: str = ''

    def apply(self, player):
        ui.input([(self.label, self.value)], self.prompt)


@dataclass(frozen=True)
class Run(Op):
    """执行任意回调（剧情等一次性流程的出口）。"""

    func: Callable[[Any], None]

    def apply(self, player):
        self.func(player)


@dataclass(frozen=True)
class Chance(Op):
    """概率性奖励。

    随机数先取、后判断，与旧代码 `if np.random.random() < p and ...` 的
    消耗顺序保持一致，保证同种子下结果可复现。
    """

    prob: float
    ops: tuple = ()
    unless_pass: Optional[str] = None

    def apply(self, player):
        roll = np.random.random()
        if self.unless_pass is not None and player.Certificate.get(self.unless_pass, False):
            return
        if roll < self.prob:
            apply_ops(player, self.ops)


def apply_ops(player, ops):
    for op in ops:
        op.apply(player)


# =============================================================================
# 关卡
# =============================================================================
@dataclass(frozen=True)
class Reward:
    """一组按顺序执行的奖励操作。"""

    ops: tuple = ()

    def apply(self, player):
        apply_ops(player, self.ops)


@dataclass(frozen=True)
class LevelSpec:
    """一关的完整数据。

    number 不放在这里：主线关卡号由 `LEVELS` 的键决定，避免两处不一致。
    """

    rounds: tuple
    first: Reward
    replay: Reward
    name: str = 'AI'
    # 回合开始前额外播报的行（如试炼的「挑战开始！」）；主线关卡不用。
    intro: tuple = ()
    # 首通判定：默认用 `progress == 关卡号`（主线）；
    # 试炼等没有"进度"概念的场景传入自己的谓词，例如 `first_clear_without('天马凭证')`。
    first_when: Optional[Callable[[Any], bool]] = None
    after: Optional[Callable[[Any], None]] = None   # 通关/失败后都执行


def first_clear_without(pass_name):
    """首通判定：玩家尚未持有该凭证（用于试炼）。"""
    return lambda player: not player.Certificate.get(pass_name, False)
