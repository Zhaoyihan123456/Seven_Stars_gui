# -*- coding: utf-8 -*-
"""试炼入口
==========
- 菜单与派发；
- 战斗试炼：内容全部是数据，见 `level_config/trials.py`；
- 魔火试炼：问答场景，流程特殊，保留为函数。
"""
import time

from seven_stars import ui
from seven_stars.level_config.level import run_spec
from seven_stars.level_config.trials import TRIALS


def challenge(player):
    while True:
        ui.cls()
        ui.header('试炼')
        ui.print('丁波: 你可以在这里挑战我，获得招式凭证，碎片和金币')
        if not player.challenge_list:
            ui.print('尚未解锁任何试炼，通关主线可解锁')
            ui.input([('返回', 'ok')], '')
            return
        choices = [(name, name) for name in player.challenge_list] + [('离开', 'Q')]
        x = ui.input(choices, prompt='请选择操作')
        if x == 'Q':
            break
        if x in TRIALS:
            play_trial(player, x)
        elif x == '魔火试炼':
            magic_fire_trial(player)
        else:
            ui.print('输入不合法，请重新输入')
            time.sleep(1)


def play_trial(player, name):
    """播放一个战斗试炼：清屏 → 标题 → 开场白 → 回合流程。"""
    spec = TRIALS[name]
    ui.cls()
    ui.header(name)
    for line in spec.intro:
        ui.print(line)
    run_spec(player, spec)


def magic_fire_trial(player):
    ui.cls()
    ui.header('魔火试炼')
    if '魔火残魂3'  in player.Certificate.keys():
        ui.print('你已经获得魔火残火3')
        ui.input([('返回', 'ok')], '')
        return
    ui.print('丁波：我这只有一个魔火残火留着也没用，你帮我解决一个困扰我许久的问题我就将其赠与你')
    ui.print('有10个人进行象棋比赛, 每两个人比一场共比45场, 若甲乙丙三人，甲胜乙，乙胜丙，丙胜甲，则这三人构成一个友好组')
    ui.print('请问这场比赛最多有多少组友好组？')
    ans = ui.input_text('请输入你的答案')
    if ans == '40':
        ui.print('回答正确, 获得魔火残魂3, 和50金币')
        player.gold += 50
        player.Certificate['魔火残魂3'] = True
    else:
        ui.print('回答错误！')
    ui.input([('返回', 'ok')], '')
