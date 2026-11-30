import numpy as np

action_ids = {'诛神·创世之力' : -1,
              '七星' : 0,
              '小防' : 1,
              '光波' : 2,
              '六线' : 3,
              '点金手' : 4,
              '踏' : 5,
              '天马' : 6,
              '天马行空' : 7,
              '天马流星拳' : 8,
              '狗爪' : 9,
              '天狗食月' : 10,
              '羊角' : 11,
              '羊角刺' : 12,
              '剁' : 13,
              '剁铁如泥' : 14,
              '魔火' : 15,
              '三昧真火' : 16,
              '三角' : 17,
              '七零八落' : 18,
              '青龙' : 19,
              '神龙摆尾' : 20,
              '猛牛青龙斩' : 21,
              '陶碗' : 22,
              '金碗' : 23,
              '铁索' : 24,
              '八门金锁' : 25,
              '赤龙' : 26,
              '龙息' : 27,
              '金龙' : 28,
               }

action_info = [
    {'name' : '七星', 'type' : 'energy', 'cost' : -1, 'xiqi' : 0}, #0
    {'name' : '小防', 'type' : 'guard', 'cost' : 0, 'xiqi' : 0},
    {'name' : '光波', 'type' : 'attack', 'cost' : 1, 'damage' : 1, 'xiqi' : 0},
    {'name' : '六线', 'type' : 'attack', 'cost' : 2, 'damage' : 2, 'xiqi' : 1},
    {'name' : '点金手', 'type' : 'attack', 'cost' : 3, 'damage' : 3, 'xiqi' : 2},
    {'name' : '踏', 'type' : 'attack', 'cost' : 4, 'damage' : 4, 'xiqi' : 3}, # 5
    {'name' : '天马', 'type' : 'attack', 'cost' : 1, 'damage' : 1.25, 'xiqi' : 0},
    {'name' : '天马行空', 'type' : 'attack', 'cost' : 3, 'damage' : 3.25, 'xiqi' : 2},
    {'name' : '天马流星拳', 'type' : 'attack', 'cost' : 5, 'damage' : 5, 'xiqi' : 4},
    {'name' : '狗爪', 'type' : 'attack', 'cost' : 1, 'damage' : 1.5, 'xiqi' : 0},
    {'name' : '天狗食月', 'type' : 'attack', 'cost' : 3, 'damage' : 3.5, 'xiqi' : 3}, #10
    {'name' : '羊角', 'type' : 'hardguard', 'cost' : 0, 'xiqi' : 0, 'envy' : [5, 13, 14, -1], 'skill' : 11},
    {'name' : '羊角刺', 'type' : 'attack', 'cost' : 1, 'xiqi' : 3, 'damage' : 3.75, 'envy' : [14], 'base' : {11 : 5}},
    {'name' : '剁', 'type' : 'attack', 'cost' : 0.2, 'xiqi' : 0, 'T' : 5, 'damage' : [0.5, 0.75, 1, 1.25, 1.75]},
    {'name' : '剁铁如泥', 'type' : 'attack', 'cost' : 3, 'damage' : 3.75, 'xiqi' : 3},
    {'name' : '魔火', 'type' : 'energy', 'cost' : 2, 'xiqi' : 0}, #15
    {'name' : '三昧真火', 'type' : 'guard', 'cost' : 3, 'xiqi' : 0},
    {'name' : '三角', 'type' : 'hardguard', 'cost' : 0, 'xiqi' : 0, 'envy' : [2, 19, 20, 21, -1], 'skill' : 17},
    {'name' : '七零八落', 'type' : 'attack', 'cost' : 1, 'xiqi' : 1, 'damage' : 2,  'base' : {17 : 1}},
    {'name' : '青龙', 'type' : 'attack', 'cost' : 1, 'damage' : 1.9, 'xiqi' : 0, 'skill' : 19},
    {'name' : '神龙摆尾', 'type' : 'attack', 'cost' : 3, 'damage' : 3.9, 'xiqi' : 3}, #20
    {'name' : '猛牛青龙斩', 'type' : 'attack', 'cost' : 7, 'damage' : 7, 'xiqi' : 7, 'qiangxi' : 3},
    {'name' : '陶碗', 'type' : 'hardguard', 'cost' : 0, 'xiqi' : 0, 'envy' : [4, 24, 25, -1], 'skill' : 22},
    {'name' : '金碗', 'type' : 'energy', 'cost' : -5, 'xiqi' : 0, 'base' : {22 : 3}},
    {'name' : '铁索', 'type' : 'attack', 'cost' : 1, 'damage' : 1.75, 'xiqi' : 0},
    {'name' : '八门金锁', 'type' : 'attack', 'cost' : 3, 'damage' : 3.75, 'xiqi' : 3}, #25
    {'name' : '赤龙', 'type' : 'attack', 'cost' : 1, 'damage' : 1.9, 'xiqi' : 0, 'skill' : 26},
    {'name' : '龙息', 'type' : 'attack', 'cost' : 2, 'damage' : 6, 'xiqi' : 0},
    {'name' : '金龙', 'type' : 'attack', 'cost' : 2, 'damage' : 5, 'xiqi' : 4, 'qiangxi' : 1, 'base' : {19 : 1, 26 : 1}}
]

action_info.append({'name' : '诛神·创世之力', 'type' : 'attack', 'cost' : 0, 'damage' : 999, 'xiqi' : 999})


def basic_policy(s1, s2):
    '''
    input: 
    return: action
    '''
    maxxiqi = [0, 0, 1, 2, 3]
    maxaction = [0, 2, 3, 4, 5]
    p = np.random.random()
    
    if maxxiqi[min(s1, 4)] > s2:
        return maxaction[min(s1, 4)]
    if s2 == 0 :
        if s1 == 0:
            return 0
        if s1 < 2:
            if p <= 0.5:
                return 0
            return 2
        if s1 >= 2:
            return 3
    if s1 - s2 >= 2:
        return min(s1 + 1, 5)
    if s1 - s2 <= -2:
        return 1
    if s1 - s2 >= 1 and s1 - s2 < 2:
        if p <= 0.5:
            return 0
        elif p <= 0.9:
            return min(s1 + 1, 5)
        else:
            return 1
    if s1 - s2 < 1 and s1 - s2 > -1:
        if p <= 0.4:
            return 0
        elif p <= 0.7:
            return min(s1 + 1, 5)
        else:
            return 1
    if s1 - s2 <=  -1 and s1 - s2 > -2:
        if s1 == 0:
            return np.random.randint(0, 2)
        if p < 0.4:
            return 1
        elif p < 0.8:
            return 0
        else:
            return 2
    
    return 0
