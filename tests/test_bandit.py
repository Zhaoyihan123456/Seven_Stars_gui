# -*- coding: utf-8 -*-
"""神龙转盘：金龙秘籍解锁 / 金币抽奖回归（无需 pytest）。

运行：python tests/test_bandit.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np

from seven_stars.game import Bandit as bandit
from seven_stars import ui
from seven_stars.game.Bandit import Lottery_draw, magicdragon
from seven_stars.player.model import Player
from seven_stars.player.state import PlayerState

ui.print = lambda *args, **kwargs: None
ui.cls = lambda: None
ui.header = lambda title: None


def run_menu(player, script):
    """跑一遍神龙转盘菜单，返回每次 ui.input 收到的选项。"""
    seen = []
    original_input = ui.input

    def fake_input(choices, prompt=''):
        seen.append(list(choices))
        return script.pop(0)

    ui.input = fake_input
    try:
        magicdragon(player)
    finally:
        ui.input = original_input
    return seen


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


def test_gold_draw_locked_before_level20():
    player = Player(PlayerState())
    player.progress = 20
    seen = run_menu(player, ['Q'])

    labels = [label for label, _ in seen[0]]
    assert '花费100金币抽奖' not in labels
    assert '消耗1个神龙令抽奖' in labels


def test_gold_draw_after_level20():
    player = Player(PlayerState())
    player.progress = 21
    player.gold = 1000
    called = []

    original_draw = bandit.Lottery_draw
    bandit.Lottery_draw = lambda p: called.append(p)
    try:
        seen = run_menu(player, ['2', 'ok', 'Q'])
    finally:
        bandit.Lottery_draw = original_draw

    labels = [label for label, _ in seen[0]]
    assert '花费100金币抽奖' in labels
    assert player.gold == 900
    assert called == [player]


def test_gold_draw_not_enough_gold():
    player = Player(PlayerState())
    player.progress = 21
    player.gold = 50
    called = []

    original_draw = bandit.Lottery_draw
    bandit.Lottery_draw = lambda p: called.append(p)
    try:
        run_menu(player, ['2', 'ok', 'Q'])
    finally:
        bandit.Lottery_draw = original_draw

    assert player.gold == 50
    assert called == []


def test_token_draw_still_works():
    player = Player(PlayerState())
    player.progress = 21
    player.gold = 1000
    player.Certificate['神龙令'] = 1
    called = []

    original_draw = bandit.Lottery_draw
    bandit.Lottery_draw = lambda p: called.append(p)
    try:
        run_menu(player, ['1', 'ok', 'Q'])
    finally:
        bandit.Lottery_draw = original_draw

    assert player.Certificate.get('神龙令', 0) == 0
    assert player.gold == 1000
    assert called == [player]


def main():
    for test in (test_first_draw_unlocks, test_repeat_draw_converts_to_gold,
                 test_legacy_save_gets_action_unlocked,
                 test_gold_draw_locked_before_level20,
                 test_gold_draw_after_level20,
                 test_gold_draw_not_enough_gold,
                 test_token_draw_still_works):
        test()
    print('BANDIT TESTS OK: 金龙解锁 / 重复转化 / 旧存档 / 金币抽奖门槛 / 扣费 / 令牌抽奖')
    return 0


if __name__ == '__main__':
    sys.exit(main())
