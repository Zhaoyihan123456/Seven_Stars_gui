"""AI 策略集合。

所有策略对外统一为同一签名：

    policy(s1, s2, a2, P, f1, f2, enemy_actions=None) -> (action_id, text)

- s1：AI 当前的气
- s2：玩家当前的气
- a2：玩家上一回合的招式 id
- P：变手概率
- f1 / f2：AI / 玩家当前印记
- enemy_actions：玩家当前出战招式 id 集合（可选）

传入 enemy_actions 后，AI 会读取玩家当前装备的招式，并在出招前做三件事：
1. 避开能被玩家装备的招式直接击败的动作；
2. 玩家有硬防时，优先使用能击破它的攻击；
3. 玩家没有小防时，在原本要出七星/小防时改为进攻。
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import wraps
from typing import Mapping

import numpy as np
from seven_stars.basic_information import action_ids, action_info, basic_policy


MAX_QI = (0, 0, 1, 3, 3, 4)
MAX_HARM = (0, 1.5, 2, 3.5, 4, 5)
MAX_HARM_DRAGON = (0, 1.9, 2, 3.9, 4, 5)
MAX_HARM_KNIFE = (0, 1.5, 2, 3.75, 4, 5)
MAX_ACTION_CLAW = (0, 9, 3, 10, 5, 8)
MAX_ACTION_KNIFE = (0, 9, 3, 14, 5, 8)
MAX_ACTION_QINGLONG = (0, 19, 3, 20, 5, 8)
MAX_ACTION_DRAGON = (0, 26, 3, 20, 5, 8)

# 每个策略可以使用的攻击招式（用于读取玩家出战后做安全替换）。
POLICY_ATTACK_POOLS = {
    'policy0': (2, 3, 4, 5),
    'policy1': (3, 5, 6, 7, 8),
    'policy2': (3, 5, 6, 7, 8),
    'policy_sky_horse': (3, 5, 6, 7, 8),
    'policy3': (3, 5, 8, 9, 10),
    'policy4': (3, 5, 8, 9, 10, 12),
    'policy_kinfe': (3, 5, 9, 13, 14),
    'policy5': (3, 5, 8, 19, 20),
    'policy6': (3, 5, 8, 18, 19, 20),
    'policy7': (3, 5, 8, 20, 26, 27),
    'policy8': (3, 5, 8, 18, 20, 26, 27),
    'policy_dragon': (3, 5, 8, 18, 19, 20, 26, 27, 28),
    'policy9': (3, 5, 8, 18, 20, 26, 27),
}
VALID_ACTION_IDS = frozenset(action_ids.values())


@dataclass(frozen=True)
class BattleContext:
    """策略一次出招所需的全部上下文。"""

    own_qi: float
    enemy_qi: float
    enemy_last_action: int
    change_prob: float
    own_signals: Mapping[int, int]
    enemy_signals: Mapping[int, int]
    enemy_actions: frozenset[int] = frozenset()


def _normalize_loadout(actions) -> frozenset[int]:
    """把玩家出战的招式列表规整成合法的动作 id 集合。"""
    if not actions:
        return frozenset()
    if isinstance(actions, (str, int, np.integer)):
        actions = (actions,)
    normalized = set()
    for item in actions:
        if isinstance(item, str):
            action_id = action_ids.get(item)
        else:
            try:
                action_id = int(item)
            except (TypeError, ValueError):
                action_id = None
        if action_id in VALID_ACTION_IDS:
            normalized.add(action_id)
    return frozenset(normalized)


def _available_action(action_id, qi, signals):
    """招式当前是否付得起费用、满足印记要求。"""
    info = action_info[action_id]
    if info.get('cost', 0) > qi:
        return False
    for need, count in info.get('base', {}).items():
        if signals.get(need, 0) < count:
            return False
    return True


def _action_damage(action_id, signals):
    """攻击招式的当前伤害（含剁这类随印记变化的招式）。"""
    info = action_info[action_id]
    if info.get('type') != 'attack':
        return 0
    damage = info.get('damage', 0)
    if isinstance(damage, (list, tuple)):
        index = max(0, min(int(signals.get(action_id, 0)), len(damage) - 1))
        return damage[index]
    return damage


def _exposed_to_enemy(action_id, context, enemy_available):
    """当前动作会不会被玩家装备的某个动作直接击败。"""
    info = action_info[action_id]
    action_type = info.get('type')
    if action_type == 'energy':
        return any(action_info[enemy]['type'] == 'attack' for enemy in enemy_available)
    if action_id == 1:
        return 15 in enemy_available
    if action_type == 'hardguard':
        return any(
            enemy == 16 or enemy in info.get('envy', ())
            for enemy in enemy_available
        )
    if action_type == 'attack':
        own_damage = _action_damage(action_id, context.own_signals)
        for enemy in enemy_available:
            if enemy in info.get('envy', ()):
                return True
            if (
                action_info[enemy]['type'] == 'attack'
                and _action_damage(enemy, context.enemy_signals) > own_damage
            ):
                return True
        return False
    return False


def _winning_actions(enemy_available):
    """玩家装备的招式所惧怕的动作集合。"""
    winning = set()
    for enemy in enemy_available:
        winning.update(action_info[enemy].get('envy', ()))
    return winning


def _best_attack(context, attack_pool, enemy_available, required=None):
    candidates = []
    for action_id in attack_pool:
        if action_info[action_id]['type'] != 'attack':
            continue
        if not _available_action(action_id, context.own_qi, context.own_signals):
            continue
        if _exposed_to_enemy(action_id, context, enemy_available):
            continue
        if required is not None and action_id not in required:
            continue
        candidates.append(action_id)
    if not candidates:
        return None
    return max(
        candidates,
        key=lambda action_id: (
            _action_damage(action_id, context.own_signals),
            -action_info[action_id].get('cost', 0),
            action_id,
        ),
    )


def _safe_fallback(context, enemy_available):
    for action_id in (1, 0):
        if _available_action(action_id, context.own_qi, context.own_signals) and not _exposed_to_enemy(
            action_id, context, enemy_available
        ):
            return action_id
    return None


def _adapt_to_loadout(action, context, attack_pool):
    if not context.enemy_actions:
        return action
    enemy_available = [
        action_id
        for action_id in context.enemy_actions
        if _available_action(action_id, context.enemy_qi, context.enemy_signals)
    ]
    if not enemy_available:
        return action

    winning = _winning_actions(enemy_available)
    if action in (0, 1) and winning:
        candidate = _best_attack(context, attack_pool, enemy_available, required=winning)
        if candidate is not None:
            return candidate
    if action in (0, 1) and 1 not in context.enemy_actions:
        candidate = _best_attack(context, attack_pool, enemy_available)
        if candidate is not None:
            return candidate
    if _exposed_to_enemy(action, context, enemy_available):
        candidate = _best_attack(context, attack_pool, enemy_available)
        if candidate is not None:
            return candidate
        fallback = _safe_fallback(context, enemy_available)
        if fallback is not None:
            return fallback
    return action


def _policy_rule(decide):
    """统一策略签名，并在返回前根据玩家出战招式做调整。"""
    attack_pool = POLICY_ATTACK_POOLS[decide.__name__]

    @wraps(decide)
    def wrapper(s1, s2, a2, P, f1, f2, enemy_actions=None):
        action, text = decide(s1, s2, a2, P, f1, f2)
        context = BattleContext(
            own_qi=s1,
            enemy_qi=s2,
            enemy_last_action=a2,
            change_prob=P,
            own_signals=f1 or {},
            enemy_signals=f2 or {},
            enemy_actions=_normalize_loadout(enemy_actions),
        )
        adapted = _adapt_to_loadout(action, context, attack_pool)
        if adapted != action:
            old_name = action_info[action]['name']
            new_name = action_info[adapted]['name']
            note = f'AI根据你的出战招式，将{old_name}调整为{new_name}'
            text = f'{text}；{note}' if text else note
            action = adapted
        return action, text

    wrapper.attack_pool = attack_pool
    return wrapper


def _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm):
    if a2 == 0:
        if s1 == 0:
            a = 0
        elif action_info[a]['type'] != 'attack':
            a = maxaction[1]
    elif a2 == 1:
        if maxxiqi[min(s1, 5)] > s2:
            a = maxaction[min(s1, 5)]
        else:
            a = 0
    elif action_info[a2]['type'] == 'attack':
        damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
        if damage < maxharm[min(s1, 5)]:
            a = maxaction[min(s1, 5)]
        else: a = 1
    if maxxiqi[min(s1, 5)] > s2:
        a = maxaction[min(s1, 5)]       
    
    return a


def _change_text(base, action):
    """变手时的统一播报文本。"""
    return (
        f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, '
        f'他变成了{action_info[action]["name"]}'
    )


@_policy_rule
def policy0(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    a = basic_policy(s1, s2)
    return a, None

@_policy_rule
def policy1(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    a = basic_policy(s1, s2)
    if a == 2:
        a = 6
    if a == 4:
        a = 7
    if s2 <= 3 and s1 >= 5:
        a = 8 
    return a, None

@_policy_rule
def policy2(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    a = basic_policy(s1, s2)
    if a == 2:
        a = 6
    if a == 4:
        a = 7
    if s2 <= 3 and s1 >= 5:
        a = 8 
    p = np.random.random()
    base = a
    if p <= P:
        
        if a2 == 0:
            if s1 == 0:
                a = 0
            else:
                a = 6
        elif a2 == 1:
            if s1 - s2 >= 2:
                a = min(s1 + 1, 5)
                if s2 == 3: a = 8
            else:
                a = 0
        else:
            if s1 < action_info[a2]['cost']:
                a = 1
            elif s1 == action_info[a2]['cost']:
                if a2 == 4: a = 7
                if a2 == 2: a = 6
                else: a = 1
            else:
                if action_info[a2]['cost'] == 1: a = 3
                if action_info[a2]['cost'] == 2: a = 7
                if action_info[a2]['cost'] == 3: a = 5
                if action_info[a2]['cost'] == 4: a = 8
        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy_sky_horse(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    a = basic_policy(s1, s2)
    if a == 2:
        a = 6
    if a == 4:
        a = 7
    if s2 <= 3 and s1 >= 5:
        a = 8 
    p = np.random.random()
    base = a
    if p <= P:
        
        if a2 == 0:
            if s1 == 0:
                a = 0
            else:
                a = 6
        elif a2 == 1:
            if s1 - s2 >= 2:
                a = min(s1 + 1, 5)
                if s2 == 3: a = 8
            else:
                a = 0
        else:
            if s1 < action_info[a2]['cost']:
                a = 1
            elif s1 == action_info[a2]['cost']:
                if a2 == 4: a = 7
                if a2 == 2: a = 6
                else: a = 1
            else:
                if action_info[a2]['cost'] <= 3:
                    a = int(action_info[a2]['cost'] + 2)
                else: a = 8

    if a == 6 and a2 == 1:
        a = 0
    if a == 0 and s1 >= 1 and (a2 == 0 or a2 == 2):
        a = 6
    
    if a != base:
        text = _change_text(base, a)
        return a, text
    
    return a, None

@_policy_rule
def policy3(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM
    maxaction = MAX_ACTION_CLAW
    a = basic_policy(s1, s2)
    if a == 2:
        a = 9
    if a == 4:
        a = 10
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 10
    p = np.random.random()
    base = a
    if p <= P:
        
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)

        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy4(s1, s2, a2, P, f1, f2): # 羊角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM
    maxaction = MAX_ACTION_CLAW
    a = basic_policy(s1, s2)
    if a == 2:
        a = 9
    if a == 4:
        a = 10
    if s2 < 4 and a == 1:
        a = 11
    if s2 < 4 and maxxiqi[min(s1, 5)] < s2 and s1 != 0:
        if np.random.random() < 0.3:
            a = 11
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 10
    if s2 < 4 and f1.get(11, 0) >= 5 and s1 >= 1:
        a = 12
    p = np.random.random()
    base = a
    if p <= P: 
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if s2 < 4 and a == 1:
            a = 11
        if f1.get(11, 0) >= 5 and s1 >= 1:
            a = 12
        if a2 == 13 and a == 11:
            a = 1
        if a != base:
            text = _change_text(base, a)
            return a, text
    return a, None

@_policy_rule
def policy_kinfe(s1, s2, a2, P, f1, f2):
    maxxiqi = MAX_QI
    maxharm = MAX_HARM_KNIFE
    maxaction = MAX_ACTION_KNIFE
    a = basic_policy(int(s1), s2)
    if s1 >= 0.2 and s2 == 0:
        p = np.random.random()
        if p <= 0.7: a = 13
        else: a = 0
    if maxxiqi[min(int(s1), 5)] > s2:
        a = maxaction[min(int(s1), 5)]
    if a == 2:
        a = 9
        if action_info[13]['damage'][f1.get(13, 0)] >= 1.5: a = 13
    if a == 4:
        a = 14

    base = a

    if np.random.random() <= P:
        a = _change_action(a, a2, int(s1), s2, f2, maxxiqi, maxaction, maxharm)
        if a2 == 0 and s1 >= 0.2: a = 13
        if action_info[a2]['type'] == 'attack':
            damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
            if action_info[13]['damage'][f1.get(13, 0)] > damage:
                a = 13
        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy5(s1, s2, a2, P, f1, f2): # 青龙
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM_DRAGON
    maxaction = MAX_ACTION_QINGLONG
    a = basic_policy(s1, s2)
    if a == 2:
        a = 19
    if a == 4:
        a = 20
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 20
    if maxxiqi[min(int(s1), 5)] > s2:
        a = maxaction[min(int(s1), 5)]

    p = np.random.random()
    base = a
    if p <= P:
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)

        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy6(s1, s2, a2, P, f1, f2): # 青龙 + 三角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM_DRAGON
    maxaction = MAX_ACTION_QINGLONG
    a = basic_policy(s1, s2)
    if a == 2:
        a = 19
    if a == 4:
        a = 20
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 20

    if maxxiqi[min(s1, 5)] <= s2 and s1 != 0:
        if np.random.random() < 0.3:
            a = 17

    if a == 1 and np.random.random() < 0.5:
        a = 17

    if s1 > s2 and f1.get(17, 0) >= 1:
        a = 18
    if s1 == s2 and s1 >= 1 and f1.get(17, 0) >= 1 and np.random.random() < 0.5:
        a = 18

    if maxxiqi[min(int(s1), 5)] > s2:
        a = maxaction[min(int(s1), 5)]

    if a == 3 and  f1.get(17, 0) >= 1:
        a = 18

    p = np.random.random()
    base = a
    if p <= P:
        
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if a2 not in [2, 19, 20] and a == 1:
            a = 17
        if action_info[a2]['type'] == 'attack':
            damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
            if damage < 2 and s1 == 1 and f1.get(17, 0) >= 1:
                a = 18
        if s1 == 1 and s2 == 0 and f1.get(17, 0) >= 1:
            a = 18
        
        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy7(s1, s2, a2, P, f1, f2): # 赤龙
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM_DRAGON
    maxaction = MAX_ACTION_DRAGON
    a = basic_policy(s1, s2)
    if a == 2:
        a = 26
    if a == 4:
        a = 20
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 20

    if s1 >= 2 and s2 == s1 and np.random.random() < 0.3:
        a = 27

    if maxxiqi[min(int(s1), 5)] > s2:
        a = maxaction[min(int(s1), 5)]

    if s1 >= 2 and s2 > s1 and np.random.random() < 0.8:
        a = 27


    p = np.random.random()
    base = a
    if p <= P:
        
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if s1 >= 2 and action_info[a2]['type'] == 'attack':
            a = 27

        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy8(s1, s2, a2, P, f1, f2): # 赤龙 + 三角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM_DRAGON
    maxaction = MAX_ACTION_DRAGON
    a = basic_policy(s1, s2)
    if a == 2:
        a = 26
    if a == 4:
        a = 20
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 20

    if s1 >= 2 and s2 == s1 and np.random.random() < 0.3:
        a = 27

    if s1 >= 2 and s2 > s1 and np.random.random() < 0.8:
        a = 27


    if maxxiqi[min(s1, 5)] <= s2 and s1 != 0:
        if np.random.random() < 0.3:
            a = 17
    if a == 1 and np.random.random() < 0.5:
            a = 17

    if s1 > s2 and f1.get(17, 0) >= 1:
        a = 18
    if s1 == s2 and s1 >= 1 and f1.get(17, 0) >= 1 and np.random.random() < 0.5:
        a = 18

    if maxxiqi[min(int(s1), 5)] > s2:
        a = maxaction[min(int(s1), 5)]

    if a == 3 and  f1.get(17, 0) >= 1:
        a = 18

    p = np.random.random()
    base = a
    if p <= P:
        
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if s1 >= 2 and action_info[a2]['type'] == 'attack':
            a = 27
        if a2 not in [2, 19, 20] and a == 1:
            a = 17

        if action_info[a2]['type'] == 'attack':
            damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
            if damage < 2 and s1 == 1 and f1.get(17, 0) >= 1:
                a = 18
        if s1 == 1 and s2 == 0 and f1.get(17, 0) >= 1:
            a = 18
             
        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy_dragon(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM_DRAGON
    maxaction = MAX_ACTION_DRAGON
    a = basic_policy(s1, s2)
    if a == 2:
        a = 26
    if a == 4:
        a = 20
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 20

    if s1 >= 2 and s2 == s1 and np.random.random() < 0.3:
        a = 27

    if s1 >= 2 and s2 > s1 and np.random.random() < 0.8:
        a = 27

    if maxxiqi[min(s2, 5)] > s1 and np.random.random() < 0.5:
        a = 17
        
    if s1 > s2 and f1.get(17, 0) >= 1:
        a = 18
    if s1 == s2 and s1 >= 1 and f1.get(17, 0) >= 1 and np.random.random() < 0.5:
        a = 18

    if maxxiqi[min(int(s1), 5)] > s2:
        a = maxaction[min(int(s1), 5)]

    if a == 3 and  f1.get(17, 0) >= 1:
        a = 18

    if f1.get(26, 0) > f1.get(19, 0) and a == 26:
        a = 19
        
    if f1.get(19, 0) >= 1 and f1.get(26, 0) >= 1 and s1 >= 2:
        a = 28
    p = np.random.random()
    base = a
    if p <= P:
        
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if s1 >= 2 and action_info[a2]['type'] == 'attack':
            a = 27
        if a2 not in [2, 19, 20] and a == 1:
            a = 17

        if action_info[a2]['type'] == 'attack':
            damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
            if damage < 2 and s1 == 1 and f1.get(17, 0) >= 1:
                a = 18
        if s1 == 1 and s2 == 0 and f1.get(17, 0) >= 1:
            a = 18

        if f1.get(19, 0) >= 1 and f1.get(26, 0) >= 1 and s1 >= 2:
            a = 28
             
        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

@_policy_rule
def policy9(s1, s2, a2, P, f1, f2): # 赤龙 + 青龙 + 三角 + 羊角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = MAX_QI
    maxharm = MAX_HARM_DRAGON
    maxaction = MAX_ACTION_DRAGON
    a = basic_policy(s1, s2)
    if a == 2:
        a = 26
    if a == 4:
        a = 20
    if s2 <= 3 and s1 >= 5:
        a = 8 
    if s2 <= 2 and s1 >= 3:
        a = 20

    if s1 >= 2 and s2 == s1 and np.random.random() < 0.3:
        a = 27

    if s1 >= 2 and s2 > s1 and np.random.random() < 0.8:
        a = 27


    if maxxiqi[min(s1, 5)] <= s2 and s1 != 0:
        if np.random.random() < 0.3:
            a = 17
    if a == 1 and np.random.random() < 0.5:
            a = 17

    if s1 > s2 and f1.get(17, 0) >= 1:
        a = 18
    if s1 == s2 and s1 >= 1 and f1.get(17, 0) >= 1 and np.random.random() < 0.5:
        a = 18

    if maxxiqi[min(int(s1), 5)] > s2:
        a = maxaction[min(int(s1), 5)]

    if a == 3 and  f1.get(17, 0) >= 1:
        a = 18

    p = np.random.random()
    base = a
    if p <= P:
        
        a = _change_action(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if s1 >= 2 and action_info[a2]['type'] == 'attack':
            a = 27
        if a2 not in [2, 19, 20] and a == 1:
            a = 17

        if action_info[a2]['type'] == 'attack':
            damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
            if damage < 2 and s1 == 1 and f1.get(17, 0) >= 1:
                a = 18
        if s1 == 1 and s2 == 0 and f1.get(17, 0) >= 1:
            a = 18
             
        if a != base:
            text = _change_text(base, a)
            return a, text

    return a, None

# 兼容旧拼写（原代码为 policy_kinfe）
policy_knife = policy_kinfe

__all__ = [
    'MAX_QI', 'MAX_HARM', 'MAX_HARM_DRAGON', 'MAX_HARM_KNIFE',
    'MAX_ACTION_CLAW', 'MAX_ACTION_KNIFE', 'MAX_ACTION_QINGLONG', 'MAX_ACTION_DRAGON',
    'BattleContext',
    'policy0', 'policy1', 'policy2', 'policy3', 'policy4', 'policy5',
    'policy6', 'policy7', 'policy8', 'policy9',
    'policy_sky_horse', 'policy_kinfe', 'policy_knife', 'policy_dragon',
]
