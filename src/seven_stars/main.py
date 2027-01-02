import sys
import time
from pathlib import Path

# 允许在 VS Code 里直接右键运行 src/seven_stars/main.py：
# 直接运行脚本时 sys.path[0] 是包目录，需要补上 src/ 才能 import seven_stars。
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from seven_stars import save
from seven_stars.agent import agent_with_fixed_policy
from seven_stars import policy
from seven_stars.codex import introduce
from seven_stars.mainline import mainline
from seven_stars.Smallgame import smallgame
from seven_stars.Shop import shop
from seven_stars.Outing_combat import outing_combat
from seven_stars.Challenge import challenge
from seven_stars.Multiplayer import multiplayer
from seven_stars.Skill import skill, sync_skill_unlocks
from seven_stars.level_config.level import Level
from seven_stars import ui
from seven_stars.player.model import Player
from seven_stars.player.state import PlayerState
from seven_stars import utils

Player.reporter = ui.status

from seven_stars.ui import GameWindow
from PyQt5.QtWidgets import QApplication
from seven_stars.game.Bandit import magicdragon


# 玩家模型见 player/model.py：PlayerState（纯数据）+ Player（兼容门面）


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
    agent = agent_with_fixed_policy(policy.policy0)
    tutorial_player = Player(PlayerState())
    won = Level(tutorial_player, [], lambda: None, name='AI').fight(agent, p=0)
    if won:
        ui.print('丁波: 不错，你已经掌握了基本的出招和结算。')
    else:
        ui.print('丁波: 输赢不要紧，记住双方的气和招式结算就行。')
    ui.print('丁波: 无论输赢想必你已经知道了战斗的基本模式，那么请开始你的冒险吧！')
    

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
        sync_skill_unlocks(P1)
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
    from tests.support import make_test_player

    P1 = make_test_player()
    while True:
        sync_skill_unlocks(P1)
        ui.cls()
        ui.header('主界面 (测试)')
        ui.status(f'金币: {P1.gold}    关卡进度: 第{P1.progress}关')
        choices = [(k, v) for k, v in P1.maindict.items()] + [
            ('多人对战', 'M'),
            ('退出游戏并存档', 'Q'),
        ]
        ui.print('开始你的冒险吧！')
        x = ui.input(choices, prompt='选择功能')
        if x == 'Q':
            ui.quit_game()
            break
        if x == 'M':
            multiplayer(P1)
            continue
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


def entry():
    """控制台 / 安装包入口。"""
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


if __name__ == '__main__':
    entry()
