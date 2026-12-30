import numpy as np
from seven_stars.basic_information import action_ids, action_info, basic_policy


def change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm):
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


def policy0(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    a = basic_policy(s1, s2)
    return a, None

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
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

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
                    a = action_info[a2]['cost'] + 2
                else: a = 8

    if a == 6 and a2 == 1:
        a = 0
    if a == 0 and s1 >= 1 and (a2 == 0 or a2 == 2):
        a = 6
    
    if a != base:
        text = f'对方使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
        return a, text
    
    return a, None

def policy3(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.5, 2, 3.5, 4, 5]
    maxaction = [0, 9, 3, 10, 5, 8]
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
        
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)

        if a != base:
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

def policy4(s1, s2, a2, P, f1, f2): # 羊角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.5, 2, 3.5, 4, 5]
    maxaction = [0, 9, 3, 10, 5, 8]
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
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if s2 < 4 and a == 1:
            a = 11
        if f1.get(11, 0) >= 5 and s1 >= 1:
            a = 12
        if a2 == 13 and a == 11:
            a = 1
        if a != base:
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text
    return a, None

def policy_knife(s1, s2, a2, P, f1, f2):
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.5, 2, 3.75, 4, 5]
    maxaction = [0, 9, 3, 14, 5, 8]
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
        a = change(a, a2, int(s1), s2, f2, maxxiqi, maxaction, maxharm)
        if a2 == 0 and s1 >= 0.2: a = 13
        if action_info[a2]['type'] == 'attack':
            damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
            if action_info[13]['damage'][f1.get(13, 0)] > damage:
                a = 13
        if a != base:
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

def policy5(s1, s2, a2, P, f1, f2): # 青龙
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.9, 2, 3.9, 4, 5]
    maxaction = [0, 19, 3, 20, 5, 8]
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
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)

        if a != base:
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

def policy6(s1, s2, a2, P, f1, f2): # 青龙 + 三角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.9, 2, 3.9, 4, 5]
    maxaction = [0, 19, 3, 20, 5, 8]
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
        
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if a2 not in [2, 19, 20] and a == 1:
            a = 17
        if action_info[a2]['type'] == 'attack':
            damage = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
            if damage < 2 and s1 == 1 and f1.get(17, 0) >= 1:
                a = 18
        if s1 == 1 and s2 == 0 and f1.get(17, 0) >= 1:
            a = 18
        
        if a != base:
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

def policy7(s1, s2, a2, P, f1, f2): # 赤龙
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.9, 2, 3.9, 4, 5]
    maxaction = [0, 26, 3, 20, 5, 8]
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
        
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
        if s1 >= 2 and action_info[a2]['type'] == 'attack':
            a = 27

        if a != base:
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

def policy8(s1, s2, a2, P, f1, f2): # 赤龙 + 三角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.9, 2, 3.9, 4, 5]
    maxaction = [0, 26, 3, 20, 5, 8]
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
        
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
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
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

def policy_dragon(s1, s2, a2, P, f1, f2):
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.9, 2, 3.9, 4, 5]
    maxaction = [0, 26, 3, 20, 5, 8]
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
        
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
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
            text = f'对方使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

def policy9(s1, s2, a2, P, f1, f2): # 赤龙 + 青龙 + 三角 + 羊角
    '''
    input: 自己的气，对手的气
    return: action
    '''
    maxxiqi = [0, 0, 1, 3, 3, 4]
    maxharm = [0, 1.9, 2, 3.9, 4, 5]
    maxaction = [0, 26, 3, 20, 5, 8]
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
        
        a = change(a, a2, s1, s2, f2, maxxiqi, maxaction, maxharm)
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
            text = f'AI使用了变手, 他原本出的：{action_info[base]["name"]}, 他变成了{action_info[a]["name"]}'
            return a, text

    return a, None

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
              '天平' : 29,
              '白浪滔天' : 30,
              '水瓶' : 31,
              '波澜不惊' : 32,
               }
