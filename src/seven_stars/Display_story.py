import os
import time
from seven_stars import ui

def display1():

    ui.cls()
    ui.header('第一章章末剧情')
    
    ui.print('“男子汉，大丈夫，流血不流泪” 年迈的老人教育着爱哭的小孙子')
    time.sleep(2)
    ui.print('“爷爷，爷爷，你难道从来没有哭过吗？”小孙子眨巴着眼问道')
    time.sleep(2)
    ui.print('“我啊...”老人突然愣住, 思绪载着曾经的理想回到了1976年的那一天...')
    #========================================================================================
    choices = [('继续', 'ok'), ('跳过剧情', 'Q')]
    x = ui.input(choices, prompt='请选择')
    if x == 'Q':
        return
    ui.cls()
    ui.print('那天夜里你惴惴不安，怎么也睡不着，总感觉有天大的事情要发生。')
    time.sleep(2)
    ui.print('好不容易熬到天亮，你被外面大人的哭声吵醒，收音机里传来了你这辈子听到过的最绝望的声音。')
    time.sleep(2)
    ui.print('“今日凌晨0点10分...”')
    time.sleep(1)
    ui.print("你不敢相信自己的耳朵。")
    time.sleep(2)
    ui.print('“伟大的无产阶级革命家，政治家，军事家...”')
    time.sleep(1)
    ui.print("你发疯似的冲出门外。")
    time.sleep(2)
    ui.print('“中国人民的伟大领袖...”')
    time.sleep(1)
    ui.print("你多么希望这是假的，但你大人们绝望的神情告诉你这是真的。")
    time.sleep(2)
    ui.print('“全世界无产者，劳动人民的伟大导师...永远离开了我们...”')
    time.sleep(1)
    ui.print("那一刻你再也控制不了自己的情绪，你跪倒在地放声大哭，像没有人要的孩子...")
    #========================================================================================
    choices = [('继续', 'ok'), ('跳过剧情', 'Q')]
    x = ui.input(choices, prompt='请选择')
    if x == 'Q':
        return
    ui.cls()
    ui.print('你是这个故事里的小孙子，在冷冻仓冰封的数百年让你几乎忘记了这件‘小事’')
    time.sleep(2)
    ui.print('不知为何这段记忆和爷爷儿时的回忆突然涌入你的脑海，或许有什么在冥冥中指引着你。')
    time.sleep(2)
    ui.print('“人的一些情感是任何机器都替代不了的”你若有所思...')
    time.sleep(2)
    ui.print('')
    ui.print('第一章——终')


def display2():
    ui.cls()
    ui.header('第二章章末剧情')
    
    ui.print('第二章——终')

def display_story(cur):
    STORY[cur]()


STORY = {1 : display1, 2 : display2}   



if __name__ == '__main__':
    display1()