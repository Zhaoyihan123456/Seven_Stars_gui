from basic_information import action_info, action_ids
import ui

def add(d, x, num = 1):
    if x in d:
        d[x] += num
    else:
        d[x] = num

def try_with_agent(agent):
    s1, s2 = 0, 0
    while True:
        ui.print(f'你的气: {s1}, 对手的气：{s2}')
        names = {0 : '七星', 1 : '小防', 2 : '光波',3 : '六线', 4 : '点金手', 5 : '踏'}
        
        a1 = ui.input([(v, k) for k, v in names.items()], prompt='请选择要出的招式')
        try:
            a1 = int(a1)
        except:
            ui.print('输入不合法视为七星')
            a1 = 0
        if a1 > 5:
            ui.print('输入不合法视为七星')
            a1 = 0
        ui.cls()
        a2 = agent.policy(s2, s1)
        ui.print('你使用: ', action_info[a1]['name'], ' | 对手使用：', action_info[a2]['name'])
        s1 -= action_info[a1]['cost']
        s2 -= action_info[a2]['cost']
        if s1 < 0:
            ui.print('你输了!')
            break
        if s2 < 0:
            ui.print('你赢了!')
            break
        if action_info[a1]['type'] == 'guard':
            s1 -= action_info[a2]['xiqi']
        if action_info[a2]['type'] == 'guard':
            s2 -= action_info[a1]['xiqi']
        ui.print()
        if s1 < 0:
            ui.print('你输了!')
            break
        if s2 < 0:
            ui.print('你赢了!')
            break
        if action_info[a1]['type'] == 'attack' and action_info[a2]['type'] == 'energy':
            ui.print('你赢了!')
            break
        if action_info[a2]['type'] == 'attack' and action_info[a1]['type'] == 'energy':
            ui.print('你输了!')
            break
        if action_info[a1]['type'] == 'attack' and action_info[a2]['type'] == 'attack':
            if action_info[a1]['damage'] > action_info[a2]['damage']:
                ui.print('你赢了!')
                break
            if action_info[a1]['damage'] < action_info[a2]['damage']:
                ui.print('你输了!')
                break

