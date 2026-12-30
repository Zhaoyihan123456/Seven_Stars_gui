# -*- coding: utf-8 -*-
"""商店出售碎片回归（无需 pytest）。

运行：python tests/test_shop.py
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from seven_stars import ui

logs = []
ui.print = lambda *args, **kwargs: logs.append(' '.join(str(a) for a in args))
ui.cls = lambda: None
ui.header = lambda title: None
ui.status = lambda text: None
time.sleep = lambda seconds: None

from seven_stars.Shop import sell_shards, shard_sell_price, shop  # noqa: E402
from seven_stars.player.model import Player  # noqa: E402
from seven_stars.player.state import PlayerState  # noqa: E402


def test_sell_price():
    assert shard_sell_price('天马') == 3      # 5 * 0.6 = 3
    assert shard_sell_price('狗爪') == 4      # 8 * 0.6 = 4.8 -> 4
    assert shard_sell_price('剁') == 6        # 10 * 0.6 = 6
    assert shard_sell_price('青龙') == 7      # 12 * 0.6 = 7.2 -> 7
    assert shard_sell_price('赤龙') == 7
    assert shard_sell_price('魔火') == 0      # 不可出售
    assert shard_sell_price('未知') == 0


def test_sell_shards():
    player = Player(PlayerState())
    player.shop_info.my_puzzle['天马'] = 100
    player.gold = 0

    script = ['天马', 'ok', 'Q']
    texts = ['30']
    ui.input = lambda choices, prompt='': script.pop(0)
    ui.input_text = lambda prompt='': texts.pop(0)

    logs.clear()
    sell_shards(player)

    assert player.gold == 90, '30 个天马碎片应按单价 3 出售'
    assert player.shop_info.my_puzzle['天马'] == 70
    text = '\n'.join(logs)
    assert '出售单价 3 金币' in text
    assert '共获得 90 金币' in text


def test_sell_in_shop_menu():
    player = Player(PlayerState())
    player.shop_info.my_puzzle['狗爪'] = 10
    player.gold = 0

    script = ['4', '狗爪', 'ok', 'Q', 'Q']
    texts = ['5']
    ui.input = lambda choices, prompt='': script.pop(0)
    ui.input_text = lambda prompt='': texts.pop(0)

    shop(player)

    assert player.gold == 20, '5 个狗爪碎片应按单价 4 出售'
    assert player.shop_info.my_puzzle['狗爪'] == 5


def test_invalid_amount_keeps_shards():
    player = Player(PlayerState())
    player.shop_info.my_puzzle['剁'] = 5
    player.gold = 0

    script = ['剁', 'Q']
    texts = ['9']
    ui.input = lambda choices, prompt='': script.pop(0)
    ui.input_text = lambda prompt='': texts.pop(0)

    sell_shards(player)

    assert player.shop_info.my_puzzle['剁'] == 5
    assert player.gold == 0


def test_no_sellable_shards():
    player = Player(PlayerState())
    player.shop_info.my_puzzle = {'天马': 0, '魔火': 3}

    script = ['ok']
    ui.input = lambda choices, prompt='': script.pop(0)

    logs.clear()
    sell_shards(player)
    assert any('没有可以出售的碎片' in line for line in logs)


def main():
    for test in (test_sell_price, test_sell_shards, test_sell_in_shop_menu,
                 test_invalid_amount_keeps_shards, test_no_sellable_shards):
        test()
    print('SHOP TESTS OK: 单价 / 出售 / 菜单入口 / 非法数量 / 无可售碎片')
    return 0


if __name__ == '__main__':
    sys.exit(main())
