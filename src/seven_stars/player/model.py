# -*- coding: utf-8 -*-
"""玩家门面：对上保持原有属性 API，对内委托给 `PlayerState`。

调用点仍然可以写 `player.gold += 20`、`player.shop_info.my_puzzle['天马'] += 5`、
`player.Certificate['剁凭证'] = True`，不需要改动。
"""
from __future__ import annotations

from collections.abc import MutableMapping
from typing import Callable, Optional

import numpy as np

from seven_stars.basic_information import action_ids, action_info
from seven_stars.player.state import MAX_SLOTS, PlayerState, split_certificates

# 旧版 actionlist 固定长度（[0..5] + 30 个 0），保留这个视图供兼容读取。
LEGACY_ACTIONLIST_LEN = 36
VALID_ACTION_IDS = set(action_ids.values())


class Certificates(MutableMapping):
    """`player.Certificate` 的兼容视图：布尔值=凭证，整数=令牌计数。"""

    def __init__(self, passes: set, tokens: dict):
        self._passes = passes
        self._tokens = tokens

    def __getitem__(self, key):
        if key in self._tokens:
            return self._tokens[key]
        if key in self._passes:
            return True
        raise KeyError(key)

    def __setitem__(self, key, value):
        if value is True:
            self._passes.add(key)
            self._tokens.pop(key, None)
        elif isinstance(value, bool):
            self._passes.discard(key)
            self._tokens.pop(key, None)
        else:
            self._tokens[key] = int(value)
            self._passes.discard(key)

    def __delitem__(self, key):
        if key in self._tokens:
            del self._tokens[key]
        elif key in self._passes:
            self._passes.discard(key)
        else:
            raise KeyError(key)

    def __iter__(self):
        yield from self._passes
        yield from self._tokens

    def __len__(self):
        return len(self._passes) + len(self._tokens)


class ShopView:
    """`player.shop_info` 的兼容视图。"""

    def __init__(self, shop):
        self._shop = shop

    @property
    def my_puzzle(self):
        return self._shop.shards

    @my_puzzle.setter
    def my_puzzle(self, value):
        self._shop.shards = dict(value)

    @property
    def puzzle_list(self):
        return self._shop.catalog

    @puzzle_list.setter
    def puzzle_list(self, value):
        self._shop.catalog = list(value)

    @property
    def puzzle_state(self):
        return self._shop.stock

    @puzzle_state.setter
    def puzzle_state(self, value):
        self._shop.stock = list(value)

    def puzzle_shop_reset(self):
        # 延迟导入：避免 player.model 在加载期就依赖 Shop（进而依赖 ui/Qt）。
        from seven_stars.Shop import PRICE, P

        self._shop.stock = []
        stock_id = 0
        for name in self._shop.catalog:
            if np.random.random() <= P[name]:
                self._shop.stock.append(
                    {'id': stock_id, 'name': name, 'price': PRICE[name], 'num': 10}
                )
                stock_id += 1


class SkillView:
    """`player.skill_info` 的兼容视图。"""

    def __init__(self, skills):
        self._skills = skills

    @property
    def allskill(self):
        return self._skills.known

    @allskill.setter
    def allskill(self, value):
        self._skills.known = dict(value)

    @property
    def my_skill(self):
        return self._skills.learned

    @my_skill.setter
    def my_skill(self, value):
        self._skills.learned = dict(value)


class Player:
    """玩家对象。状态栏刷新通过 `reporter` 注入，默认关闭。"""

    reporter: Optional[Callable[[str], None]] = None

    def __init__(self, state: Optional[PlayerState] = None):
        if state is None:
            self._state = PlayerState()
            self.shop_info.puzzle_shop_reset()
        else:
            self._state = state

    # ------------------------------------------------------------------ 基础
    @property
    def gold(self):
        return self._state.gold

    @gold.setter
    def gold(self, value):
        self._state.gold = int(value)
        self._refresh()

    @property
    def progress(self):
        return self._state.progress

    @progress.setter
    def progress(self, value):
        self._state.cleared = list(range(1, max(1, int(value))))
        self._refresh()

    @property
    def fail(self):
        return self._state.fail

    @fail.setter
    def fail(self, value):
        self._state.fail = int(value)
        self._refresh()

    @property
    def maindict(self):
        return self._state.menus

    @maindict.setter
    def maindict(self, value):
        self._state.menus = dict(value)

    @property
    def challenge_list(self):
        return self._state.trials

    @challenge_list.setter
    def challenge_list(self, value):
        self._state.trials = list(value)

    @property
    def gamedict(self):
        return self._state.games

    @gamedict.setter
    def gamedict(self, value):
        self._state.games = dict(value)

    @property
    def num_of_action(self):
        return self._state.slot_count

    @num_of_action.setter
    def num_of_action(self, value):
        self._state.slot_count = int(value)

    # -------------------------------------------------------------- 招式视图
    @property
    def actiondict(self):
        """槽位 → 招式名（只包含已装配的槽位）。"""
        return {
            index: action_info[action_id]['name']
            for index, action_id in enumerate(self._state.slots)
            if action_id is not None and action_id in VALID_ACTION_IDS
        }

    @property
    def allactiondict(self):
        """动作 id → 招式名（按解锁顺序）。"""
        return {
            action_id: action_info[action_id]['name']
            for action_id in self._state.unlocked_actions
            if action_id in VALID_ACTION_IDS
        }

    @property
    def actionlist(self):
        """兼容旧读取：长度 36，未装配槽位补 0。"""
        values = [slot if slot is not None else 0 for slot in self._state.slots]
        if len(values) < LEGACY_ACTIONLIST_LEN:
            values.extend([0] * (LEGACY_ACTIONLIST_LEN - len(values)))
        return values

    @property
    def equipped_actions(self):
        """当前已装配的招式 id（按槽位顺序，供 AI 读取出战招式）。"""
        return tuple(
            self._state.slots[index]
            for index in self.actiondict
        )

    def set_slot(self, index, action_id):
        index = int(index)
        if not 0 <= index < MAX_SLOTS:
            raise IndexError(f'槽位越界: {index}')
        self._state.slots[index] = int(action_id)

    def unlock_action(self, action_id):
        action_id = int(action_id)
        if action_id not in self._state.unlocked_actions:
            self._state.unlocked_actions.append(action_id)

    # ------------------------------------------------------------ 凭证/商店/技能
    @property
    def Certificate(self):
        return Certificates(self._state.passes, self._state.tokens)

    @Certificate.setter
    def Certificate(self, value):
        self._state.passes, self._state.tokens = split_certificates(value)

    @property
    def shop_info(self):
        return ShopView(self._state.shop)

    @property
    def skill_info(self):
        return SkillView(self._state.skills)

    # ------------------------------------------------------------------ 状态
    def to_state(self):
        return self._state

    def replace_state(self, state):
        self._state = state

    def _refresh(self):
        reporter = type(self).reporter
        if reporter is not None:
            reporter(
                f'金币: {self._state.gold}   \t关卡进度: 第{self._state.progress}关'
                f'   \t失败次数: {self._state.fail}'
            )
