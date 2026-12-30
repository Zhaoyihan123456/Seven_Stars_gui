from seven_stars.basic_information import action_info
from seven_stars.utils import add



def get_done(a1, a2, s1, s2, f1, f2):
    # 判断玩家1是否死亡
    if s1 < 0:
        return True, '你被吸气而亡'
    if a1 == 1 and a2 == 15:
        return True, '你被魔火烧穿了'
    if action_info[a1]['type'] == 'hardguard' and a2 == 16:
        return True, '你被三昧真火烧穿了'
    if action_info[a1]['type'] == 'attack' and action_info[a2]['type'] == 'attack' and a1 not in action_info[a2].get('envy', []):
        damage1 = action_info[a1]['damage'][f1.get(a1, 0)] if 'T' in action_info[a1].keys() else action_info[a1]['damage']
        damage2 = action_info[a2]['damage'][f2.get(a2, 0)] if 'T' in action_info[a2].keys() else action_info[a2]['damage']
        if damage1 < damage2:
            return True, '你被击败了'
    if action_info[a1]['type'] == 'energy' and action_info[a2]['type'] == 'attack':
        return True, '你被击败了'
    if a2 in action_info[a1].get('envy', []):
        return True, '你被击败了'
    return False, None

def upgrade(a1, a2, s, signal):
    if 'skill' in action_info[a1].keys():
        add(signal, action_info[a1]['skill'], 1)
        
    if 'T' in action_info[a1].keys():
        add(signal, a1, 1)
        signal[a1] %= action_info[a1]['T']
        
    if 'base' in action_info[a1].keys():
        base = action_info[a1]['base']
        for need, num in base.items():
            signal[need] -= num
    if action_info[a1]['type'] == 'guard':
        s -= action_info[a2].get('xiqi', 0)
    if action_info[a1]['type'] == 'hardguard':
        s -= action_info[a2].get('qiangxi', 0)
        
    return s

def check(a, s, signal):
    if s < 0:
        text = '你爆气了'
        return True,text
    if 'base' in action_info[a].keys():
        base = action_info[a]['base']
        for need, num in base.items():
            if signal.get(need, 0) < num:
                text = '印记不够'
                return True,text
    return False, None
    

class Seven_Stars_Env:
    def __init__(self):
        self.s1 = 0
        self.s2 = 0
        self.signal1 ={}
        self.signal2 ={}

    def step(self, a1, a2):
        """
        input: action1, action2
        return: next_state1, next_state2, done1, done2
        """
        self.s1 -= action_info[a1]['cost']
        self.s2 -= action_info[a2]['cost']
            
        flag, text = check(a1, self.s1, self.signal1)

        if flag:
            return self.s1, self.s2, True, False, self.signal1, self.signal2, text
        
        self.s1 = upgrade(a1, a2, self.s1, self.signal1)
        self.s2 = upgrade(a2, a1, self.s2, self.signal2)
        
        done1, text1 = get_done(a1, a2, self.s1, self.s2, self.signal1, self.signal2)
        done2, _ = get_done(a2, a1, self.s2, self.s1, self.signal2, self.signal1)

        self.s1 = round(self.s1, 2)
        self.s2 = round(self.s2, 2)
        if self.s1 == int(self.s1):
            self.s1 = int(self.s1)
        if self.s2 == int(self.s2):
            self.s2 = int(self.s2)


        return self.s1, self.s2, done1, done2, self.signal1, self.signal2, text1
        

    def reset(self):
        self.s1 = 0
        self.s2 = 0
        self.signal1 ={}
        self.signal2 ={}

        return self.s1, self.s2, self.signal1, self.signal2