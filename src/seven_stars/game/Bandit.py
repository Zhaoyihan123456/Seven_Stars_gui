import numpy as np
from seven_stars import ui

def add(d, x, num = 1):
    if x in d:
        d[x] += num
    else:
        d[x] = num

class BernoulliBandit:
    """ 伯努利多臂老虎机,输入K表示拉杆个数 """
    def __init__(self, K):
        self.probs = np.random.uniform(size=K)  # 随机生成K个0～1的数,作为拉动每根拉杆的获奖
        # 概率
        self.best_idx = np.argmax(self.probs)  # 获奖概率最大的拉杆
        self.best_prob = self.probs[self.best_idx]  # 最大的获奖概率
        self.total = [0] * K
        self.success = [0] * K
        self.K = K

    def step(self, k):
        # 当玩家选择了k号拉杆后,根据拉动该老虎机的k号拉杆获得奖励的概率返回1（获奖）或0（未
        # 获奖）
        if np.random.rand() < self.probs[k]:
            return 1
        else:
            return 0
    
    def run(self, k, num):
        sum = 0
        for _ in range(num):
            sum += self.step(k)
        self.total[k] += num
        self.success[k] += sum
        ui.print (f'中奖{sum}次, 本轮中奖率{round(sum / num * 100, 2)}%')
        ui.print()
        return sum
    
    def predict(self):
        ui.print('目前总中奖率汇总：')
        ret = {}
        for i in range(self.K):
            ret[f'{i}号'] = f'{round(self.success[i] / self.total[i] * 100, 2)}%' if self.total[i] > 0 else '未尝试'
        ui.print(ret)
    


def run_Bandit(player, time):
    K = 10
    bandit_10_arm = BernoulliBandit(K)
    t = 0
    sum = 0
    while t < time:
        ui.print(f'还剩余{time - t}次抽奖机会')
        bandit_10_arm.predict()
        while True:
            try:
                k = ui.input_text('请输入老虎机编号(0~9)')
                k = int(k)
                assert k >= 0 and k <= 9
                num = ui.input_text('请输入本轮抽奖次数')
                num = int(num)
                assert num <= time - t and num > 0
                break
            except:
                ui.print('输入不合法，请重新输入')
        ui.cls()
        t += num
        sum += bandit_10_arm.run(k, num)

    ui.print(f'最终中奖{sum}次，获得{sum}金币')
    player.gold += sum
    ui.input([('确定', 'ok')], '')

def magicdragon(player):
    while True:
        ui.cls()
        ui.header('神龙转盘')
        can_gold_draw = player.progress > 20
        if can_gold_draw:
            ui.print('消耗一个神龙令或100金币，概率获得金币、青龙/赤龙碎片、鳞片或金龙秘籍')
        else:
            ui.print('消耗一个神龙令，概率获得金币、青龙/赤龙碎片、鳞片或金龙秘籍')
        ui.print(f"你拥有的神龙令数量：{player.Certificate.get('神龙令', 0)}")
        if can_gold_draw:
            ui.print(f"你拥有的金币：{player.gold}")

        choices = [('返回主界面', 'Q'), ('消耗1个神龙令抽奖', '1')]
        if can_gold_draw:
            choices.append(('花费100金币抽奖', '2'))
        x = ui.input(choices, prompt='请选择')
        if x == 'Q':
            return 
        if x == '1':
            ui.cls()
            if player.Certificate.get('神龙令', 0) == 0:
                ui.print('神龙令不足！')
                ui.input([('返回', 'ok')], '')
            else:
                player.Certificate['神龙令'] -= 1
                ui.print('抽奖开始！')
                Lottery_draw(player)

                ui.input([('返回', 'ok')], '')
        elif x == '2' and can_gold_draw:
            ui.cls()
            if player.gold < 100:
                ui.print('金币不足！')
                ui.input([('返回', 'ok')], '')
            else:
                player.gold -= 100
                ui.print('抽奖开始！')
                Lottery_draw(player)

                ui.input([('返回', 'ok')], '')

def Lottery_draw(player):
    P = np.random.rand()
    if P <= 0.1:
        ui.print('很遗憾，你什么都没有获得')
    elif P > 0.1 and P <= 0.2:
        player.gold += 30
        ui.print('恭喜你获得30金币')
    elif P > 0.2 and P <= 0.28:
        player.gold += 80
        ui.print('恭喜你获得80金币')
    elif P > 0.28 and P <= 0.3:
        player.gold += 666
        ui.print('恭喜你获得666金币')
    elif P > 0.3 and P <= 0.46:
        ui.print('恭喜你获得5青龙碎片')
        add(player.shop_info.my_puzzle, '青龙', 5)
    elif P > 0.46 and P <= 0.5:
        ui.print('恭喜你获得10青龙碎片')
        add(player.shop_info.my_puzzle, '青龙', 10)
    elif P > 0.5 and P <= 0.6:
        ui.print('恭喜你获得青龙鳞片')
        if player.Certificate.get('青龙鳞片', False) == False:
            player.Certificate['青龙鳞片'] = True
        else:
            ui.print('已获得青龙鳞片, 转化为100金币')
            player.gold += 100

    elif P > 0.6 and P <= 0.76:
        ui.print('恭喜你获得5赤龙碎片')
        add(player.shop_info.my_puzzle, '赤龙', 5)
    elif P > 0.76 and P <= 0.8:
        ui.print('恭喜你获得10赤龙碎片')
        add(player.shop_info.my_puzzle, '赤龙', 10)
    elif P > 0.8 and P <= 0.9:
        ui.print('恭喜你获得赤龙鳞片')
        if player.Certificate.get('赤龙鳞片', False) == False:
            player.Certificate['赤龙鳞片'] = True
        else:
            ui.print('已获得赤龙鳞片, 转化为100金币')
            player.gold += 100

    elif P > 0.9 and P <= 0.91:
        ui.print('恭喜你获得金龙秘籍（解锁隐藏技能金龙）')
        first_time = not player.Certificate.get('金龙秘籍', False)
        player.Certificate['金龙秘籍'] = True
        # 修复前拿到的秘籍只记了凭证、没有解锁招式，这里一并补上
        if 28 not in player.allactiondict:
            player.unlock_action(28)
            ui.print('已解锁「金龙」，可在「出战招式」中装配')
        if not first_time:
            ui.print('已获得金龙秘籍, 转化为666金币')
            player.gold += 666
        

    else:
        ui.print('很遗憾，你什么都没有获得')


    if np.random.rand() < 0.15:
        ui.print('恭喜获得再来一次，神龙令+1')
        add(player.Certificate, '神龙令',  1)

    pass
