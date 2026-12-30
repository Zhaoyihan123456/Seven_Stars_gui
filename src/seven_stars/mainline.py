from seven_stars import ui
from seven_stars import Display_story

from seven_stars.level_config.chapter1 import LEVELS as CHAPTER1_LEVELS
from seven_stars.level_config.chapter2 import LEVELS as CHAPTER2_LEVELS
from seven_stars.level_config.level import run_spec


LEVELS = {**CHAPTER1_LEVELS, **CHAPTER2_LEVELS}


def mainline(player):
    while True:
        ui.cls()
        ui.header('主线')
        unit = (player.progress - 1) // 10 + 1
        ui.print(f'目前解锁至第{unit}章')
        choices = [('返回主界面', 0)] + [(f'第{i}章', i) for i in range(1, unit + 1)]
        cur = ui.input(choices, prompt='选择章节')
        if cur == 0: return 
        while True:
            ui.cls()
            ui.header(f'第{cur}章')
            if cur == unit:
                ui.print(f'目前解锁至第{player.progress}关')
            else:
                ui.print(f'本章关卡已经全部通关')

            choices = [('返回章节界面', 0)] + [(f'第{i}关', i) for i in range((cur - 1) * 10 + 1, min(cur * 10 + 1, player.progress + 1))]
            if cur < unit:
                
                choices.append(('章末剧情', 'D'))

            x = ui.input(choices, prompt='选择要挑战的关卡')
            if x == 'D':
                ui.input([('进入章末剧情', 'ok')], '')
                Display_story.display_story(cur)
                ui.input([('返回', 'ok')], '')
                continue

            if x == 0: break 
            ui.cls()
            ui.header(f'第{x}关')
            try:
                spec = LEVELS.get(x)
                if spec is not None:
                    run_spec(player, spec, x)
            except:
                ui.print('意外闪退，不过放心，这局之前的信息未丢失')
                ui.input([('确定', 'ok')], '')
