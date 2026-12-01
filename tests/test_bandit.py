# -*- coding: utf-8 -*-
"""神龙转盘：金龙秘籍解锁回归（无需 pytest）。

运行：python tests/test_bandit.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np

import ui
from game.Bandit import Lottery_draw
from player.model import Player
from player.state import PlayerState

ui.print = lambda *args, **kwargs: None


def draw(player, value=0.905):
    """固定随机数落在金龙秘籍区间（0.9, 0.91]。"""
    original = np.random.rand
    np.random.rand = lambda: value
    try:
        Lottery_draw(player)
    finally:
        np.random.rand = original


def test_first_draw_unlocks():
    player = Player(PlayerState())
    assert 28 not in player.allactiondict

    draw(player)

    assert player.Certificate.get('金龙秘籍') is True
    assert 28 in player.allactiondict, '首次抽中秘籍后没有解锁金龙'
    assert player.gold == 0


def test_repeat_draw_converts_to_gold():
    player = Player(PlayerState())
    draw(player)
    draw(player)

    assert 28 in player.allactiondict
    assert player.gold == 666, '重复抽到秘籍应转化为 666 金币'


def test_legacy_save_gets_action_unlocked():
    """修复前拿到秘籍的存档：只有凭证，没有解锁招式。"""
    player = Player(PlayerState())
    player.Certificate['金龙秘籍'] = True
    assert 28 not in player.allactiondict

    draw(player)

    assert 28 in player.allactiondict, '旧存档再次抽中时应补解锁'
    assert player.gold == 666


def main():
    for test in (test_first_draw_unlocks, test_repeat_draw_converts_to_gold,
                 test_legacy_save_gets_action_unlocked):
        test()
    print('BANDIT TESTS OK: 金龙首次解锁 / 重复转化 / 旧存档补解锁')
    return 0


if __name__ == '__main__':
    sys.exit(main())
