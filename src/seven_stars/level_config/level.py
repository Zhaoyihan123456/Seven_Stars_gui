from seven_stars.Env import Seven_Stars_Env
from seven_stars.basic_information import action_info, action_ids
from html import escape
import time
import numpy as np
from seven_stars import ui
from seven_stars.utils import add


BATTLE_GOLD = '#a36a00'


def battle_gold(text):
    """只给战斗实况里的招式名 / 气的数字：加粗并显示为金色。"""
    return f'<span style="color:{BATTLE_GOLD}; font-weight:700;">{escape(str(text))}</span>'


def dragon_break_chance(player, base, use_skill=True):
    """龙行龘龘的实际触发概率（「神龙护盾」直接相减，降到 0 以下就不会触发）。

    实际概率 = 原概率 - 减益；被「禁用技能」时护盾不生效。
    """
    shield = player.skill_info.my_skill.get('神龙护盾')
    if use_skill and shield:
        base -= shield['prob']
    return base


def seal_choices(skill, choices):
    """招式封印：按 prob 触发，随机移除 num 个选项（至少保留 1 个）。

    返回 (处理后的选项列表, 实际封印数量)。
    """
    data = skill.get('招式封印')
    if not data:
        return choices, 0
    if np.random.random() > data.get('prob', 0):
        return choices, 0

    count = min(int(data.get('num', 0)), len(choices) - 1)
    if count <= 0:
        return choices, 0

    indexes = np.random.choice(len(choices), count, replace=False)
    for index in sorted((int(i) for i in indexes), reverse=True):
        choices.pop(index)
    return choices, count




def add_shield_choice(player, choices):
    """
    神龙护盾：本回合没有小防可选时，补一个等同于小防的选项。
    """
    if '神龙护盾' not in player.skill_info.my_skill:
        return choices
    if any(label == '神龙护盾' for label, _ in choices):
        return choices
    if any(slot == 1 for _, slot in choices):
        return choices
    if '小防' in player.actiondict.values():
        choices.append(('神龙护盾', 1))
        return choices

    return choices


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
        """标准战斗入口：开启「战斗实况」面板。

        战斗结束后面板先保留结果，等下一次清屏 / 进入新战斗时收起，
        这样玩家能看到最后回合和胜负结果。
        """
        ui.battle_enter()
        try:
            return self._fight(agent, p, skill)
        except Exception:
            ui.battle_leave()
            raise

    def _fight(self, agent, p, skill = None):
        s1, s2, f1, f2 = self.env.reset()
        ui.battle_signals(f1, f2)
        done = False
        use_skill = True
        log = ''
        enemy_actions = self.player.equipped_actions
        ui.battle_print(f'战斗开始  ·  对手：{self.name}', end='')
        round_no = 0

        if skill and '禁用技能' in skill.keys():
            use_skill = False
        if skill and '先发制人' in skill.keys():
            self.env.s2 += 1
            ui.print(f'{self.name}使用先发制人, 开局气 +1')
            s1, s2  = self.env.s1, self.env.s2

        while not done:
            round_no += 1

            choices = [(v, self.player.actionlist[k]) for k, v in self.player.actiondict.items()]
            if skill and '招式封印' in skill.keys():
                choices, sealed = seal_choices(skill, choices)
                if sealed:
                    log += f'{self.name}使用了招式封印，封印了你{sealed}个技能\n'

            if use_skill and '神龙护盾' in self.player.skill_info.my_skill.keys():
                choices = add_shield_choice(self.player, choices)
                if choices[-1][0] == '神龙护盾':
                    log += '你的小防被封印了，获得神龙护盾(效果等同于小防)\n'
            #==================================================================
            hidden = False
            if skill and '失明诅咒' in skill.keys():

                if ('旌旗' not in self.player.skill_info.my_skill.keys() and np.random.random() <= skill['失明诅咒']['prob']):
                    log += f'{self.name}使用了失明诅咒, 你看不到本轮双方的气\n'
                    hidden = True

                elif('strong' in skill['失明诅咒'].keys() and np.random.random() <= skill['失明诅咒']['strong']):
                    log += f'{self.name}使用了强力失明诅咒, 你看不到本轮双方的气\n'
                    hidden = True

            if hidden:
                ui.battle_print(f'你受到了诅咒, 无法得知本轮双方的气', end='')
            else:
                ui.battle_print(f'你的气: {battle_gold(s1)}    对手的气: {battle_gold(s2)}', end='')

            #==================================================================
            ui.print(log)
            log = '' 
            #==================================================================
            
            a1 = ui.input(choices, prompt='请选择要出的招式')
            
            # 出招后清空两块日志，只保留本回合的结算信息
            ui.round_clear()

            a2, text = agent.take_action(s2, s1, a1, p, f2, f1, enemy_actions)
            if text is not None:
                log += text + '\n'
            #==================================================================
            if use_skill and '天马回收' in self.player.skill_info.my_skill.keys() and a1 == 6 and (action_info[a2]['type'] == 'hardguard' or a2 == 1):
                P = np.random.random()
                if (P <= self.player.skill_info.my_skill['天马回收']['prob']):
                    a1 = 0
                    log += '你使用天马回收，天马变七星\n'

            if skill and '龙息回收' in skill.keys() and a2 == 27 and (action_info[a1]['type'] == 'hardguard' or a1 == 1):
                if np.random.random() <= skill['龙息回收']['prob']:
                    self.env.s2 += 2
                    log += f'{self.name}使用龙息回收, 返还两口气\n'
                    s1, s2  = self.env.s1, self.env.s2
            
            if use_skill and a1 == 1 and '忍耐' in self.player.skill_info.my_skill.keys():
                P = np.random.random()
                if (P <= self.player.skill_info.my_skill['忍耐']['prob']):
                    self.env.s1 += 1
                    log += '你想得开挺得住, 气 + 1\n'
                    s1, s2  = self.env.s1, self.env.s2
            
            #==================================================================
            ui.battle_print(
                f'你使用: {battle_gold(action_info[a1]["name"])}    对手使用: {battle_gold(action_info[a2]["name"])}',
                end=''
            )
            #==================================================================

            s1, s2, done1, done2, f1, f2 ,text= self.env.step(a1, a2)
            if text is not None:
                ui.print(text, '\n')
            
            if skill and '大狗嚼嚼嚼' in skill.keys() and a1 == 1 and a2 == 9:
                P = np.random.random()
                if (P <= skill['大狗嚼嚼嚼']['prob']):
                    ui.print(f'{self.name}使用了大狗嚼嚼嚼击碎了你的小防\n')
                    done1, done2 = True, False
                    
            if skill and '龙行龘龘' in skill.keys() and a1 == 1 and (a2 == 19 or a2 == 26):
                chance = dragon_break_chance(self.player, skill['龙行龘龘']['prob'], use_skill)
                if chance > 0:
                    P = np.random.random()
                    if P <= chance:
                        ui.print(f'{self.name}使用了龙行龘龘击碎了你的小防\n')
                        done1, done2 = True, False
            

            done = done1 or done2

            #==================================================================
            if not done and skill and '无中生有' in skill.keys():
                P = np.random.random()
                if a2 != 0 and P <= skill['无中生有']['prob']:
                    self.env.s2 += 1
                    log += f'{self.name}使用无中生有, 气 +1\n'
                    s1, s2  = self.env.s1, self.env.s2

                P = np.random.random()
                if P <= skill['无中生有'].get('prob_sheep', -1):
                    add(self.env.signal2, 11, 1)
                    log += f'{self.name}使用无中生有, 羊角印记 +1\n'

                P = np.random.random()
                if P <= skill['无中生有'].get('triangle', -1):
                    add(self.env.signal2, 17, 1)
                    log += f'{self.name}使用无中生有, 三角印记 +1\n'

                if np.random.random() <= skill['无中生有'].get('green_dragon', -1):
                    add(self.env.signal2, action_ids['青龙'], 1)
                    log += f'{self.name}使用无中生有, 青龙印记 +1\n'

                if np.random.random() <= skill['无中生有'].get('red_dragon', -1):
                    add(self.env.signal2, action_ids['赤龙'], 1)
                    log += f'{self.name}使用无中生有, 赤龙印记 +1\n'

            ui.battle_signals(f1, f2)

        ui.battle_print('战斗胜利' if done2 else '战斗失败', end='')
        return done2
    
    def run_level(self):
        for rnd in self.rounds:
            ui.print(rnd.text, '\n')
        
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

                if self.player.fail == 200 and '旌旗' not in self.player.skill_info.allskill:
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
