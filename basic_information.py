import numpy as np
import time
import ui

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


def introduce(player):
    names = {0 : '七星', 1 : '小防', 2 : '光波',3 : '六线', 4 : '点金手', 5 : '踏', 6 : '天马', 7 : '狗爪'}
    while True:
        ui.cls()
        ui.header('图鉴')
        ui.print('你可以在这里查阅招式的属性')
        choices = [(names[k], k) for k in introlist.keys()] + [('退出', 'Q')]
        x = ui.input(choices, prompt='选择要查看的招式')
        if (x == 'Q'):
            break
        try:
            x = int(x)
            assert x in introlist.keys()
            ui.cls()
            ui.header('图鉴')
            introlist[x]()
            ui.input([('返回', 'ok')], '')
        except:
            ui.print('输入不合法！')
            time.sleep(1)
    pass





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


def sevenstar():
    ui.print('名称: 七星')
    ui.print('效果：获得一口气，但不具备防御性，小心被攻击')

def smallguard():
    ui.print('名称: 小防')
    ui.print('效果: 普通的防御，不耗气，可以抵挡一切伤害，但不防吸气')

def light():
    ui.print('名称: 光波')
    ui.print('耗气: 1')
    ui.print('伤害: 1')
    ui.print('吸气: 0')
    ui.print('光波是这个游戏里最普通的技能。但恰恰是最普通的才是最伟大的。最伟大的光恰恰是一个个最普通的人散发出的')
    ui.print('靠近光，追随光，成为光，散发光。每个人都能做到')
    ui.print('正如他说的那样，学习他，成为他，超越他！')

def six():
    ui.print('名称: 六线')
    ui.print('耗气: 2')
    ui.print('伤害: 2')
    ui.print('吸气: 1')
    ui.print('六线是什么意思? 你也记不得了。两口气, 六线, 合起来就是\'26\'')
    ui.print('那是圣诞节的后一天——一个特殊的日子，可你却怎么也记不起来了。只是一想起眼泪便止不住，直到哭红了眼')
    ui.print('“那是1893年, 他的生日。”全知全能的AI说: “东方红，太阳升，他像顶红顶红的太阳，照亮了人们前进的路线”')

def goldhand():
    ui.print('名称: 点金手')
    ui.print('耗气: 3')
    ui.print('伤害: 3')
    ui.print('吸气: 2')
    ui.print('什么样的手才能称为点金手？小时候的你听着点石成金的故事发出这样的疑问')
    ui.print('后来，他们来了，在村里办起了扫盲班。他指着黑板上的‘手’字，说：“我们人人都有一双手，地主剥削阶级的手是拿着刮骨刀欺压我们穷人的手。那我们穷人的手呢？要抢过他们的刮骨刀，打倒他们。然后用我们的双手创造属于我们的财富。”')
    ui.print('你好像明白了些什么。')
    ui.print('再后来，一次千载难逢的机会，你握住了他的手，特柔软，像女人一样。')
    ui.print('最后，你终于明白，哪有什么点金手。一切财富来自劳动，那不过是劳动人民的手罢了。')
    ui.print('他走后，那些动动手就能获得黄金万两的人回来了。但你知道这终归不是点金手，定睛一看，分明是拿着刮骨刀的······')


def kick():
    ui.print('名称: 踏')
    ui.print('耗气: 4')
    ui.print('伤害: 4')
    ui.print('吸气: 3')
    ui.print('“踏遍青山人未老，风景这边独好”，年轻的战士意气风发，想踏碎世间一切的邪祟。')
    ui.print('“你们不走，我也不好走”，年迈的战士再也踏不出铿锵的步伐了······')

def skyhorse():
    ui.print('名称: 天马')
    ui.print('耗气: 1')
    ui.print('伤害: 1.25')
    ui.print('吸气: 0')
    ui.print('一技能：天马行空(耗气3, 伤害3.25, 吸气2)')
    ui.print('大招：天马行空(耗气5, 伤害5, 吸气4) \n')
    ui.print()
    ui.print('你是一只天马，从小认为天马生来就是在天上的，和地上的牛马是不同的。')
    ui.print('你个子不高，并且十分耐寒，从来不怕泼冷水。')
    ui.print('你在那边留过学，你羡慕那种自由，那种可以肆意凌驾于他人之上的自由。')
    ui.print('但这一切在他们来了之后都变了···')
    ui.print('他们创建了一个在这片土地上从来没有出现过的国家。他们说不该有什么天上地下，大家都是一样的。他们还说高高在上不是光荣，劳动才是最光荣的。')
    ui.print('在你看来，这是不可理喻的。但你想的开，挺得住，选择了忍耐，悄悄的潜伏在了他们中间')
    ui.print('你熬走了红色的巨龙和他最忠诚的追随者，幼龙根基尚浅又怎斗的过你这匹老马？终于你将这属于未来的伟大国家变回了他之前的样子。')
    ui.print('天马生来就是在天上的，和地上的牛马是不同的，就像一切都没有发生一样···')

def dogpow():
    ui.print('名称: 狗爪')
    ui.print('耗气: 1')
    ui.print('伤害: 1.5')
    ui.print('吸气: 0')
    ui.print('一技能：天狗食月(耗气3, 伤害3.5, 吸气3)')
  

#======================================================================================================
introlist = {0 : sevenstar, 1 : smallguard, 2 : light, 3 : six, 4 : goldhand, 5 : kick, 6 : skyhorse, 7 : dogpow}