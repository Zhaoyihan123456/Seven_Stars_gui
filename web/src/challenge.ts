import { trials } from './data/gameData';
import { runSpec } from './level';
import type { Player } from './player';
import { sleep, ui } from './ui';

async function playTrial(player: Player, name: string): Promise<void> {
  const spec = trials[name];
  ui.clearScreen();
  ui.setHeader(name);
  for (const line of spec.intro) {
    ui.print(line);
  }
  await runSpec(player, spec);
}

async function magicFireTrial(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('魔火试炼');
  if (player.hasPass('魔火残魂3')) {
    ui.print('你已经获得魔火残火3');
    await ui.input([['返回', 'ok']], '');
    return;
  }
  ui.print('丁波：我这只有一个魔火残火留着也没用，你帮我解决一个困扰我许久的问题我就将其赠与你');
  ui.print('有10个人进行象棋比赛, 每两个人比一场共比45场, 若甲乙丙三人，甲胜乙，乙胜丙，丙胜甲，则这三人构成一个友好组');
  ui.print('请问这场比赛最多有多少组友好组？');
  const answer = await ui.inputText('请输入你的答案');
  if (answer === '40') {
    ui.print('回答正确, 获得魔火残魂3, 和50金币');
    player.gold += 50;
    player.setPass('魔火残魂3');
  } else {
    ui.print('回答错误！');
  }
  await ui.input([['返回', 'ok']], '');
}

export async function challenge(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('试炼');
    ui.print('丁波: 你可以在这里挑战我，获得招式凭证，碎片和金币');
    if (player.trials.length === 0) {
      ui.print('尚未解锁任何试炼，通关主线可解锁');
      await ui.input([['返回', 'ok']], '');
      return;
    }
    const choices: [string, string][] = player.trials.map((name) => [name, name]);
    choices.push(['离开', 'Q']);
    const selected = await ui.input<string>(choices, '请选择操作');
    if (selected === 'Q') {
      return;
    }
    if (selected === '魔火试炼') {
      await magicFireTrial(player);
    } else if (selected in trials) {
      await playTrial(player, selected);
    } else {
      ui.print('输入不合法，请重新输入');
      await sleep(1);
    }
  }
}
