# -*- coding: utf-8 -*-
"""
存档模块
========
将玩家进度保存为 JSON 文件，下次启动时读取并恢复全部进度。
保存内容：关卡进度、金币、出战招式、已解锁招式、技能、碎片、小游戏解锁等。
"""
import json
import os

# 存档文件路径（与 main.py 同目录）
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'save_data.json')


def has_save():
    """是否存在存档文件。"""
    return os.path.exists(SAVE_PATH)


def save_game(player):
    """把玩家全部进度写入存档文件。"""
    data = {
        'fail' : player.fail,
        'progress': player.progress,
        'gold': player.gold,
        'num_of_action': player.num_of_action,
        'maindict': dict(player.maindict),
        'actiondict': {str(k): v for k, v in player.actiondict.items()},
        'allactiondict': {str(k): v for k, v in player.allactiondict.items()},
        'Certificate': dict(player.Certificate),
        'actionlist': list(player.actionlist),
        'gamedict': dict(player.gamedict),
        'challenge_list': list(player.challenge_list),
        'skill_allskill': dict(player.skill_info.allskill),
        'skill_my_skill': dict(player.skill_info.my_skill),
        'shop_my_puzzle': dict(player.shop_info.my_puzzle),
        'shop_puzzle_list': list(player.shop_info.puzzle_list),
        'shop_puzzle_state': list(player.shop_info.puzzle_state),
    }
    try:
        with open(SAVE_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def load_game(player_factory):
    """
    读取存档并恢复玩家进度。
    player_factory: 一个无参可调用，用于创建空的玩家对象（如 Player 类）。
    若无存档或存档损坏，返回 None。
    """
    if not has_save():
        return None
    try:
        with open(SAVE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        return None

    player = player_factory()

    # 基础属性（读取失败时保留新建玩家默认值）
    player.fail = data.get('fail', player.fail)
    player.progress = data.get('progress', player.progress)
    player.gold = data.get('gold', player.gold)
    player.num_of_action = data.get('num_of_action', player.num_of_action)
    player.maindict = data.get('maindict', player.maindict)

    # 招式（JSON 键为字符串，转回 int）
    if isinstance(data.get('actiondict'), dict):
        player.actiondict = {int(k): v for k, v in data['actiondict'].items()}
    if isinstance(data.get('allactiondict'), dict):
        player.allactiondict = {int(k): v for k, v in data['allactiondict'].items()}

    player.Certificate = data.get('Certificate', player.Certificate)

    # 出战招式表：确保长度至少覆盖所有槽位
    alist = data.get('actionlist', player.actionlist)
    if isinstance(alist, list):
        alist = list(alist)
        if len(alist) < player.num_of_action:
            alist = alist + [0] * (player.num_of_action - len(alist))
        player.actionlist = alist

    player.gamedict = data.get('gamedict', player.gamedict)

    # 试炼解锁（旧存档按进度推断）
    if 'challenge_list' in data:
        player.challenge_list = list(data['challenge_list'])
    else:
        inferred = []
        if data.get('progress', 1) >= 4:   # 已过第3关 -> 天马试炼
            inferred.append('天马试炼')
        if data.get('progress', 1) >= 7:   # 已过第6关 -> 狗爪试炼
            inferred.append('狗爪试炼')
        player.challenge_list = inferred

    # 技能
    player.skill_info.allskill = data.get('skill_allskill', player.skill_info.allskill)
    player.skill_info.my_skill = data.get('skill_my_skill', player.skill_info.my_skill)

    # 商店 / 碎片
    player.shop_info.my_puzzle = data.get('shop_my_puzzle', player.shop_info.my_puzzle)
    player.shop_info.puzzle_list = data.get('shop_puzzle_list', player.shop_info.puzzle_list)
    player.shop_info.puzzle_state = data.get('shop_puzzle_state', player.shop_info.puzzle_state)

    return player
