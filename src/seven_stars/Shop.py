from seven_stars.game.Bandit import run_Bandit
import numpy as np
import time
from seven_stars import ui


PRICE = {
    '魔火': -1,
    '天马': 5,
    '狗爪': 8,
    '剁' : 10,
    '青龙' : 12,
    '赤龙' : 12
    }

P = {
    '魔火': -1,
    '天马': 1,
    '狗爪': 0.8,
    '剁' : 0.75,
    '青龙' : 0.7,
    '赤龙' : 0.7
    }


def shopping(player, cost, text, success):
    ui.cls()
    ui.header('确认购买')
    ui.print(text)
    y = ui.input([('是', 'Y'), ('取消', 'N')], prompt='是否确认？')
    if y != 'Y':
        return 
    if player.gold < cost:
        ui.print('金币不足')
        ui.input([('返回', 'ok')], '')
        return
    ui.print('购买成功')
    player.gold -= cost
    success(player)


def shard_sell_price(name):
    """碎片出售单价：购买价格的 60%，向下取整。"""
    price = PRICE.get(name, 0)
    return int(price * 0.6) if price > 0 else 0


def sell_shards(player):
    """出售碎片：先选种类，再选数量。"""
    while True:
        ui.cls()
        ui.header('出售碎片')
        owned = [
            (name, num)
            for name, num in player.shop_info.my_puzzle.items()
            if num > 0 and shard_sell_price(name) > 0
        ]
        if not owned:
            ui.print('你目前没有可以出售的碎片')
            ui.input([('返回', 'ok')], '')
            return

        ui.print('出售单价为购买价格的 60%（向下取整）：')
        for name, num in owned:
            ui.print(f'{name}碎片：{num} 个，出售单价 {shard_sell_price(name)} 金币')

        choices = [(f'{name}碎片（{num}个）', name) for name, num in owned]
        choices.append(('返回', 'Q'))
        name = ui.input(choices, prompt='选择要出售的碎片')
        if name == 'Q':
            return

        unit = shard_sell_price(name)
        owned_num = player.shop_info.my_puzzle.get(name, 0)
        text = ui.input_text(f'请输入出售数量（1~{owned_num}）')
        try:
            num = int(text)
            if not 1 <= num <= owned_num:
                raise ValueError
        except (TypeError, ValueError):
            ui.print('输入不合法，请重新输入')
            time.sleep(1)
            continue

        total = unit * num
        player.shop_info.my_puzzle[name] = owned_num - num
        player.gold += total
        ui.print(f'出售成功：{name}碎片 {num} 个，单价 {unit} 金币，共获得 {total} 金币')
        ui.input([('返回', 'ok')], '')


def shop(player):
    while True:
        ui.cls()
        ui.header('商店')
        ui.print('丁波：你可以在这里买卖招式碎片, 在“出战招式”界面可以合成新招式')
        ui.print('丁波: 你问我为什么要收钱? 因为我要在瓦里冲R点')
        ui.print('丁波: 好心告诉你刷新商店小概率会出现流浪商人，他们手上有好东西')
        x = ui.input([('我的碎片', '3'), ('购买碎片', '1'), ('出售碎片', '4'), ('老虎机', '2'), ('离开', 'Q')], prompt='请选择操作')
        if x == '3':
            my_puzzle(player)
        elif x == '1':
           puzzle_shop(player)
        elif x == '4':
            sell_shards(player)
        elif x == '2':
            mysterious_activity(player)
        elif x == 'Q':
            break
        else:
            ui.print('输入不合法，请重新输入!')

def my_puzzle(player):
    """查看自己拥有的招式碎片数量。"""
    ui.cls()
    ui.header('我的碎片')
    if len(player.shop_info.my_puzzle) == 0:
        ui.print('你目前还没有任何碎片')
    else:
        for name, num in player.shop_info.my_puzzle.items():
            ui.print(f'{name}碎片: {num} 个')
    ui.input([('返回', 'ok')], '')


def puzzle_shop(player):
    while True:
        
        ui.cls()
        ui.header('碎片商店')
        for i, puzzle in enumerate(player.shop_info.puzzle_state):
            ui.print(f"名称: {puzzle['name']}碎片, 价格: {puzzle['price']}金币, 库存: {puzzle['num']}")
        ui.print('选择要购买的碎片，或刷新商店(消耗20金币)/离开')
        choices = []
        for puzzle in player.shop_info.puzzle_state:
            choices.append((f"购买{puzzle['name']}碎片", puzzle['id']))
        choices += [('刷新商店 (20金币)', 'R'), ('离开', 'Q')]

        x = ui.input(choices, prompt='选择操作')
        if x == 'Q':
            break
        elif x == 'R':
            if player.gold < 20:
                ui.print('金币不足，无法刷新商店')
                continue
            player.gold -= 20
            player.shop_info.puzzle_shop_reset()
            

            p = np.random.random()
            if '魔火残魂1' not in player.Certificate.keys() and '魔火' in player.shop_info.puzzle_list and p < 0.1:
                text = '你很幸运的遇到了流浪商人, 你可以花费100金币购买魔火残魂1'
                shopping(player, cost = 100, text=text, success=magic_fire1)

            p = np.random.random()
            if p < 0.1 and '魔火' not in player.shop_info.puzzle_list:
                text = '你很幸运的遇到了流浪商人, 你可以花费80金币向他们打听<神器·魔火>的下落'
                shopping(player, cost = 80, text=text, success=magic_fire_info)
            
            ui.print('商店已刷新')

            continue

        puzzle = player.shop_info.puzzle_state[x]
        ui.print('请输入购买数量')
        num_to_buy = ui.input_text('请输入购买数量（正整数）')
        try:
            num_to_buy = int(num_to_buy)
        except:
            ui.print('输入不合法，请重新输入!')
            time.sleep(1)
            continue
        if puzzle['num'] < num_to_buy:
            ui.print('购买数量超过库存，请重新输入')
            time.sleep(1)
            continue
        if player.gold < puzzle['price'] * num_to_buy:
            ui.print('金币不足，无法购买该碎片')
            time.sleep(1)
            continue
        player.gold -= puzzle['price'] * num_to_buy
        puzzle['num'] -= num_to_buy
        if puzzle['name'] not in player.shop_info.my_puzzle.keys():
            player.shop_info.my_puzzle[puzzle['name']] = num_to_buy
        else:
            player.shop_info.my_puzzle[puzzle['name']] += num_to_buy

        ui.print(f"购买成功! 你现在拥有 {player.shop_info.my_puzzle[puzzle['name']]} 个 {puzzle['name']} 碎片")
        ui.input([('返回', 'ok')], '')
    



def mysterious_activity(player):
    ui.cls()
    ui.header('老虎机')
    ui.print('游戏介绍: 有一个拥有10根拉杆的老虎机, 编号0~9, 每个拉杆拉下后都有一定概率中奖, 中奖概率有高有低')
    ui.print('你需要先输入抽奖总次数x(至多100), 并支付0.6x金币, 游戏开始后每轮输入两个数: 本轮选择的拉杆编号(0~9)和本轮的抽奖次数')
    ui.print('最后你会获得和总中奖次数相同的金币。')
    while True:
        try:
            x = ui.input_text('请输入抽奖总次数(至多100), 输入Q退出')
            if x == 'Q' or x == 'q':
                return
            x = int(x)
            if x > 100:
                ui.print('抽奖总次数至多100')
            assert x >= 1 and x <= 100
            break
        except:
            ui.print('输入不合法，请重新输入')
            time.sleep(1)
            ui.cls()

    cost = int (0.6 * x)
    ui.print (f'消耗{cost}金币')
    if (player.gold < cost):
        ui.print('金币不足')
        return
    player.gold -= cost
    ui.print('游戏开始')
    ui.cls()
    run_Bandit(player, x)

def magic_fire_info(player):
    ui.cls()
    ui.header('<神器·魔火>的下落')
    ui.print('传说上古神器·魔火可以烧穿小防，需要收集三缕残魂才能合成')
    ui.print('第一缕残魂在一位和我一样的流浪商人手上，刷新商店有概率遇上')
    ui.print('第二缕残魂在冰原之上，通关冰湖迷宫困难模式获得')
    ui.print('第三缕残魂在丁波手上，通过其试炼获得(丁波的魔火试炼解锁)')
    if '魔火试炼' not in player.challenge_list:
        player.challenge_list.append('魔火试炼')
    player.shop_info.puzzle_list.append('魔火')
    ui.input([('返回', 'ok')], '')
    

def magic_fire1(player):
    ui.cls()
    ui.header('魔火残魂1')
    ui.print('恭喜获得魔火残魂1')
    player.Certificate['魔火残魂1'] = True
    ui.input([('返回', 'ok')], '')

