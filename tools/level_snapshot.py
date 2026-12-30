# -*- coding: utf-8 -*-
"""关卡 / 试炼流程回归快照
==========================
在无窗口环境下把每一关、每个战斗试炼跑一遍，记录：

- 所有 `ui.print / cls / header / input / status` 调用（顺序 + 文本）；
- 通关后的玩家状态（金币、进度、解锁、凭证、碎片……）；
- 首通 / 重复通关 / 胜利 / 失败 四组情形。

战斗结果被替换成脚本（只验证流程与奖励，不验证战斗规则），
随机数固定种子，因此输出完全可复现 —— 改关卡、改奖励、改试炼后
跑一次就能确认"文本和数值都没变"。

用法
----
    python tools/level_snapshot.py            # 与 tests/snapshots/levels.json 对比
    python tools/level_snapshot.py --update   # 确认改动符合预期后，刷新快照

对比失败时退出码为 1，并打印前几处差异。
"""
from __future__ import annotations

import argparse
import difflib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'tests' / 'snapshots' / 'levels.json'
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np

from seven_stars import ui

LOG = []

ui.print = lambda *args, sep=' ', end='\n': LOG.append(['print', sep.join(str(a) for a in args)])
ui.cls = lambda: LOG.append(['cls', ''])
ui.header = lambda title: LOG.append(['header', str(title)])
ui.status = lambda text: LOG.append(['status', str(text)])
ui.input = lambda choices, prompt='': (
    LOG.append(['input', repr(prompt), repr([(str(a), b) for a, b in choices])]),
    choices[0][1],
)[1]
ui.input_text = lambda prompt='': (LOG.append(['input_text', repr(prompt)]), '40')[1]

time.sleep = lambda seconds: None

from seven_stars.game import frozen, Lunarlander

frozen.run_frozen_game = lambda *a, **k: True
Lunarlander.run_game = lambda *a, **k: True

from seven_stars.level_config import level as level_mod
from seven_stars.main import Player

FIGHT_RESULTS = []


def _fake_fight(self, agent, p, skill=None):
    return FIGHT_RESULTS.pop(0) if FIGHT_RESULTS else True


level_mod.Level.fight = _fake_fight


# 试炼的"首通凭证"；需与 level_config/trials.py 保持一致。
TRIAL_FIRST_PASS = {
    '天马试炼': '天马凭证',
    '狗爪试炼': '狗爪凭证2',
    '剁试炼': '剁凭证',
}


def _snapshot_state(player):
    return {
        'gold': player.gold,
        'progress': player.progress,
        'fail': player.fail,
        'maindict': dict(player.maindict),
        'challenge_list': list(player.challenge_list),
        'gamedict': dict(player.gamedict),
        'puzzle_list': list(player.shop_info.puzzle_list),
        'my_puzzle': dict(player.shop_info.my_puzzle),
        'Certificate': dict(player.Certificate),
        'allskill': dict(player.skill_info.allskill),
        'my_skill': dict(player.skill_info.my_skill),
        'actionlist': list(player.actionlist),
        'allactiondict': {str(k): v for k, v in player.allactiondict.items()},
    }


SCENARIOS = ('first_win', 'replay_win', 'first_lose', 'replay_lose')


def _run_one(runner, kind, ident, scenario, prepare=None):
    player = Player()
    if prepare is None:
        player.progress = ident if scenario.startswith('first') else ident + 1
    else:
        prepare(player, scenario)
    player.gold = 0
    player.fail = 0

    LOG.clear()
    FIGHT_RESULTS.clear()
    np.random.seed(20261130)

    FIGHT_RESULTS.extend([False] if scenario.endswith('lose') else [True] * 10)

    error = None
    try:
        runner(player)
    except Exception as exc:      # 记录而不是抛出，便于对比"旧代码本来就报错"的情形
        error = f'{type(exc).__name__}: {exc}'

    return {
        'kind': kind,
        'id': ident,
        'scenario': scenario,
        'log': LOG[:],
        'state': _snapshot_state(player),
        'error': error,
    }


def _prepare_trial(name):
    def prepare(player, scenario):
        player.progress = 20
        if scenario.startswith('replay'):
            player.Certificate[TRIAL_FIRST_PASS[name]] = True
    return prepare


def collect():
    from seven_stars.level_config.chapter1 import LEVELS as CHAPTER1
    from seven_stars.level_config.chapter2 import LEVELS as CHAPTER2
    from seven_stars.level_config.level import run_spec
    from seven_stars.level_config.trials import TRIALS
    from seven_stars.Challenge import play_trial

    levels = {**CHAPTER1, **CHAPTER2}
    records = []

    def level_runner(level_no):
        spec = levels.get(level_no)
        if spec is None:
            return lambda player: None
        return lambda player: run_spec(player, spec, level_no)

    last = max([20, *levels.keys()])
    for level_no in range(1, last + 1):
        runner = level_runner(level_no)
        for scenario in SCENARIOS:
            records.append(_run_one(runner, 'level', level_no, scenario))

    for name in TRIAL_FIRST_PASS:
        runner = (lambda player, n=name: play_trial(player, n))
        for scenario in SCENARIOS:
            records.append(
                _run_one(runner, 'trial', name, scenario, prepare=_prepare_trial(name))
            )

    return records


def _describe_diff(old, new, limit=6):
    shown = 0
    for a, b in zip(old, new):
        if a == b:
            continue
        shown += 1
        print(f'\n--- 差异：{a["kind"]} {a["id"]} / {a["scenario"]} ---')
        left = json.dumps(a, ensure_ascii=False, indent=1).splitlines()
        right = json.dumps(b, ensure_ascii=False, indent=1).splitlines()
        for line in list(difflib.unified_diff(left, right, '快照', '当前', lineterm='', n=1))[:30]:
            print(line)
        if shown >= limit:
            print('\n（仅显示前几处差异）')
            break


def main():
    parser = argparse.ArgumentParser(description='关卡 / 试炼流程回归快照')
    parser.add_argument('--update', action='store_true', help='用当前结果覆盖快照')
    args = parser.parse_args()

    current = collect()

    if args.update:
        SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
        with open(SNAPSHOT, 'w', encoding='utf-8') as f:
            json.dump(current, f, ensure_ascii=False, indent=1)
        print(f'已写入 {SNAPSHOT}（{len(current)} 条记录）')
        return 0

    if not SNAPSHOT.exists():
        print(f'缺少快照文件：{SNAPSHOT}\n先执行 python tools/level_snapshot.py --update 生成')
        return 1

    with open(SNAPSHOT, encoding='utf-8') as f:
        expected = json.load(f)

    if expected != current:
        print(f'关卡行为与快照不一致：{SNAPSHOT}')
        _describe_diff(expected, current)
        return 1

    print(f'OK：{len(current)} 条记录与快照完全一致')
    return 0


if __name__ == '__main__':
    sys.exit(main())
