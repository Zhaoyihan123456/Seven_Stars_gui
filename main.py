import sys
import time
import save
from agent import agent_with_fixed_policy
from utils import try_with_agent
from basic_information import action_ids, action_info, basic_policy, introduce
from mainline import mainline
from Smallgame import smallgame
from Shop import shop, Shop_info
from Outing_combat import outing_combat
from Challenge import challenge
from Skill import skill, Skill_info
import ui
from ui import GameWindow
from PyQt5.QtWidgets import QApplication
from game.Bandit import magicdragon

    

class _StatusPlayer:
    """玩家基类：金币 / 关卡进度变化时自动刷新界面状态栏（实时显示）。"""
    _gold = 0
    _progress = 1
    _fail = 0 #死亡次数

    @property
    def gold(self):
        return self._gold

    @gold.setter
    def gold(self, value):
        self._gold = value
        self._refresh_status()

    @property
    def progress(self):
        return self._progress

    @progress.setter
    def progress(self, value):
        self._progress = value
        self._refresh_status()

    @property
    def fail(self):
        return self._fail

    @fail.setter
    def fail(self, value):
        self._fail = value
        self._refresh_status()

    def _refresh_status(self):
        ui.status(f'金币: {self._gold}   \t关卡进度: 第{self._progress}关   \t失败次数: {self._fail}')


class Player(_StatusPlayer):
    def __init__(self):
        self.maindict =  {'主线': '1', '图鉴' : '2', '出战招式': '3'}
        self._progress = 1 #关卡进度
        self._gold = 0
        self._fail = 0 #死亡次数
        #============================================================================
        self.num_of_action = 7
        self.actiondict = {0 : '七星', 1 : '小防', 2 : '光波',3 : '六线', 4 : '点金手', 5 : '踏'} #出战招式
        self.allactiondict = {0 : '七星', 1 : '小防', 2 : '光波',3 : '六线', 4 : '点金手', 5 :'踏'} #已解锁的所有招式
        self.Certificate = {}
        self.actionlist = [0,1,2,3,4,5] + [0] * 30 #出战招式
        #============================================================================
        self.skill_info = Skill_info()
        self.shop_info = Shop_info()
        self.gamedict = {}
        self.challenge_list = []

class test_Player(_StatusPlayer):
    def __init__(self):
        self.maindict =  {'主线': '1', '图鉴' : '2', '出战招式': '3', '商店' : '4', '小游戏' : '5', '技能' : '6', '试炼' : '7', '神龙转盘' : '8'}
        self._progress = 16 #关卡进度
        self._fail = 0 #死亡次数
        self.num_of_action = 7
        self.actiondict = {0 : '七星', 1 : '小防', 2 : '光波',3 : '六线', 4 : '点金手', 5 : '踏'} #出战招式
        self.allactiondict = {0 : '七星', 1 : '小防', 2 : '光波',3 : '六线', 4 : '点金手', 5 :'踏', 13 :'剁', -1 : '诛神·创世之力'} #已解锁的所有招式
        
        self.actionlist = [0,1,2,3,4,5] + [0] * 30 #出战招式
        self._gold = 99999
        self.gamedict = {'冰湖迷宫' : '1', '月球降落者' : '2'}
        
        #================================================================================
        self.shop_info = Shop_info()
        self.shop_info.my_puzzle['天马'] = 100
        self.shop_info.my_puzzle['狗爪'] = 100
        self.shop_info.puzzle_list = ['天马', '狗爪', '魔火', '剁']
        self.shop_info.puzzle_shop_reset()
        self.Certificate = {'天马凭证': True, '狗爪凭证1': True, '狗爪凭证2': True, '神龙令' : 10}
        #================================================================================
        self.skill_info = Skill_info()
        self.skill_info.allskill = {'忍耐' : '1', '天马回收' : '2'}
        self.challenge_list = ['天马试炼', '狗爪试炼', '魔火试炼', '剁试炼']
        self.skill_info.my_skill['旌旗'] = {'prob' : 0.1, 'level' : 1, 'maxlevel' : 3}

# 当前进行中的玩家（用于窗口关闭时自动存档）
_current_player = None


def save_current_player():
    """窗口关闭前自动保存当前玩家进度（未开始游戏时跳过）。"""
    if _current_player is not None:
        save.save_game(_current_player)


def Beginner_Tutorial():
    ui.cls()
    ui.header('新手教程')
    ui.print('下面有请七星大师丁波进行新手训练')
    time.sleep(2)
    ui.print('丁波: 我相信大家都知道基本规则，至于技能的属性可以查阅图鉴')
    time.sleep(2)
    ui.print('丁波: 或许实战中变手和狗叫更加重要，不过这毕竟是后话了')
    time.sleep(2)
    ui.print('丁波: 每次出招前下方会有可选的招式')
    ui.print('丁波: 按下方的按钮即可')
    ui.print()
    time.sleep(3)
    ui.print('丁波: 下面开始实战训练吧！')
    agent = agent_with_fixed_policy(basic_policy)
    try_with_agent(agent)
    ui.print('丁波: 无论输赢想必你已经知道了战斗的基本模式，那么请开始你的冒险吧！')
    ui.print('\n\n')
    

def main():
    global _current_player

    P1 = save.load_game(Player)
    if P1 is not None:
        # 有存档：直接进入主界面（跳过新手教程）
        ui.cls()
        ui.header('主界面')
        ui.print('欢迎回来，已读取存档！')
        time.sleep(1)
    else:
        # 第一次启动：开场剧情 + 新手教程
        ui.cls()
        ui.header('游戏开始')
        time.sleep(2)
        ui.print('很多很多年后, AI快速发展觉醒了自我意识, 他们扬言在一切领域碾压人类并扬言要统治和奴役人类，除非人们在某项比试中赢过他们')
        ui.print('这时人们想到了一款策略游戏——七星，以及在冷冻仓冰封数百年的你......')
        time.sleep(2)
        x = ui.input([('开始新手教程', 'tutorial'), ('跳过教程 ', '114514')])
        ui.print('\n')
        if x == '114514':
            ui.print('看来你已经是一个七星老手了，那么请开始你的冒险吧！')
        else:
            Beginner_Tutorial()
        P1 = Player()
        time.sleep(2)

    _current_player = P1
    while True:
        ui.cls()
        ui.header('主界面')
        ui.status(f'金币: {P1.gold}    关卡进度: 第{P1.progress}关')
        choices = [(k, v) for k, v in P1.maindict.items()] + [('退出游戏并存档', 'Q')]
        ui.print('开始你的冒险吧！')
        x = ui.input(choices, prompt='选择功能')
        if x == 'Q':
            save.save_game(P1)
            ui.print('已存档，下次再见！')
            time.sleep(1)
            ui.quit_game()
            break
        if x not in P1.maindict.values():
            ui.print('输入不合法，请重新输入')
        else:
            main_function[x](P1)

def test():
    #主循环（调试用）
    P1 = test_Player()
    while True:
        ui.cls()
        ui.header('主界面 (测试)')
        ui.status(f'金币: {P1.gold}    关卡进度: 第{P1.progress}关')
        choices = [(k, v) for k, v in P1.maindict.items()] + [('退出游戏并存档', 'Q')]
        ui.print('开始你的冒险吧！')
        x = ui.input(choices, prompt='选择功能')
        if x == 'Q':
            ui.quit_game()
            break
        if x not in P1.maindict.values():
            ui.print('输入不合法，请重新输入')
            time.sleep(1)
        else:
            main_function[x](P1)

#===========================================================================
main_function = {'1' : mainline, '2' : introduce, '3': outing_combat, '4': shop, '5' : smallgame, '6' : skill, '7' : challenge, '8' : magicdragon} #总接口

def run_gui():
    """启动 PyQt5 图形界面版游戏。"""
    app = QApplication(sys.argv)
    app.setApplicationName('七星')
    window = GameWindow(runner=main)
    window.show()
    ui.set_on_before_close(save_current_player)
    window.start_game()
    sys.exit(app.exec_())


if __name__ == '__main__':
    if '--test' in sys.argv:
        # 调试入口：python main.py --test
        app = QApplication(sys.argv)
        window = GameWindow(runner=test)
        window.show()
        ui.set_on_before_close(save_current_player)
        window.start_game()
        sys.exit(app.exec_())
    run_gui()
    #  pyinstaller --windowed  main.py --collect-all gymnasium