# -*- coding: utf-8 -*-
"""出战招式界面回归：位置列表、原招式提示、更换槽位（无需 pytest）。

运行：python tests/test_outing.py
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

from seven_stars.Outing_combat import outing_combat  # noqa: E402
from seven_stars.player.model import Player  # noqa: E402
from seven_stars.player.state import PlayerState  # noqa: E402

script = ['1', 0, 6, 'ok', '4']
ui.input = lambda choices, prompt='': script.pop(0) if script else '4'

player = Player(PlayerState())
player.unlock_action(6)  # 天马
outing_combat(player)

text = '\n'.join(logs)

# TODO 1：位置列表，1 起编号，未装配显示空缺
assert '位置1：七星' in text
assert '位置6：踏' in text
assert '位置7：空缺' in text, '未装配的 7 号槽位应显示空缺'

# TODO 2：更换前提示位置和原招式
assert '你正在更改位置1，原招式是：七星' in text

# 更换结果
assert player.actiondict[0] == '天马'
assert player.actionlist[0] == 6

# 我的招式：平铺已解锁招式，详情复用图鉴（光波含小故事）
logs.clear()
script[:] = ['0', 2, 'ok', 'Q', '4']
ui.input = lambda choices, prompt='': script.pop(0) if script else '4'

viewer = Player(PlayerState())
outing_combat(viewer)
view_text = '\n'.join(logs)
assert '名称：光波' in view_text
assert '光波是这个游戏里最普通的技能。' in view_text

print('OUTING TESTS OK: 位置列表 / 空缺 / 原招式提示 / 更换槽位 / 我的招式')
