from Env import Seven_Stars_Env
from basic_information import action_info
import time
import numpy as np
import ui
from utils import add


class Level:
    """按回合列表推进一关：播报文本 → 战斗或小游戏 → 奖励。

    回合由 `Round` 描述，奖励由 `Reward`（一组 Op）描述，
    关卡内容见 `level_config/chapter1.py`、`chapter2.py`。
    """

    def __init__(self, player, rounds, success, name='AI'):
        self.player = player
        self.rounds = list(rounds)
        self.success = success
        self.name = name
        self.env = Seven_Stars_Env()

    def fight(self, agent, p, skill = None):
        s1, s2, f1, f2 = self.env.reset()
        done = False
        use_skill = True
        if skill and '禁用技能' in skill.keys():
            use_skill = False
        if skill and '先发制人' in skill.keys():
            self.env.s2 += 1
            ui.print(f'{self.name}使用先发制人, 开局气 +1')
            s1, s2  = self.env.s1, self.env.s2
        while not done:
            
                    
            #==================================================================
            if skill and '失明诅咒' in skill.keys() and '旌旗' not in self.player.skill_info.my_skill.keys():
                P = np.random.random()
                if (P <= skill['失明诅咒']['prob']):
                    ui.print(f'{self.name}使用了失明诅咒, 你看不到本轮双方的气')
                else:
                    ui.print(f'你的气: {s1}, 对手的气：{s2}')
            else:
                ui.print(f'你的气: {s1}, 对手的气：{s2}')

            #==================================================================
            x = ui.input([(v, k) for k, v in self.player.actiondict.items()], prompt='请选择要出的招式')
            x = int(x)
            a1 = self.player.actionlist[x]
            ui.cls()
            
            a2 = agent.take_action(s2, s1, a1, p, f2, f1)
            
            #==================================================================
            if use_skill and '天马回收' in self.player.skill_info.my_skill.keys() and a1 == 6 and (action_info[a2]['type'] == 'hardguard' or a2 == 1):
                P = np.random.random()
                if (P <= self.player.skill_info.my_skill['天马回收']['prob']):
                    a1 = 0
                    ui.print('你使用天马回收，天马变七星')
                    ui.print()

            if skill and '龙息回收' in skill.keys() and a2 == 27 and (action_info[a1]['type'] == 'hardguard' or a1 == 1):
                if np.random.random() <= skill['龙息回收']['prob']:
                    self.env.s2 += 2
                    ui.print(f'{self.name}使用龙息回收, 返还两口气')
                    s1, s2  = self.env.s1, self.env.s2
            
            if use_skill and a1 == 1 and '忍耐' in self.player.skill_info.my_skill.keys():
                P = np.random.random()
                if (P <= self.player.skill_info.my_skill['忍耐']['prob']):
                    self.env.s1 += 1
                    ui.print('你想得开挺得住, 气 + 1')
                    ui.print()
                    s1, s2  = self.env.s1, self.env.s2
            
            #==================================================================
            ui.print('你使用: ', action_info[a1]['name'], '  |  对手使用：', action_info[a2]['name'])
            ui.print()
            #==================================================================

            s1, s2, done1, done2, f1, f2 = self.env.step(a1, a2)
            
            if skill and '大狗嚼嚼嚼' in skill.keys() and a1 == 1 and a2 == 9:
                P = np.random.random()
                if (P <= skill['大狗嚼嚼嚼']['prob']):
                    ui.print(f'{self.name}使用了大狗嚼嚼嚼击碎了你的小防')
                    done1, done2 = True, False
                    
            if skill and '龙行龘龘' in skill.keys() and a1 == 1 and (a2 == 19 or a2 == 26):
                P = np.random.random()
                if (P <= skill['龙行龘龘']['prob']):
                    ui.print(f'{self.name}使用了龙行龘龘击碎了你的小防')
                    done1, done2 = True, False
            

            done = done1 or done2

            #==================================================================
            if not done and skill and '无中生有' in skill.keys():
                P = np.random.random()
                if P <= skill['无中生有']['prob']:
                    self.env.s2 += 1
                    ui.print(f'{self.name}使用无中生有, 气 +1')
                    s1, s2  = self.env.s1, self.env.s2

                P = np.random.random()
                if P <= skill['无中生有'].get('prob_sheep', -1):
                    add(self.env.signal2, 11, 1)
                    ui.print(f'{self.name}使用无中生有, 羊角印记 +1')

                P = np.random.random()
                if P <= skill['无中生有'].get('triangle', -1):
                    add(self.env.signal2, 17, 1)
                    ui.print(f'{self.name}使用无中生有, 三角印记 +1')
            

        return done2
    
    def run_level(self):
        for rnd in self.rounds:
            ui.print(rnd.text)
            ui.print()
            time.sleep(0.2)
            flag = 0
            if rnd.agent is None:
                flag = rnd.smallgame(self.player)
            else:
                while True:
                    flag = self.fight(rnd.agent, p=rnd.p, skill=rnd.skills)
                    if flag or '旌旗' not in self.player.skill_info.my_skill.keys(): break
                    if '旌旗'  in self.player.skill_info.my_skill.keys():
                        P = np.random.random()
                        if (P <= self.player.skill_info.my_skill['旌旗']['prob']):
                            time.sleep(1)
                            ui.cls()
                            ui.print('我们的同志要在困难的时候要看到光明，要提高自己的勇气')
                            ui.print('旌旗给了你重新再战的勇气')
                        else:
                            break

            if not flag:
                self.player.fail += 1
                ui.print('挑战失败...')

                if self.player.fail == 100 and '旌旗' not in self.player.skill_info.allskill:
                    time.sleep(1)
                    ui.cls()
                    ui.print('“小娃娃，这里，这里，你看起来有有些迷茫啊”')
                    ui.print('神秘人的身影一闪而过，你只看清他的头顶有一颗很亮很亮的红星星')
                    ui.print('回过神来，手上赫然是一面印有镰刀锤头的旗帜\n')
                    ui.print('获得技能——旌旗！(免疫失明诅咒，且失败后有概率复活)')
                    self.player.skill_info.allskill['旌旗'] = '3'
                    self.player.skill_info.my_skill['旌旗'] = {'prob' : 0.1, 'level' : 1, 'maxlevel' : 3}

                ui.input([('返回', 'ok')], '')
                return 
            time.sleep(1)
            ui.cls()

        self.success()
        ui.input([('确定', 'ok')], '')


def run_spec(player, spec, number=None):
    """按 `LevelSpec` 跑一关。

    首通判定有两种来源：
    - 主线关卡：调用方传入 number，按旧规则 `player.progress == number` 判定；
    - 试炼等：由 `spec.first_when` 自行判定（例如"还没拿到某凭证"）。
    """
    if spec.first_when is None and number is None:
        raise ValueError('run_spec 需要 number（主线关卡）或 spec.first_when（其他场景）')

    def success():
        if spec.first_when is not None:
            is_first = spec.first_when(player)
        else:
            is_first = player.progress == number
        (spec.first if is_first else spec.replay).apply(player)

    Level(player, spec.rounds, success, spec.name).run_level()
    if spec.after is not None:
        spec.after(player)
