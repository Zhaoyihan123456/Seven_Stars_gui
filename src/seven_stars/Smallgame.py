from seven_stars.game import frozen, Lunarlander
import time
from seven_stars import ui

def smallgame(player):
    
    while True:
        ui.cls()
        ui.header('小游戏')
        ui.print('丁波：这是一个赚取金币很快的地方，交付一些入场费就可以获得极高的回报！')
        ui.print('可选小游戏：', list(player.gamedict.keys()))
        choices = [(k, v) for k, v in player.gamedict.items()] + [('退出', '0')]
        x = ui.input(choices, prompt='请选择小游戏')
        if x == '0':
            break
        elif x not in player.gamedict.values():
            ui.print('输入不合法，请重新输入')
            time.sleep(1)
            continue
        ui.cls()
        gamelist[x](player)
        
    

def frozengame(player):
    ui.print('你拥有的金币数：', player.gold)
    ui.print('入场费: 10金币')
    if player.gold < 10:
        ui.print('金币不足!!')
        time.sleep(1)
        return 
    ui.print('可选难度：', ['简单模式', '普通模式', '困难模式'])
    x = ui.input([('简单模式', '1'), ('普通模式', '2'), ('困难模式', '3'), ('取消', '0')],
                 prompt='选择难度')
    ui.cls()
    ui.header('冰湖迷宫')
    if x == '1':
        ui.cls()
        player.gold -= 10
        success = frozen.run_frozen_game(4, 0.8)
        if success:
            ui.print('获得15金币!' )
            player.gold += 15
        else:
            ui.print('挑战失败')
        ui.input([('返回', 'ok')], '')
    if x == '2':
        ui.cls()
        player.gold -= 10
        success = frozen.run_frozen_game(6, 0.75)
        if success:
            ui.print('获得30金币!' )
            player.gold += 30
        else:
            ui.print('挑战失败')
        ui.input([('返回', 'ok')], '')
    if x == '3':
        ui.cls()
        player.gold -= 10
        success = frozen.run_frozen_game(8, 0.7)
        if success:
            ui.print('获得50金币!' )
            if '魔火残魂2' not in player.Certificate.keys():
                ui.print('获得魔火残魂2')
                player.Certificate['魔火残魂2'] = True
            player.gold += 50
        else:
            ui.print('挑战失败')
        ui.input([('返回', 'ok')], '')

def landergame(player):
    ui.print('你拥有的金币数：', player.gold)
    ui.print('入场费: 15金币')
    
    ui.print('练习模式无入场费无奖励，正式挑战需15金币入场费')
    x = ui.input([('练习模式', '0'), ('正式挑战 (15金币)', '1'), ('退出', 'Q')],
                 prompt='选择模式')
    if x == '0':
        ui.cls()
        ui.print('你选择了练习模式，开始练习...')
        success = Lunarlander.run_game()
        if success:
            ui.print('挑战成功!' )
        else:
            ui.print('挑战失败')
        ui.input([('返回', 'ok')], '')
            
    if x == '1':
        ui.cls()
        if player.gold < 15:
            ui.print('金币不足!!')
            time.sleep(1)
            return 
        player.gold -= 15
        success = Lunarlander.run_game()
        if success:
            ui.print('获得40金币!' )
            player.gold += 40
        else:
            ui.print('挑战失败')
        ui.input([('返回', 'ok')], '')


gamelist = {'1': frozengame, '2': landergame}


#小游戏调试
if __name__ == '__main__' :
    class P: pass
    p = P()
    p.gold = 100
    p.gamedict = {'冰湖迷宫' : '1', '月球降落者' : '2'}

    smallgame(p)