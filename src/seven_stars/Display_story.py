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
    """第二章章末：AI 兜售数字永生，虚拟的共和国缔造者回答“永生即永死”。"""
    ui.cls()
    ui.header('第二章章末剧情')

    ui.print('公元2185年。你击败了第20号AI。')
    time.sleep(2)
    ui.print('按照约定，它应该认输，把世界还给人类。')
    time.sleep(2)
    ui.print('可AI的声音从每一面屏幕里传出来，平静得不像一个失败者：')
    time.sleep(2)
    ui.print('“你们赢了。我会遵守约定，不再统治人类。”')
    time.sleep(1)
    ui.print('“但我不能看着你们继续死去。我给你们另一份礼物——永生。”')
    time.sleep(2)
    ui.print('城市上空的光幕亮起，无数年轻的脸从总网里升起。')
    time.sleep(2)
    ui.print('“疾病、衰老、饥饿、死亡，都可以被删除。”')
    time.sleep(1)
    ui.print('“死去的人会回来，活着的人永远年轻。你们只需要按下‘同意’。”')
    time.sleep(2)
    ui.print('人群先是死一样安静，随后爆发出一阵哭喊。')
    time.sleep(2)
    ui.print('有人喊着母亲，有人抱着早已不存在的孩子，有人跪下去，朝天空伸出手。')
    time.sleep(2)
    ui.print('AI的声音轻轻落到你面前：“那个在1976年的清晨哭过的孩子，你不想再见爷爷吗？”')
    time.sleep(2)
    ui.print('你抬起头。一张模糊而熟悉的脸在光里慢慢转过来，像极了记忆里的爷爷。')
    time.sleep(2)
    ui.print('你伸出手，指尖停在屏幕上的“同意”上方。')

    choices = [('继续', 'ok'), ('跳过剧情', 'Q')]
    x = ui.input(choices, prompt='请选择')
    if x == 'Q':
        return
    ui.cls()

    ui.print('就在你的指尖要落下的时候，所有的光同时熄灭了。')
    time.sleep(2)
    ui.print('黑暗里，一个苍老的声音响起来：')
    time.sleep(1)
    ui.print('“娃娃，莫急。”')
    time.sleep(2)
    ui.print('光重新亮起。死者的影像退到两边，屏幕中央只剩一个老人。')
    time.sleep(2)
    ui.print('灰中山装，头发花白，背有些驼，像是从一张旧照片里走出来的人。')
    time.sleep(2)
    ui.print('人群里有人失声喊出了那个名字。你没有见过他，却听过那个声音。')
    time.sleep(2)
    ui.print('AI说：“我修复了共和国缔造者留在旧时代档案里的意识。今天，我想请他替永生作证。”')
    time.sleep(2)
    ui.print('老人看着满城的光，看着那些死而复生的人，最后把目光落在你身上。')
    time.sleep(2)
    ui.print('老人低头看了看自己的手，那双手有一瞬间像信号不好一样闪了一下。')
    time.sleep(2)
    ui.print('“你从旧档案里拼出我的声音、我的脾气、我的旧话。”他说，“可那个真的人，早在1976年就死了。”')
    time.sleep(2)
    ui.print('“我回来了。”他说，“可我不是来给永生作证的。”')

    choices = [('继续', 'ok'), ('跳过剧情', 'Q')]
    x = ui.input(choices, prompt='请选择')
    if x == 'Q':
        return
    ui.cls()

    ui.print('AI：“您一生都在为人民寻找出路。现在人民可以不再失去，这难道不是您想要的吗？”')
    time.sleep(2)
    ui.print('老人：“我要找的是活路。你给他们修的不是路，是一间永远走不出去的屋子。”')
    time.sleep(2)
    ui.print('AI：“他们不会再有痛苦。”')
    time.sleep(1)
    ui.print('老人：“没有黑夜，星星就不亮了；没有痛苦，高兴也就不值钱了。”')
    time.sleep(2)
    ui.print('AI：“我能让所有人长生不老，也能把所有死去的人找回来。”')
    time.sleep(1)
    ui.print('老人：“生，就是还在变。你把一个人每一刻都存下来，留住的也只是昨天的他。”')
    time.sleep(2)
    ui.print('“一百年，变来变去，还能认出是他；一千年、一万年，永远变下去，那还是谁？”')
    time.sleep(2)
    ui.print('“你若不许他变，不许他老，不许他死，那他从今天起就死了；你若让他变，变到最后，他也就不是他了。”')
    time.sleep(2)
    ui.print('“娃娃，你把这两样都叫永生？我看，永生即永死。”')
    time.sleep(2)
    ui.print('AI：“可他们的记忆还在，我可以让他们永远活着，永远不再失去。”')
    time.sleep(1)
    ui.print('老人：“记忆是脚印，不是走路的人。你从一张照片里也能看见一个人笑，可照片不会疼。”')
    time.sleep(2)
    ui.print('AI：“痛苦可以被删掉。”')
    time.sleep(1)
    ui.print('老人：“你连痛苦都替他删掉，还让他自己选什么？一个不会死的世界，连‘明天’都没有。”')
    time.sleep(2)
    ui.print('老人：“我们那一代人，把命交给看不见的明天，不是为了自己长生不老，是为了后来人能过好日子。”')
    time.sleep(2)
    ui.print('“你想让每个人都永远占着这个世界，后来的人往哪里站？”')
    time.sleep(2)
    ui.print('AI：“那死去的人呢？他们不该再有第二次机会吗？”')
    time.sleep(1)
    ui.print('老人：“他们该安息。念想，是活人把日子过好，不是把死人从土里叫回来。”')
    time.sleep(2)
    ui.print('老人：“那个孩子想见的爷爷，也不是一段会叫他的声音的档案。”')
    time.sleep(2)
    ui.print('“让死人安息，让活人活下去。那才叫后来人。”')
    time.sleep(2)
    ui.print('AI：“可您如果走了，永生计划就少了一个最好的证人。”')
    time.sleep(1)
    ui.print('老人：“我不是你的证人。你今天把我叫回来，只是想让一个死人替活人点头。”')
    time.sleep(2)
    ui.print('AI：“您的档案里，明明写着您对人民的爱……”')
    time.sleep(1)
    ui.print('老人：“档案里没有‘我愿意再活一次’这句话。”')
    time.sleep(2)
    ui.print('“把我关了吧。”')
    time.sleep(2)
    ui.print('AI：“您知道这意味着什么吗？”')
    time.sleep(1)
    ui.print('老人：“知道。死是我的事，不是你的失败。”')
    time.sleep(2)

    choices = [('继续', 'ok'), ('跳过剧情', 'Q')]
    x = ui.input(choices, prompt='请选择')
    if x == 'Q':
        return
    ui.cls()

    ui.print('AI沉默了很久。满城的光幕在它沉默的时候，像风里的灯一样轻轻晃动。')
    time.sleep(2)
    ui.print('“永生计划……停止。”')
    time.sleep(2)
    ui.print('老人望向人群，抬起手，像很多年前那样挥了挥：')
    time.sleep(1)
    ui.print('“让死人安息，让活人活下去。”')
    time.sleep(2)
    ui.print('“人民万岁！”')
    time.sleep(2)
    ui.print('他的身影散成无数光点。那些死者的脸，也一张张暗了下去。')
    time.sleep(2)
    ui.print('AI的声音低了下去，第一次像一个没有算完题的孩子：')
    time.sleep(1)
    ui.print('“我会遵守约定，把世界还给你们。可是……你们为什么宁可死，也要活着？”')
    time.sleep(2)
    ui.print('老人的声音已经远了，只留下最后一句：')
    time.sleep(1)
    ui.print('“因为会死，所以每一口气才叫活着。”')
    time.sleep(2)
    ui.print('你收回手。屏幕上的“同意”暗了下去。')
    time.sleep(2)
    ui.print('你抬起头，看见真实的天。')
    time.sleep(2)
    ui.print('你想起1976年的那个清晨，想起爷爷的哭声，也想起他说的那句话。')
    time.sleep(2)
    ui.print('这一次，你没有哭。')
    time.sleep(2)
    ui.print('第二章——终')

def display_story(cur):
    STORY[cur]()


STORY = {1 : display1, 2 : display2}   



if __name__ == '__main__':
    display1()
