# -*- coding: utf-8 -*-
"""图鉴回归：数据覆盖、文本生成、界面导航（无需 pytest）。

运行：python tests/test_codex.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from seven_stars.basic_information import action_ids
from seven_stars.codex import (
    ENEMY_ABILITIES,
    GROUP_STORIES,
    MOVE_GROUPS,
    SKILL_ENTRIES,
    enemy_lines,
    introduce,
    move_lines,
    skill_lines,
)
from tests.support import make_test_player


def test_move_coverage():
    grouped = [action_id for _, ids in MOVE_GROUPS for action_id in ids]
    # 诛神是调试招式，不进图鉴
    expected = set(action_ids.values()) - {-1}
    assert len(grouped) == len(set(grouped)), '同一招式出现在多个分组'
    assert set(grouped) == expected, '有招式没进图鉴，或图鉴里有不存在的 id'

    for action_id in expected:
        lines = move_lines(action_id)
        assert lines, f'招式 {action_id} 没有内容'
        assert lines[0].startswith('名称：')
        assert any(line.startswith('类型：') for line in lines)
        assert any(line.startswith(('耗气：', '加气：')) for line in lines)
        assert all(isinstance(line, str) for line in lines)

    # 调试招式「诛神」不出现在图鉴里，也不出现在克制列表里
    assert '诛神' not in '\n'.join(move_lines(11))
    assert '诛神' not in '\n'.join(move_lines(17))
    assert '诛神' not in '\n'.join(move_lines(22))


def test_story_layout():
    # 基础招式：故事直接跟在介绍下方，不加标题
    light = '\n'.join(move_lines(2))
    assert '光波是这个游戏里最普通的技能。' in light
    assert '小故事' not in light

    # 天马：故事在"选择具体招式"的系列页，不在单个招式的详情里
    assert '你是一只天马' not in '\n'.join(move_lines(6))
    assert any('你是一只天马' in line for line in GROUP_STORIES['天马'])

    # 其余非基础系列的预留位置
    for title in ('狗爪', '羊角', '剁', '魔火', '三角', '青龙', '陶碗', '铁索', '赤龙', '金龙'):
        assert title in GROUP_STORIES


def test_skill_entries():
    names = [entry['name'] for entry in SKILL_ENTRIES]
    assert len(names) == len(set(names)), '技能重名'
    player = make_test_player()
    for entry in SKILL_ENTRIES:
        lines = skill_lines(player, entry)
        assert lines[0].startswith('名称：')
        assert any(line.startswith('状态：') for line in lines)


def test_enemy_entries():
    names = [entry['name'] for entry in ENEMY_ABILITIES]
    assert len(names) == len(set(names)), '敌方能力重名'
    for entry in ENEMY_ABILITIES:
        lines = enemy_lines(entry)
        assert lines[0].startswith('名称：')
        assert any(line.startswith('触发：') for line in lines)


def test_ui_navigation():
    from seven_stars import ui

    logs = []
    ui.cls = lambda: None
    ui.header = lambda title: logs.append(str(title))
    ui.print = lambda *args, **kwargs: logs.append(' '.join(str(a) for a in args))

    script = [
        'moves', 0, 2, 'ok', 'Q',      # 招式 → 基础 → 光波 → 返回 → 返回系列列表
        1, 'Q',                        # 天马系列（看故事）→ 返回
        'Q',                           # 招式系列 → 返回图鉴
        'skills', 0, 'ok', 'Q',        # 技能 → 忍耐 → 返回 → 返回图鉴
        'enemy', 2, 'ok', 'Q', 'Q',    # 敌方能力 → 失明诅咒 → 返回 → 退出
    ]
    ui.input = lambda choices, prompt='': script.pop(0) if script else 'Q'

    introduce(make_test_player())

    text = '\n'.join(logs)
    for expected in ('图鉴', '光波', '最伟大的光', '你是一只天马', '忍耐', '失明诅咒'):
        assert expected in text, f'界面里没有出现：{expected}'


def main():
    for test in (test_move_coverage, test_story_layout, test_skill_entries,
                 test_enemy_entries, test_ui_navigation):
        test()
    move_count = sum(len(ids) for _, ids in MOVE_GROUPS)
    print(f'CODEX TESTS OK: {move_count} 个招式 / {len(SKILL_ENTRIES)} 个技能 / '
          f'{len(ENEMY_ABILITIES)} 个敌方能力')
    return 0


if __name__ == '__main__':
    sys.exit(main())
