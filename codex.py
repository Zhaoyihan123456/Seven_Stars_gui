# -*- coding: utf-8 -*-
"""图鉴：招式 / 技能 / 敌方能力。

- 招式数值直接取自 `basic_information.action_info`，不手写，避免和结算脱节；
- 特殊效果（印记、消耗、克制、层数）由数据字段生成；
- 技能与敌方能力是固定文案，数值与 `Skill.py`、`level_config` 保持一致。
"""
import ui

from basic_information import action_info


# =============================================================================
# 招式
# =============================================================================
TYPE_LABEL = {
    'attack': '攻击',
    'energy': '能量',
    'guard': '防御',
    'hardguard': '硬防',
}

TYPE_NOTE = {
    'attack': '对拼：与攻击对拼时比较伤害，低者判负；克制能量',
    'energy': '定位：能量，不防御，被攻击命中即败',
    'guard': '定位：防御，可挡住攻击伤害；不防吸气',
    'hardguard': '定位：硬防，可挡住攻击伤害；被「三昧真火」击破',
}

# 按系列分组，顺序 = 图鉴里的显示顺序
MOVE_GROUPS = (
    ('基础', (0, 1, 2, 3, 4, 5)),
    ('天马', (6, 7, 8)),
    ('狗爪', (9, 10)),
    ('羊角', (11, 12)),
    ('剁', (13, 14)),
    ('魔火', (15, 16)),
    ('三角', (17, 18)),
    ('青龙', (19, 20, 21)),
    ('陶碗', (22, 23)),
    ('铁索', (24, 25)),
    ('赤龙', (26, 27)),
    ('金龙', (28,)),
)


def _fmt(value):
    """1.0 -> '1'，0.2 -> '0.2'，1.25 -> '1.25'。"""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return f'{value:g}'


def _percent(value):
    return f'{value * 100:.0f}%'


def move_lines(action_id):
    """生成一个招式的图鉴文本（数值 + 特殊效果）。"""
    info = action_info[action_id]
    lines = [
        f'名称：{info["name"]}',
        f'类型：{TYPE_LABEL[info["type"]]}',
    ]

    cost = info.get('cost', 0)
    if cost < 0:
        lines.append(f'耗气：{_fmt(cost)}（使用后获得 {_fmt(-cost)} 口气）')
    else:
        lines.append(f'耗气：{_fmt(cost)}')

    if 'damage' in info:
        damage = info['damage']
        if isinstance(damage, list):
            lines.append('伤害：' + ' / '.join(_fmt(x) for x in damage) + '（按印记层数循环）')
        else:
            lines.append(f'伤害：{_fmt(damage)}')

    xiqi = info.get('xiqi', 0)
    if xiqi:
        lines.append(f'吸气：{_fmt(xiqi)}（对方用防御抵挡时，额外消耗对方 {_fmt(xiqi)} 口气）')

    qiangxi = info.get('qiangxi', 0)
    if qiangxi:
        lines.append(f'强袭：{_fmt(qiangxi)}（对方用硬防抵挡时，额外消耗对方 {_fmt(qiangxi)} 口气）')

    lines.append('')
    lines.append(TYPE_NOTE[info['type']])

    if action_id == 1:
        lines.append('被「魔火」击穿')
    if action_id == 15:
        lines.append('击穿「小防」')
    if action_id == 16:
        lines.append('击穿硬防')

    if 'skill' in info:
        mark = action_info[info['skill']]['name']
        lines.append(f'印记：使用后获得 1 个「{mark}」印记')

    if 'base' in info:
        parts = [
            f'{_fmt(num)} 个「{action_info[mark]["name"]}」印记'
            for mark, num in info['base'].items()
        ]
        lines.append('消耗：' + '、'.join(parts) + '（印记不足时本回合判负）')

    if 'T' in info:
        lines.append(f'层数：每次使用叠 1 层，{_fmt(info["T"])} 层循环；伤害按当前层数取上面的数值')

    if 'envy' in info:
        # 诛神是调试招式，不在图鉴里露出
        names = '、'.join(
            action_info[x]['name'] for x in info['envy'] if x != -1
        )
        if names:
            lines.append(f'被击破：对方使用 {names} 时，此招判负')

    return lines


# =============================================================================
# 玩家技能
# =============================================================================
# 数值与 Skill.py 的技能学习/升级保持一致
SKILL_ENTRIES = (
    {
        'name': '忍耐',
        'unlock': '通关第 3 关后解锁',
        'trigger': '你使用「小防」时',
        'effect': '按概率获得 1 口气',
        'base': 0.15,
        'growth': 0.05,
        'max_level': 4,
        'notes': (),
    },
    {
        'name': '天马回收',
        'unlock': '合成「天马」后解锁',
        'trigger': '你使用「天马」，且对手使用「小防」或硬防时',
        'effect': '本次出招改为「七星」（不再造成伤害）',
        'base': 0.30,
        'growth': 0.15,
        'max_level': 3,
        'notes': (),
    },
    {
        'name': '旌旗',
        'unlock': '累计失败 100 次后获得',
        'trigger': '战斗失败后',
        'effect': '按概率重新挑战本场战斗',
        'base': 0.10,
        'growth': 0.05,
        'max_level': 3,
        'notes': ('免疫「失明诅咒」',),
    },
)


def _skill_status(player, name):
    learned = player.skill_info.my_skill.get(name)
    if learned:
        return (
            f'状态：已学习 {learned["level"]} 级 / 满级 {learned["maxlevel"]}，'
            f'当前触发概率 {_percent(learned["prob"])}'
        )
    if name in player.skill_info.allskill:
        return '状态：已解锁，尚未学习（可在「技能」界面学习）'
    return '状态：未解锁'


def skill_lines(player, entry):
    """生成一个技能的图鉴文本，并带上玩家当前状态。"""
    max_prob = entry['base'] + entry['growth'] * (entry['max_level'] - 1)
    lines = [
        f'名称：{entry["name"]}',
        f'获取：{entry["unlock"]}',
        f'触发：{entry["trigger"]}',
        f'效果：{entry["effect"]}',
        (
            f'概率：1 级 {_percent(entry["base"])}，'
            f'每升 1 级 +{_percent(entry["growth"])}，'
            f'满级 {entry["max_level"]} 级 {_percent(max_prob)}'
        ),
        _skill_status(player, entry['name']),
    ]
    for note in entry['notes']:
        lines.append(f'备注：{note}')
    return lines


# =============================================================================
# 敌方能力
# =============================================================================
ENEMY_ABILITIES = (
    {
        'name': '先发制人',
        'trigger': '战斗开始时',
        'effect': '敌方获得 1 口气',
        'notes': (),
    },
    {
        'name': '无中生有',
        'trigger': '每回合结束后（本回合未分胜负时）',
        'effect': '按概率让敌方获得 1 口气',
        'notes': ('强化版还会凭空获得「羊角」或「三角」印记',),
    },
    {
        'name': '失明诅咒',
        'trigger': '每回合开始时',
        'effect': '按概率发动，本回合你看不到双方的气',
        'notes': ('拥有技能「旌旗」时免疫',),
    },
    {
        'name': '大狗嚼嚼嚼',
        'trigger': '你使用「小防」、敌方使用「狗爪」时',
        'effect': '按概率击碎你的小防，本回合判负',
        'notes': (),
    },
    {
        'name': '龙行龘龘',
        'trigger': '你使用「小防」、敌方使用「青龙」或「赤龙」时',
        'effect': '按概率击碎你的小防，本回合判负',
        'notes': (),
    },
    {
        'name': '龙息回收',
        'trigger': '敌方使用「龙息」、你使用防御或硬防时',
        'effect': '按概率让敌方回复 2 口气',
        'notes': (),
    },
    {
        'name': '禁用技能',
        'trigger': '整场战斗',
        'effect': '你的「忍耐」「天马回收」失效',
        'notes': ('「旌旗」的复活不受影响',),
    },
    {
        'name': '变手',
        'trigger': '敌方每次出招前',
        'effect': '按概率根据你的出招改变自己的出招',
        'notes': ('概率因关卡/试炼而异；变手时会提示原本的招式',),
    },
)


def enemy_lines(entry):
    lines = [
        f'名称：{entry["name"]}',
        f'触发：{entry["trigger"]}',
        f'效果：{entry["effect"]}',
    ]
    for note in entry['notes']:
        lines.append(f'备注：{note}')
    return lines


# =============================================================================
# 界面
# =============================================================================
def _show(lines, title):
    ui.cls()
    ui.header(title)
    for line in lines:
        ui.print(line)
    ui.input([('返回', 'ok')], '')


def _choice_menu(title, choices, render, prompt):
    """通用列表：choices = [(按钮文字, 传给 render 的值)]。"""
    while True:
        ui.cls()
        ui.header(title)
        options = list(choices) + [('返回', 'Q')]
        x = ui.input(options, prompt=prompt)
        if x == 'Q':
            return
        _show(render(x), title)


def _move_group(group):
    title, action_ids_in_group = group
    choices = [(action_info[aid]['name'], aid) for aid in action_ids_in_group]
    _choice_menu(f'图鉴 · {title}', choices, move_lines, '选择招式')


def _moves_menu():
    while True:
        ui.cls()
        ui.header('图鉴 · 招式')
        ui.print('攻击对拼比伤害；能量被攻击克制；防御挡攻击；硬防怕三昧真火')
        choices = [(title, index) for index, (title, _) in enumerate(MOVE_GROUPS)]
        choices.append(('返回', 'Q'))
        x = ui.input(choices, prompt='选择招式系列')
        if x == 'Q':
            return
        _move_group(MOVE_GROUPS[x])


def _skills_menu(player):
    choices = [(entry['name'], index) for index, entry in enumerate(SKILL_ENTRIES)]
    _choice_menu('图鉴 · 技能', choices,
                 lambda index: skill_lines(player, SKILL_ENTRIES[index]), '选择技能')


def _enemy_menu():
    choices = [(entry['name'], index) for index, entry in enumerate(ENEMY_ABILITIES)]
    _choice_menu('图鉴 · 敌方能力', choices,
                 lambda index: enemy_lines(ENEMY_ABILITIES[index]), '选择能力')


def introduce(player):
    """图鉴入口：招式 / 技能 / 敌方能力。"""
    while True:
        ui.cls()
        ui.header('图鉴')
        ui.print('查阅招式数值、技能效果与敌方能力')
        x = ui.input([
            ('招式', 'moves'),
            ('技能', 'skills'),
            ('敌方能力', 'enemy'),
            ('退出', 'Q'),
        ], prompt='选择分类')
        if x == 'Q':
            return
        if x == 'moves':
            _moves_menu()
        elif x == 'skills':
            _skills_menu(player)
        elif x == 'enemy':
            _enemy_menu()
