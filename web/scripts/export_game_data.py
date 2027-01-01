# -*- coding: utf-8 -*-
"""把桌面版的静态内容导出给 TypeScript 网页版使用。

这个脚本不参与网页运行，只在桌面版数据变更后用于同步：

    python web/scripts/export_game_data.py

导出内容：
- actions.json：招式数值、名称与 id；
- levels.json：第 1–20 关的回合、奖励与解锁；
- trials.json：战斗试炼（不含问答式的魔火试炼）；
- codex.json：图鉴用的招式故事、技能条目、敌方能力和招式分组。

网页版会删除冰湖迷宫与月球降落者：
- 第 2 关的迷宫回合改为一场 02 号 AI 再战；
- 第 5 关的月球回合改为一场 05 号 AI 再战；
- 移除「小游戏」菜单与小游戏的解锁操作；
- 魔火残魂2 改由新的「冰原试炼」获得（新试炼在 TypeScript 中定义）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from seven_stars import codex  # noqa: E402
from seven_stars.basic_information import action_ids, action_info  # noqa: E402
from seven_stars.level_config import chapter1, chapter2, trials  # noqa: E402

OUT = ROOT / 'web' / 'src' / 'data'
OUT.mkdir(parents=True, exist_ok=True)


def op_to_dict(op):
    """把 level_config.spec 里的 Op 转成可序列化 JSON。"""
    name = type(op).__name__

    if name == 'Say':
        if op.text == '解锁小游戏!':
            return None
        return {'type': 'say', 'text': op.text}
    if name == 'Gold':
        return {'type': 'gold', 'amount': op.amount}
    if name == 'Advance':
        return {'type': 'advance'}
    if name == 'UnlockMenu':
        if op.key == '5':  # 网页版没有小游戏菜单
            return None
        return {'type': 'unlockMenu', 'label': op.label, 'key': op.key}
    if name == 'UnlockPuzzle':
        return {'type': 'unlockPuzzle', 'name': op.name}
    if name == 'UnlockChallenge':
        return {
            'type': 'unlockChallenge',
            'name': op.name,
            'announce': op.announce,
        }
    if name == 'UnlockGame':
        return None
    if name == 'Pass':
        return {'type': 'pass', 'name': op.name}
    if name == 'UnlockSkill':
        return {'type': 'unlockSkill', 'name': op.name, 'skillId': op.skill_id}
    if name == 'Tokens':
        return {'type': 'tokens', 'name': op.name, 'amount': op.amount}
    if name == 'Shards':
        return {'type': 'shards', 'name': op.name, 'amount': op.amount}
    if name == 'Wait':
        return {'type': 'wait', 'seconds': op.seconds}
    if name == 'Confirm':
        return {
            'type': 'confirm',
            'label': op.label,
            'value': op.value,
            'prompt': op.prompt,
        }
    if name == 'Run':
        story = {
            '_chapter1_end_story': 'chapter1',
            '_chapter2_end_story': 'chapter2',
        }
        return {'type': 'run', 'story': story.get(op.func.__name__, op.func.__name__)}
    if name == 'Chance':
        return {
            'type': 'chance',
            'prob': op.prob,
            'unlessPass': op.unless_pass,
            'ops': [d for item in op.ops if (d := op_to_dict(item)) is not None],
        }
    raise ValueError(f'未知奖励操作: {name}')


def ops_to_list(reward):
    return [d for op in reward.ops if (d := op_to_dict(op)) is not None]


def first_pass_name(spec):
    """试炼的 first_when = first_clear_without('凭证名')。"""
    if spec.first_when is None:
        return None
    try:
        return spec.first_when.__closure__[0].cell_contents
    except (AttributeError, IndexError, TypeError):
        return None


def serialize_round(rnd, level_no, index):
    """把小游戏回合替换为网页版可用的再战场合。"""
    if rnd.agent is not None:
        return {
            'text': rnd.text,
            'policy': rnd.agent.policy.__name__,
            'p': rnd.p,
            'skills': rnd.skills,
        }

    if level_no == 2 and index == 1:
        return {
            'text': '你战胜了02号AI!, \n 02号AI表示不服, 要求再战',
            'policy': 'policy1',
            'p': -1,
            'skills': None,
        }
    if level_no == 5 and index == 2:
        return {
            'text': '05号AI逃到冰原之上，追上去，别让他跑了',
            'policy': 'policy2',
            'p': 0.4,
            'skills': {'失明诅咒': {'prob': 0.8}, '无中生有': {'prob': 0.4}},
        }
    raise ValueError(f'网页版没有对应的小游戏替换: level {level_no} round {index}')


def serialize_spec(spec, level_no=None, trial=False):
    rounds = []
    for index, rnd in enumerate(spec.rounds):
        if level_no is not None:
            rounds.append(serialize_round(rnd, level_no, index))
        else:
            if rnd.agent is None:
                raise ValueError(f'试炼里出现小游戏: {spec}')
            rounds.append({
                'text': rnd.text,
                'policy': rnd.agent.policy.__name__,
                'p': rnd.p,
                'skills': rnd.skills,
            })

    data = {
        'name': spec.name,
        'intro': list(spec.intro),
        'rounds': rounds,
        'first': ops_to_list(spec.first),
        'replay': ops_to_list(spec.replay),
        'firstPass': first_pass_name(spec) if trial else None,
    }
    if not trial:
        # 网页版不需要 _unlock_lunar_after。
        data['after'] = None
    return data


def main():
    actions = {
        'actionIds': action_ids,
        'actionInfo': action_info,
    }
    (OUT / 'actions.json').write_text(
        json.dumps(actions, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    levels = {}
    for level_no, spec in sorted({**chapter1.LEVELS, **chapter2.LEVELS}.items()):
        levels[str(level_no)] = serialize_spec(spec, level_no=level_no)
    (OUT / 'levels.json').write_text(
        json.dumps(levels, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    trials_data = {}
    for name, spec in trials.TRIALS.items():
        trials_data[name] = serialize_spec(spec, trial=True)
    (OUT / 'trials.json').write_text(
        json.dumps(trials_data, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    codex_data = {
        'typeLabel': codex.TYPE_LABEL,
        'typeNote': codex.TYPE_NOTE,
        'moveGroups': codex.MOVE_GROUPS,
        'moveStories': {str(k): list(v) for k, v in codex.MOVE_STORIES.items()},
        'groupStories': {k: list(v) for k, v in codex.GROUP_STORIES.items()},
        'skillEntries': codex.SKILL_ENTRIES,
        'enemyAbilities': codex.ENEMY_ABILITIES,
    }
    (OUT / 'codex.json').write_text(
        json.dumps(codex_data, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    print(f'写入 {OUT}')


if __name__ == '__main__':
    main()
