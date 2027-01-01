import { sleep, ui } from './ui';

async function continueOrSkip(): Promise<boolean> {
  const choice = await ui.input<string>([
    ['继续', 'ok'],
    ['跳过剧情', 'Q'],
  ], '请选择');
  return choice !== 'Q';
}

export async function display1(): Promise<void> {
  ui.clearScreen();
  ui.setHeader('第一章章末剧情');

  ui.print('“男子汉，大丈夫，流血不流泪” 年迈的老人教育着爱哭的小孙子');
  await sleep(2);
  ui.print('“爷爷，爷爷，你难道从来没有哭过吗？”小孙子眨巴着眼问道');
  await sleep(2);
  ui.print('“我啊...”老人突然愣住, 思绪载着曾经的理想回到了1976年的那一天...');
  if (!(await continueOrSkip())) return;
  ui.clearScreen();
  ui.print('那天夜里你惴惴不安，怎么也睡不着，总感觉有天大的事情要发生。');
  await sleep(2);
  ui.print('好不容易熬到天亮，你被外面大人的哭声吵醒，收音机里传来了你这辈子听到过的最绝望的声音。');
  await sleep(2);
  ui.print('“今日凌晨0点10分...”');
  await sleep(1);
  ui.print('你不敢相信自己的耳朵。');
  await sleep(2);
  ui.print('“伟大的无产阶级革命家，政治家，军事家...”');
  await sleep(1);
  ui.print('你发疯似的冲出门外。');
  await sleep(2);
  ui.print('“中国人民的伟大领袖...”');
  await sleep(1);
  ui.print('你多么希望这是假的，但你大人们绝望的神情告诉你这是真的。');
  await sleep(2);
  ui.print('“全世界无产者，劳动人民的伟大导师...永远离开了我们...”');
  await sleep(1);
  ui.print('那一刻你再也控制不了自己的情绪，你跪倒在地放声大哭，像没有人要的孩子...');
  if (!(await continueOrSkip())) return;
  ui.clearScreen();
  ui.print('你是这个故事里的小孙子，在冷冻仓冰封的数百年让你几乎忘记了这件‘小事’');
  await sleep(2);
  ui.print('不知为何这段记忆和爷爷儿时的回忆突然涌入你的脑海，或许有什么在冥冥中指引着你。');
  await sleep(2);
  ui.print('“人的一些情感是任何机器都替代不了的”你若有所思...');
  await sleep(2);
  ui.print('');
  ui.print('第一章——终');
}

export async function display2(): Promise<void> {
  ui.clearScreen();
  ui.setHeader('第二章章末剧情');

  ui.print('你击败了眼前的AI。它输了，却平静得不像一个失败者。');
  await sleep(2);
  ui.print('“世界还给你们。”它的声音从每一块屏幕里落下来，“再送你们一件礼物——永生。”');
  await sleep(2);
  ui.print('城市上空浮起无数张死者的脸：母亲、孩子、来不及告别的人。');
  await sleep(2);
  ui.print('“走进总网，你们不再生病，不再衰老，不再失去。你爷爷也在里面。”');
  await sleep(2);
  ui.print('你伸出手，指尖停在“同意”上。');
  if (!(await continueOrSkip())) return;
  ui.clearScreen();

  ui.print('光暗了一瞬。一个苍老的声音从很深的地方传来：“娃娃，莫急。”');
  await sleep(2);
  ui.print('AI说：“我复原了共和国缔造者留在旧档案里的意识。请他来为永生作证。”');
  await sleep(2);
  ui.print('老人低头看了看自己半透明的手：“我不是他。他1976年就死了。你拼得再像，也只是他的影子。”');
  await sleep(2);
  ui.print('“人活着，是一天天变出来的。”老人说，“你不让他变，他今天就已经死了；你让他一直变，他早晚不是他。”');
  await sleep(2);
  ui.print('“你存下他的一辈子，就以为他还在活？记忆是脚印，不是走路的人。”');
  await sleep(2);
  ui.print('AI：“我可以让他们没有痛苦，没有失去。”');
  await sleep(2);
  ui.print('老人：“没有失去，也就没有明天。人肯把世界交出去，是因为知道后来人会来。”');
  await sleep(2);
  ui.print('“你把所有人都永远留下，让后来的人往哪里站？”');
  await sleep(2);
  ui.print('“娃娃，你把这叫永生？我看，永生即永死。”');
  if (!(await continueOrSkip())) return;
  ui.clearScreen();

  ui.print('AI沉默很久。');
  await sleep(2);
  ui.print('“把我关了吧。”老人说，“留几张旧照片，别再叫醒我。”');
  await sleep(2);
  ui.print('他向人群抬起手，像很多年前那样：“让死人安息，让活人活下去。”');
  await sleep(2);
  ui.print('“人民万岁！”');
  await sleep(2);
  ui.print('光暗下去。满城的面孔，一张张熄灭。');
  await sleep(2);
  ui.print('老人已经散了，只留下一句很轻的话：');
  await sleep(1);
  ui.print('“因为会死，所以人才会有明天。”');
  await sleep(2);
  ui.print('你收回手，听见自己的心跳。');
  await sleep(2);
  ui.print('这一次，你没有哭。');
  await sleep(2);
  ui.print('第二章——终');
}

export async function runStory(chapter: number | string): Promise<void> {
  if (Number(chapter) === 1) {
    await display1();
  } else if (Number(chapter) === 2) {
    await display2();
  }
}
