# -*- coding: utf-8 -*-
"""调试用玩家：解锁全部菜单 / 招式 / 试炼，金币充足。

对应旧版 main.py 里的 `test_Player`，`python main.py --test` 使用。
"""
from seven_stars.player.model import Player


def make_test_player():
    player = Player()

    player.maindict.update({
        '商店': '4',
        '小游戏': '5',
        '技能': '6',
        '试炼': '7',
        '神龙转盘': '8',
    })
    player.progress = 16
    player.gold = 99999
    player.gamedict.update({'冰湖迷宫': '1', '月球降落者': '2'})

    player.shop_info.my_puzzle.update({'天马': 100, '狗爪': 100})
    player.shop_info.puzzle_list = ['天马', '狗爪', '魔火', '剁']
    player.shop_info.puzzle_shop_reset()

    player.Certificate.update({
        '天马凭证': True,
        '狗爪凭证1': True,
        '狗爪凭证2': True,
        '神龙令': 10,
    })

    player.skill_info.allskill = {'忍耐': '1', '天马回收': '2'}
    player.skill_info.my_skill['旌旗'] = {'prob': 0.1, 'level': 1, 'maxlevel': 3}

    player.challenge_list.extend(['天马试炼', '狗爪试炼', '魔火试炼', '剁试炼'])

    player.unlock_action(13)
    player.unlock_action(-1)
    return player
