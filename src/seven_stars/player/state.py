# -*- coding: utf-8 -*-
"""玩家状态：纯数据、无界面依赖。

- `PlayerState` 是唯一的事实来源；
- `to_dict` / `from_dict` 负责 v2 存档格式；
- `from_v1` 负责把旧版（无 version 字段）存档迁移成 v2 结构。

界面侧的兼容门面见 `player/model.py`。
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

# 出战招式槽位上限（与 Outing_combat 的购买上限一致）
MAX_SLOTS = 10

DEFAULT_MENUS = {'主线': '1', '图鉴': '2', '出战招式': '3'}
DEFAULT_SHARDS = {'天马': 0, '狗爪': 0}
DEFAULT_CATALOG = ['天马']
DEFAULT_ACTIONS = [0, 1, 2, 3, 4, 5]
DEFAULT_ACTIONLIST = [0, 1, 2, 3, 4, 5] + [0] * 30


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _dict(value):
    return copy.deepcopy(dict(value)) if isinstance(value, dict) else {}


def _list(value):
    return copy.deepcopy(list(value)) if isinstance(value, list) else []


def split_certificates(value):
    """把旧的 Certificate 字典拆成 (凭证集合, 令牌计数)。

    旧存档里值为 False 的键是没人读取的死数据，直接丢弃。
    """
    passes = set()
    tokens = {}
    if isinstance(value, dict):
        for key, val in value.items():
            if val is True:
                passes.add(str(key))
            elif isinstance(val, bool):
                continue
            elif isinstance(val, (int, float)):
                tokens[str(key)] = int(val)
    return passes, tokens


@dataclass
class ShopData:
    shards: dict = field(default_factory=lambda: dict(DEFAULT_SHARDS))
    catalog: list = field(default_factory=lambda: list(DEFAULT_CATALOG))
    stock: list = field(default_factory=list)


@dataclass
class SkillsData:
    """known：可学习/可升级的技能（名称→技能 id）；learned：已学习技能。"""

    known: dict = field(default_factory=lambda: {'忍耐': '1'})
    learned: dict = field(default_factory=dict)


@dataclass
class PlayerState:
    gold: int = 0
    fail: int = 0
    cleared: list = field(default_factory=list)          # 已通关的关卡号
    menus: dict = field(default_factory=lambda: dict(DEFAULT_MENUS))
    slot_count: int = 7
    slots: list = field(default_factory=lambda: [0, 1, 2, 3, 4, 5] + [None] * (MAX_SLOTS - 6))
    unlocked_actions: list = field(default_factory=lambda: list(DEFAULT_ACTIONS))
    passes: set = field(default_factory=set)
    tokens: dict = field(default_factory=dict)
    games: dict = field(default_factory=dict)
    trials: list = field(default_factory=list)
    skills: SkillsData = field(default_factory=SkillsData)
    shop: ShopData = field(default_factory=ShopData)

    # ------------------------------------------------------------------ 派生
    @property
    def progress(self):
        """下一关的关卡号（旧版用的就是这个语义）。"""
        return (max(self.cleared) if self.cleared else 0) + 1

    # ------------------------------------------------------------ v2 序列化
    def to_dict(self):
        return {
            'gold': self.gold,
            'fail': self.fail,
            'cleared': sorted({int(n) for n in self.cleared}),
            'menus': dict(self.menus),
            'slot_count': self.slot_count,
            'slots': list(self.slots),
            'unlocked_actions': list(self.unlocked_actions),
            'passes': sorted(self.passes),
            'tokens': dict(self.tokens),
            'games': dict(self.games),
            'trials': list(self.trials),
            'known_skills': dict(self.skills.known),
            'learned_skills': copy.deepcopy(self.skills.learned),
            'shards': dict(self.shop.shards),
            'shop_catalog': list(self.shop.catalog),
            'shop_stock': copy.deepcopy(self.shop.stock),
        }

    @classmethod
    def from_dict(cls, raw):
        st = cls()
        raw = raw if isinstance(raw, dict) else {}
        st.gold = _int(raw.get('gold'), 0)
        st.fail = _int(raw.get('fail'), 0)
        st.cleared = sorted({_int(n) for n in _list(raw.get('cleared')) if _int(n) > 0})
        if 'menus' in raw:
            st.menus = _dict(raw['menus'])
        st.slot_count = _int(raw.get('slot_count'), 7)

        st.slots = []
        for item in _list(raw.get('slots'))[:MAX_SLOTS]:
            st.slots.append(None if item is None else _int(item))
        st.slots.extend([None] * (MAX_SLOTS - len(st.slots)))

        st.unlocked_actions = [_int(a) for a in _list(raw.get('unlocked_actions'))]
        st.passes = {str(x) for x in _list(raw.get('passes'))}
        st.tokens = {str(k): _int(v) for k, v in _dict(raw.get('tokens')).items()}
        st.games = _dict(raw.get('games'))
        st.trials = [str(x) for x in _list(raw.get('trials'))]
        
        if 'known_skills' in raw:
            st.skills.known = _dict(raw['known_skills'])
        if 'learned_skills' in raw:
            st.skills.learned = _dict(raw['learned_skills'])
        if 'shards' in raw:
            st.shop.shards = _dict(raw['shards'])
        if 'shop_catalog' in raw:
            st.shop.catalog = _list(raw['shop_catalog'])
        if 'shop_stock' in raw:
            st.shop.stock = _list(raw['shop_stock'])
        return st

    # ---------------------------------------------------------- v1 迁移
    @classmethod
    def from_v1(cls, raw):
        """把旧版存档（顶层扁平字段 + progress + 各种冗余 dict）迁移成 v2。

        默认值语义与旧加载器一致：键缺失时保留新玩家默认值，键存在则整体替换。
        """
        st = cls()
        raw = raw if isinstance(raw, dict) else {}

        st.gold = _int(raw.get('gold'), st.gold)
        st.fail = _int(raw.get('fail'), st.fail)
        progress = max(1, _int(raw.get('progress'), 1))
        st.cleared = list(range(1, progress))

        if 'maindict' in raw:
            st.menus = _dict(raw['maindict'])

        st.slot_count = _int(raw.get('num_of_action'), st.slot_count)

        # 旧版: actiondict 的键决定"哪些槽位已装配"，actionlist 提供招式 id。
        if 'actiondict' in raw:
            assigned = [_int(k) for k in _dict(raw['actiondict'])]
        else:
            assigned = list(DEFAULT_ACTIONS)
        actionlist = raw['actionlist'] if isinstance(raw.get('actionlist'), list) else DEFAULT_ACTIONLIST

        st.slots = [None] * MAX_SLOTS
        for index in assigned:
            if 0 <= index < MAX_SLOTS:
                st.slots[index] = _int(actionlist[index]) if index < len(actionlist) else 0

        if 'allactiondict' in raw:
            st.unlocked_actions = [_int(k) for k in _dict(raw['allactiondict'])]
        else:
            st.unlocked_actions = list(DEFAULT_ACTIONS)

        st.passes, st.tokens = split_certificates(raw.get('Certificate'))

        if 'gamedict' in raw:
            st.games = _dict(raw['gamedict'])

        if isinstance(raw.get('challenge_list'), list):
            st.trials = [str(x) for x in raw['challenge_list']]
        else:
            # 与旧加载器一致：早期存档没有试炼列表，按进度推断。
            st.trials = []
            if progress >= 4:
                st.trials.append('天马试炼')
            if progress >= 7:
                st.trials.append('狗爪试炼')

        if 'skill_allskill' in raw:
            st.skills.known = _dict(raw['skill_allskill'])
        if 'skill_my_skill' in raw:
            st.skills.learned = _dict(raw['skill_my_skill'])

        if 'shop_my_puzzle' in raw:
            st.shop.shards = _dict(raw['shop_my_puzzle'])
        if 'shop_puzzle_list' in raw:
            st.shop.catalog = _list(raw['shop_puzzle_list'])
        if 'shop_puzzle_state' in raw:
            st.shop.stock = _list(raw['shop_puzzle_state'])

        return st
