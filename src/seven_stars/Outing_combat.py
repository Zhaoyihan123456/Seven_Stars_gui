import time
from seven_stars import codex
from seven_stars.basic_information import action_info
from seven_stars import ui


def show_my_actions(player):
    """我的招式：平铺显示已解锁招式，详情复用图鉴。"""
    while True:
        ui.cls()
        ui.header('我的招式')
        choices = [(name, action_id) for action_id, name in player.allactiondict.items()]
        if not choices:
            ui.print('尚未解锁任何招式')
            ui.input([('返回', 'ok')], '')
            return

        choices.append(('返回', 'Q'))
        action_id = ui.input(choices, prompt='选择要查看的招式')
        if action_id == 'Q':
            return

        ui.cls()
        ui.header('我的招式')
        for line in codex.move_lines(action_id):
            ui.print(line)
        ui.input([('返回', 'ok')], '')


def outing_combat(player):
    
    while True:
        ui.cls()
        ui.header('出战招式')
        ui.print('你可以在这更换出战招式或合成新的招式')
        x = ui.input([('我的招式', '0'), ('更换出战招式', '1'), ('购买新槽位', '2'), ('合成新招式', '3'), ('离开', '4')],
                     prompt='请选择操作')
        if x == '0':
            show_my_actions(player)
        elif x == '1':
            ui.cls()
            ui.header('更换出战招式')
            log = ''
            for slot in range(player.num_of_action):
                log += f'位置{slot + 1}：{player.actiondict.get(slot, "空缺")}\n'

            ui.print(log)
            
            ui.print('请选择要更换的出战招式：')
            z_choices = [(str(i), i - 1) for i in range(1, player.num_of_action + 1)] + [('退出', 'Q')]
            z = ui.input(z_choices, prompt='选择要更换的出战招式位置(x对应当前出战招式的第x个位置)')
            if z == 'Q':
                continue

            ui.cls()
            current = player.actiondict.get(z, '空缺')
            ui.print(f'你正在更改位置{z + 1}，原招式是：{current}')
            ui.print('请选择要更换成的招式：')
            new_choices = [(v, k) for k, v in player.allactiondict.items()]
            newaction = ui.input(new_choices, prompt='选择要更换成的招式')

            assert newaction in player.allactiondict.keys()
            now = action_info[newaction]['name']

            player.set_slot(z, newaction)
            ui.print('更换成功！')
            ui.print(f'位置{z + 1}的{current}已更换为{now}')
            ui.input([('返回', 'ok')], '')
            
        elif x == '2':
            ui.cls()
            ui.header('购买新槽位')
            if player.num_of_action == 10:
                ui.print('至多10个槽位!')
                ui.input([('返回', 'ok')], '')
                continue

            cost = 50 + 30 * (player.num_of_action - 7)
            ui.print(f'是否花费{cost}金币购买一个新槽位？')
        
            y = ui.input([('是 ', 'Y'), ('否', 'N')], prompt='是否购买新槽位？')
            if y == 'Y':
                if player.gold >= cost:
                    ui.print('购买成功， 槽位+1')
                    player.gold -= cost
                    player.num_of_action += 1
                else:
                    ui.print('金币不足！')
                time.sleep(1)

        elif x == '3':
            ui.cls()
            get_new_action(player)
        elif x == '4':
            break
        else:
            ui.print('输入不合法，请重新输入!')
            time.sleep(1)

def get_new_action(player):
    while True:
        ui.cls()
        ui.header('合成新招式')
        names = list(player.shop_info.puzzle_list)
        if not names:
            ui.print('暂无可合成的招式')
            ui.input([('返回', 'ok')], '')
            return
        ui.print('你可以在这里合成新的招式！')
        choices = []
        for name in names:
            label = name
            choices.append((label, name))
        choices.append(('退出', 'Q'))
        newaction = ui.input(choices, prompt='选择要合成的招式')
        if newaction == 'Q':
            break
        GET_ACTION(newaction, player, CONFIG[newaction]['needs'], CONFIG[newaction]['num'], CONFIG[newaction]['text'], CONFIG[newaction]['actions'])
        
        

def GET_ACTION(name, player, needs, num, text, actions):
    ui.cls()
    ui.header(f'合成{name}')
    
    if name in player.allactiondict.values():
        ui.print(f'你已经拥有{name}了！')
        time.sleep(1)
        return
    ui.print(text)
    success = True
    if num > 0:
        ui.print(f'你拥有的{name}碎片数：', player.shop_info.my_puzzle.get(name, 0))
        if player.shop_info.my_puzzle.get(name, 0) < num:
            success = False
    for need in needs:
        ui.print(f'是否拥有{need}: ', '是' if player.Certificate.get(need, False) else '否')
        if not player.Certificate.get(need, False):
            success = False

    if success:
        ui.print('合成成功!')
        if num > 0:
            player.shop_info.my_puzzle[name] -= 20
        for action in actions:
            player.unlock_action(action)
            ui.print(f"你解锁了新的招式: {action_info[action]['name']}")
        if name == '天马':
            ui.print('你现在可以学习技能——天马回收！(天马打到防御上概率变手变成七星)')
            player.skill_info.allskill['天马回收'] = '2'
    else:
        ui.print('合成条件不满足，无法合成！')
        
    ui.input([('返回', 'ok')], '')
    

CONFIG = {
    '天马': {'needs' : ['天马凭证'], 'num' : 20, 'actions' : [6, 7, 8], 'text' : "合成天马需要20个天马碎片, 和一个天马凭证"},
    '狗爪': {'needs' : ['狗爪凭证1', '狗爪凭证2'], 'num' : 20, 'actions' : [9, 10], 'text' : "合成狗爪需要20个狗爪碎片, 和狗爪凭证1, 狗爪凭证2"},
    '魔火': {'needs' : ['魔火残魂1', '魔火残魂2', '魔火残魂3'], 'num' : 0, 'actions' : [15, 16], 'text' : "合成魔火需要3个魔火残魂"},
    '剁' :  {'needs' : ['剁凭证', '刀柄'], 'num' : 20, 'actions' : [13, 14], 'text' : "合成剁需要20个剁碎片, 剁凭证, 和刀柄(刀柄打第10关概率获得)"},
    '青龙': {'needs' : ['青龙凭证', '青龙鳞片'], 'num' : 30, 'actions' : [19, 20], 'text' : "合成青龙需要30个青龙碎片, 青龙凭证, 和青龙鳞片"},
    '赤龙': {'needs' : ['赤龙凭证', '赤龙鳞片'], 'num' : 30, 'actions' : [26, 27], 'text' : "合成赤龙需要30个赤龙碎片, 赤龙凭证, 和赤龙鳞片"}
}