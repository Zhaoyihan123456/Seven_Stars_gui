import { Player } from './player';
import { random, uniform } from './rng';
import { ui } from './ui';

class BernoulliBandit {
  probs: number[];

  bestIndex: number;

  bestProb: number;

  total: number[];

  success: number[];

  K: number;

  constructor(K: number) {
    this.K = K;
    this.probs = uniform(K);
    this.success = Array(K).fill(0);
    this.total = Array(K).fill(0);
    this.bestIndex = this.probs.indexOf(Math.max(...this.probs));
    this.bestProb = this.probs[this.bestIndex];
  }

  step(k: number): number {
    return random() < this.probs[k] ? 1 : 0;
  }

  run(k: number, count: number): number {
    let sum = 0;
    for (let i = 0; i < count; i += 1) {
      sum += this.step(k);
    }
    this.total[k] += count;
    this.success[k] += sum;
    ui.print(`中奖${sum}次, 本轮中奖率${Math.round((sum / count) * 10000) / 100}%`);
    ui.print('');
    return sum;
  }

  predict(): void {
    ui.print('目前总中奖率汇总：');
    const parts: string[] = [];
    for (let i = 0; i < this.K; i += 1) {
      const rate = this.total[i] > 0
        ? `${Math.round((this.success[i] / this.total[i]) * 10000) / 100}%`
        : '未尝试';
      parts.push(`${i}号: ${rate}`);
    }
    ui.print(parts.join('  '));
  }
}

export async function runBandit(player: Player, totalCount: number): Promise<void> {
  const bandit = new BernoulliBandit(10);
  let t = 0;
  let sum = 0;
  while (t < totalCount) {
    ui.print(`还剩余${totalCount - t}次抽奖机会`);
    bandit.predict();
    let k = 0;
    let num = 0;
    while (true) {
      const kText = await ui.inputText('请输入老虎机编号(0~9)');
      k = Number(kText);
      if (!Number.isInteger(k) || k < 0 || k > 9) {
        ui.print('输入不合法，请重新输入');
        continue;
      }
      const numText = await ui.inputText('请输入本轮抽奖次数');
      num = Number(numText);
      if (Number.isInteger(num) && num > 0 && num <= totalCount - t) {
        break;
      }
      ui.print('输入不合法，请重新输入');
    }
    ui.clearScreen();
    t += num;
    sum += bandit.run(k, num);
  }
  ui.print(`最终中奖${sum}次，获得${sum}金币`);
  player.gold += sum;
  await ui.input([['确定', 'ok']], '');
}

export async function magicDragon(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('神龙转盘');
    const canGoldDraw = player.progress > 20;
    if (canGoldDraw) {
      ui.print('消耗一个神龙令或100金币，概率获得金币、青龙/赤龙碎片、鳞片或金龙秘籍');
    } else {
      ui.print('消耗一个神龙令，概率获得金币、青龙/赤龙碎片、鳞片或金龙秘籍');
    }
    ui.print(`你拥有的神龙令数量：${player.token('神龙令')}`);
    if (canGoldDraw) {
      ui.print(`你拥有的金币：${player.gold}`);
    }
    const choices: [string, string][] = [
      ['返回主界面', 'Q'],
      ['消耗1个神龙令抽奖', '1'],
    ];
    if (canGoldDraw) {
      choices.push(['花费100金币抽奖', '2']);
    }
    const selected = await ui.input<string>(choices, '请选择');
    if (selected === 'Q') {
      return;
    }
    if (selected === '1') {
      ui.clearScreen();
      if (player.token('神龙令') === 0) {
        ui.print('神龙令不足！');
        await ui.input([['返回', 'ok']], '');
      } else {
        player.setToken('神龙令', player.token('神龙令') - 1);
        ui.print('抽奖开始！');
        await lotteryDraw(player);
        await ui.input([['返回', 'ok']], '');
      }
    } else if (selected === '2' && canGoldDraw) {
      ui.clearScreen();
      if (player.gold < 100) {
        ui.print('金币不足！');
        await ui.input([['返回', 'ok']], '');
      } else {
        player.gold -= 100;
        ui.print('抽奖开始！');
        await lotteryDraw(player);
        await ui.input([['返回', 'ok']], '');
      }
    }
  }
}

export async function lotteryDraw(player: Player): Promise<void> {
  const roll = random();
  if (roll <= 0.1) {
    ui.print('很遗憾，你什么都没有获得');
  } else if (roll <= 0.2) {
    player.gold += 30;
    ui.print('恭喜你获得30金币');
  } else if (roll <= 0.28) {
    player.gold += 80;
    ui.print('恭喜你获得80金币');
  } else if (roll <= 0.3) {
    player.gold += 666;
    ui.print('恭喜你获得666金币');
  } else if (roll <= 0.46) {
    ui.print('恭喜你获得5青龙碎片');
    player.addShard('青龙', 5);
  } else if (roll <= 0.5) {
    ui.print('恭喜你获得10青龙碎片');
    player.addShard('青龙', 10);
  } else if (roll <= 0.6) {
    ui.print('恭喜你获得青龙鳞片');
    if (!player.hasPass('青龙鳞片')) {
      player.setPass('青龙鳞片');
    } else {
      ui.print('已获得青龙鳞片, 转化为100金币');
      player.gold += 100;
    }
  } else if (roll <= 0.76) {
    ui.print('恭喜你获得5赤龙碎片');
    player.addShard('赤龙', 5);
  } else if (roll <= 0.8) {
    ui.print('恭喜你获得10赤龙碎片');
    player.addShard('赤龙', 10);
  } else if (roll <= 0.9) {
    ui.print('恭喜你获得赤龙鳞片');
    if (!player.hasPass('赤龙鳞片')) {
      player.setPass('赤龙鳞片');
    } else {
      ui.print('已获得赤龙鳞片, 转化为100金币');
      player.gold += 100;
    }
  } else if (roll <= 0.91) {
    ui.print('恭喜你获得金龙秘籍（解锁隐藏技能金龙）');
    const firstTime = !player.hasPass('金龙秘籍');
    player.setPass('金龙秘籍');
    if (!Object.keys(player.allActionDict).map(Number).includes(28)) {
      player.unlockAction(28);
      ui.print('已解锁「金龙」，可在「出战招式」中装配');
    }
    if (!firstTime) {
      ui.print('已获得金龙秘籍, 转化为666金币');
      player.gold += 666;
    }
  } else {
    ui.print('很遗憾，你什么都没有获得');
  }

  if (random() < 0.15) {
    ui.print('恭喜获得再来一次，神龙令+1');
    player.addToken('神龙令', 1);
  }
}
