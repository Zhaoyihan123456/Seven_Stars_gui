import time
from seven_stars.Shop import shopping
from seven_stars import ui


def sync_skill_unlocks(player):
    """按进度补解锁技能（兼容本次更新前就通关第 15 关的存档）。"""
    if player.progress > 15 and '神龙护盾' not in player.skill_info.allskill:
        player.skill_info.allskill['神龙护盾'] = '4'


def skill(player):
    sync_skill_unlocks(player)
    while True:
        ui.cls()
        ui.header('技能')
        ui.print('你可以在这里进行技能学习和升级')
        x = ui.input([('技能学习', '1'), ('技能升级', '2'), ('查看已学习的技能', '3'), ('退出', 'Q')], prompt='请选择操作')
        if x == 'Q':
            return
        elif x == '1':
            study_skill(player, player.skill_info)
        elif x == '2':
            improve_skill(player, player.skill_info)
        elif x == '3':
            check(player.skill_info.my_skill)
        else:
            ui.print('输入不合法，请重新输入')
            time.sleep(1)

def check(my_skill):
    ui.cls()
    ui.header('已学习的技能')
    if len(my_skill) == 0:
        ui.print('目前无技能')
    else:
        for name, info in my_skill.items():
            label = '减益' if name == '神龙护盾' else '触发概率'
            ui.print(f"技能：{name} | {label}：{info['prob']} | 等级: {info['level']} |  满级：{info['maxlevel']}")
    ui.input([('返回', 'ok')], '')
#======================================================================
#技能升级
#======================================================================
def improve_skill(player, skill_info):
    while True:
        ui.cls()
        ui.header('技能升级')
        learned = skill_info.my_skill
        available = [
            (name, skill_id)
            for name, skill_id in skill_info.allskill.items()
            if name in learned and learned[name]['level'] < learned[name]['maxlevel']
        ]
        if not available:
            ui.print('暂无可升级的技能（未学习或已满级）')
            ui.input([('返回', 'ok')], '')
            return

        ui.print('可升级技能：', ','.join([name for name, _ in available]))
        choices = available + [('退出', 'Q')]
        x = ui.input(choices, prompt='选择要升级的技能')
        if x == 'Q':
            return 
        
        elif x in [skill_id for _, skill_id in available]:
            improving(player, x)
        else:
            ui.print('输入不合法，请重新输入')
            time.sleep(1)



def improving(player, x):
    name = SKILL[x]
    if name not in player.skill_info.my_skill.keys():
        ui.print('该技能未学习')
        time.sleep(1)
        return
    if player.skill_info.my_skill[name]['level'] == player.skill_info.my_skill[name]['maxlevel']:
        ui.print('该技能已满级')
        time.sleep(1)
        return
    prob = player.skill_info.my_skill[name]['prob']
    level = player.skill_info.my_skill[name]['level']
    maxlevel = player.skill_info.my_skill[name]['maxlevel']
    label = '减益' if name == '神龙护盾' else '触发概率'
    text = f'目前{name}等级：{level}, {label}：{prob * 100}%, 你是否愿意花费{improve_price[x]}金币升级{name}?(满级{maxlevel}级)'
    shopping(player, improve_price[x], text, success=success_improve[x])


#======================================================================
#技能学习
#======================================================================
def study_skill(player, skill_info):
    while True:
        ui.cls()
        ui.header('技能学习')
        learned_names = set(skill_info.my_skill)
        available = [
            (name, skill_id)
            for name, skill_id in skill_info.allskill.items()
            if name not in learned_names
        ]
        if not available:
            ui.print('暂无可学习的技能')
            ui.input([('返回', 'ok')], '')
            return

        ui.print('可学习技能：', ','.join([name for name, _ in available]))
        choices = available + [('退出', 'Q')]
        x = ui.input(choices, prompt='选择要学习的技能')
        if x == 'Q':
            return 
        elif x in [skill_id for _, skill_id in available]:
            studying(player, x)
        else:
            ui.print('输入不合法，请重新输入')
            time.sleep(1)


def studying(player, x):
    name = SKILL[x]
    if name in player.skill_info.my_skill.keys():
        ui.print('该技能已学习')
        time.sleep(1)
        return
    text = f'你是否愿意花费{study_price[x]}金币学习{name}?'
    shopping(player, study_price[x], text, success=success_study[x])

    
#======================================================================
#忍耐
#======================================================================
def success1(player):
    #忍耐学习成功
    ui.cls()
    ui.header('学习成功')
    ui.print('丁波：我看你个子不高，传你一门绝技——忍耐')
    ui.print('你出小防时有15%概率加一口气，这个概率可以通过升级提高')
    player.skill_info.my_skill['忍耐'] = {'prob' : 0.15, 'level' : 1, 'maxlevel' : 4}
    ui.print('忍耐学习成功')
    ui.input([('返回', 'ok')], '')

def success_improve1(player):
    ui.cls()
    ui.header('升级成功')
    ui.print('你坚持洗冷水澡, 忍耐能力有所提高, 触发概率提高5%')
    player.skill_info.my_skill['忍耐']['prob'] += 0.05
    player.skill_info.my_skill['忍耐']['level'] += 1
    prob = player.skill_info.my_skill['忍耐']['prob']
    ui.print(f'忍耐升级成功, 触发概率为{prob * 100}%')
    ui.input([('返回', 'ok')], '')
#======================================================================
#天马回收
#======================================================================
def success2(player):
    ui.cls()
    ui.header('学习成功')
    ui.print('丁波：在出天马时注意对方手势，若情况不对，假意捶打胸口顺势变为七星')
    ui.print('天马打到防御上30%概率变手变成七星')
    player.skill_info.my_skill['天马回收'] = {'prob' : 0.3, 'level' : 1, 'maxlevel' : 3}
    ui.print('天马回收学习成功')
    ui.input([('返回', 'ok')], '')

def success_improve2(player):
    ui.cls()
    ui.header('升级成功')
    ui.print('天马回收触发概率提高15%')
    player.skill_info.my_skill['天马回收']['prob'] += 0.15
    player.skill_info.my_skill['天马回收']['level'] += 1
    prob = player.skill_info.my_skill['天马回收']['prob']
    ui.print(f'天马回收升级成功, 触发概率为{prob * 100}%')
    ui.input([('返回', 'ok')], '')

#======================================================================
#旌旗
#======================================================================
def success3(player):
    pass

def success_improve3(player):
    ui.cls()
    ui.header('升级成功')
    ui.print('旌旗触发概率提高5%')
    player.skill_info.my_skill['旌旗']['prob'] += 0.05
    player.skill_info.my_skill['旌旗']['level'] += 1
    prob = player.skill_info.my_skill['旌旗']['prob']
    ui.print(f'旌旗升级成功, 触发概率为{prob * 100}%')
    ui.input([('返回', 'ok')], '')





#======================================================================
#神龙护盾
#======================================================================
def success4(player):
    ui.cls()
    ui.header('学习成功')
    ui.print('你学会了神龙护盾：敌方「龙行龘龘」的触发概率降低30%')
    ui.print('本回合小防被封印时，额外提供一个等同于小防的「神龙护盾」选项')
    player.skill_info.my_skill['神龙护盾'] = {'prob' : 0.3, 'level' : 1, 'maxlevel' : 5}
    ui.print('神龙护盾学习成功')
    ui.input([('返回', 'ok')], '')

def success_improve4(player):
    ui.cls()
    ui.header('升级成功')
    ui.print('神龙护盾的减益提高10%')
    player.skill_info.my_skill['神龙护盾']['prob'] += 0.1
    player.skill_info.my_skill['神龙护盾']['level'] += 1
    prob = player.skill_info.my_skill['神龙护盾']['prob']
    ui.print(f'神龙护盾升级成功, 龙行龘龘触发概率降低{prob * 100}%')
    ui.input([('返回', 'ok')], '')




#======================================================================
SKILL = {'1' : '忍耐', '2' : '天马回收', '3' : '旌旗', '4' : '神龙护盾'}
success_study = {'1' : success1, '2' : success2, '3' : success3, '4' : success4}
success_improve = {'1' : success_improve1, '2' : success_improve2, '3' : success_improve3, '4' : success_improve4}
improve_price = {'1' : 40, '2' : 60, '3' : 60, '4' : 80}
study_price = {'1' : 60, '2' : 80, '3' : 120, '4' : 250}
