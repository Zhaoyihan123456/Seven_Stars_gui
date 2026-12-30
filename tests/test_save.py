# -*- coding: utf-8 -*-
"""存档兼容性回归（无需 pytest）

覆盖：
1. v1 旧存档 → 新模型：与改造前加载器的结果逐字段一致；
2. v2 往返：save_game → load_game 状态不变；
3. 读 v1 不会改写文件，下一次存档才写 v2；
4. 损坏文件 / 未来版本 / .bak 回退。

运行：python tests/test_save.py
"""
import copy
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np

from seven_stars import save
from seven_stars.basic_information import action_ids
from seven_stars.main import Player
from tests.support import make_test_player

VALID_ACTIONS = set(action_ids.values())
TMP = ROOT / 'tests' / 'fixtures' / '_tmp_save.json'
CASES = json.loads((ROOT / 'tests' / 'fixtures' / 'save_v1_cases.json').read_text(encoding='utf-8'))


def norm(player):
    """与捕获期望时完全相同的归一化。"""
    adict = {int(k): v for k, v in player.actiondict.items() if int(k) in VALID_ACTIONS}
    alist = list(player.actionlist)
    slots = [alist[i] if (i in adict and i < len(alist)) else 0 for i in range(10)]
    cert = {k: v for k, v in dict(player.Certificate).items() if v is not False}
    return {
        'gold': player.gold,
        'progress': player.progress,
        'fail': player.fail,
        'slot_count': player.num_of_action,
        'slots': slots,
        'actiondict': {str(k): v for k, v in adict.items()},
        'allactiondict': {
            str(k): v for k, v in player.allactiondict.items() if int(k) in VALID_ACTIONS
        },
        'maindict': dict(player.maindict),
        'challenge_list': list(player.challenge_list),
        'gamedict': dict(player.gamedict),
        'Certificate': cert,
        'allskill': dict(player.skill_info.allskill),
        'my_skill': copy.deepcopy(dict(player.skill_info.my_skill)),
        'my_puzzle': dict(player.shop_info.my_puzzle),
        'puzzle_list': list(player.shop_info.puzzle_list),
        'puzzle_state': copy.deepcopy(list(player.shop_info.puzzle_state)),
    }


def clean_temp():
    for suffix in ('', '.bak', '.tmp'):
        try:
            (Path(str(TMP) + suffix)).unlink()
        except OSError:
            pass


def use_temp():
    save.SAVE_PATH = str(TMP)


def fail(name, detail=''):
    print(f'[FAIL] {name} {detail}')
    return 1


def test_v1_cases():
    failures = 0
    for case in CASES:
        clean_temp()
        TMP.write_text(json.dumps(case['save'], ensure_ascii=False), encoding='utf-8')
        use_temp()
        before = TMP.read_bytes()
        np.random.seed(0)
        player = save.load_game(Player)
        after = TMP.read_bytes()
        if player is None:
            failures += fail(f"v1/{case['name']}", 'load_game 返回 None')
            continue
        if before != after:
            failures += fail(f"v1/{case['name']}", '仅加载却改写了存档文件')
        got = norm(player)
        if got != case['expected']:
            failures += fail(f"v1/{case['name']}", '状态与旧加载器不一致')
            for key in case['expected']:
                if got.get(key) != case['expected'][key]:
                    print('   字段', key)
                    print('   期望', case['expected'][key])
                    print('   实际', got.get(key))
    return failures


def test_v1_then_save_v2():
    failures = 0
    clean_temp()
    case = CASES[0]
    TMP.write_text(json.dumps(case['save'], ensure_ascii=False), encoding='utf-8')
    use_temp()
    player = save.load_game(Player)
    if player is None:
        return fail('v1→v2', '加载失败')
    if not save.save_game(player):
        return fail('v1→v2', '保存失败')
    raw = json.loads(TMP.read_text(encoding='utf-8'))
    if raw.get('version') != 2:
        failures += fail('v1→v2', f"保存后 version={raw.get('version')}")
    if not TMP.with_suffix('.json.bak').exists():
        failures += fail('v1→v2', '没有生成 .bak 备份')
    return failures


def test_v2_roundtrip():
    failures = 0
    clean_temp()
    use_temp()
    player = make_test_player()
    expected = norm(player)
    if not save.save_game(player):
        return fail('v2 往返', 'save_game 失败')
    np.random.seed(0)
    loaded = save.load_game(Player)
    if loaded is None:
        return fail('v2 往返', 'load_game 返回 None')
    got = norm(loaded)
    if got != expected:
        failures += fail('v2 往返', '状态不一致')
        for key in expected:
            if got.get(key) != expected[key]:
                print('   字段', key)
                print('   期望', expected[key])
                print('   实际', got.get(key))
    if Path(str(TMP) + '.tmp').exists():
        failures += fail('v2 往返', '临时文件未清理')
    return failures


def test_corrupt_and_future():
    failures = 0
    clean_temp()
    use_temp()
    TMP.write_text('{ not json', encoding='utf-8')
    if save.load_game(Player) is not None:
        failures += fail('损坏存档', '应当返回 None')

    clean_temp()
    TMP.write_text(json.dumps({'version': 99, 'player': {}}), encoding='utf-8')
    use_temp()
    if save.load_game(Player) is not None:
        failures += fail('未来版本', '应当拒绝加载')

    # .bak 回退
    clean_temp()
    player = make_test_player()
    if not save.save_game(player):
        return failures + fail('.bak 回退', '首次保存失败')
    shutil.copy2(TMP, str(TMP) + '.bak')
    TMP.write_text('{ broken', encoding='utf-8')
    recovered = save.load_game(Player)
    if recovered is None or recovered.gold != player.gold:
        failures += fail('.bak 回退', '未从备份恢复')
    return failures


def main():
    total = 0
    for test in (test_v1_cases, test_v1_then_save_v2, test_v2_roundtrip,
                 test_corrupt_and_future):
        total += test()
    clean_temp()
    if total:
        print(f'SAVE TESTS FAILED: {total}')
        return 1
    print(f'SAVE TESTS OK: {len(CASES)} 个 v1 样本 + 往返 + 容错')
    return 0


if __name__ == '__main__':
    sys.exit(main())
