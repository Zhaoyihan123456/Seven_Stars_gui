import { runBandit } from './bandit';
import type { Player } from './player';
import { random } from './rng';
import { SHARD_PRICE, shardSellPrice } from './shopConfig';
import { sleep, ui } from './ui';

type SuccessAction = (player: Player) => Promise<void> | void;

export async function shopping(
  player: Player,
  cost: number,
  text: string,
  success: SuccessAction,
): Promise<void> {
  ui.clearScreen();
  ui.setHeader('确认购买');
  ui.print(text);
  const confirm = await ui.input<string>([['是', 'Y'], ['取消', 'N']], '是否确认？');
  if (confirm !== 'Y') {
    return;
  }
  if (player.gold < cost) {
    ui.print('金币不足');
    await ui.input([['返回', 'ok']], '');
    return;
  }
  ui.print('购买成功');
  player.gold -= cost;
  await success(player);
}

async function sellShards(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('出售碎片');
    const owned = Object.entries(player.shards)
      .filter(([name, count]) => count > 0 && shardSellPrice(name) > 0);
    if (owned.length === 0) {
      ui.print('你目前没有可以出售的碎片');
      await ui.input([['返回', 'ok']], '');
      return;
    }

    ui.print('出售单价为购买价格的 60%（向下取整）：');
    for (const [name, count] of owned) {
      ui.print(`${name}碎片：${count} 个，出售单价 ${shardSellPrice(name)} 金币`);
    }

    const choices: [string, string][] = owned.map(
      ([name, count]) => [`${name}碎片（${count}个）`, name],
    );
    choices.push(['返回', 'Q']);
    const name = await ui.input<string>(choices, '选择要出售的碎片');
    if (name === 'Q') {
      return;
    }

    const unit = shardSellPrice(name);
    const ownedNum = player.getShard(name);
    const text = await ui.inputText(`请输入出售数量（1~${ownedNum}）`);
    const num = Number(text);
    if (!Number.isInteger(num) || num < 1 || num > ownedNum) {
      ui.print('输入不合法，请重新输入');
      await sleep(1);
      continue;
    }

    const total = unit * num;
    player.shards[name] = ownedNum - num;
    player.gold += total;
    ui.print(`出售成功：${name}碎片 ${num} 个，单价 ${unit} 金币，共获得 ${total} 金币`);
    await ui.input([['返回', 'ok']], '');
  }
}

async function puzzleShop(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('碎片商店');
    for (const puzzle of player.shopStock) {
      ui.print(`名称: ${puzzle.name}碎片, 价格: ${puzzle.price}金币, 库存: ${puzzle.num}`);
    }
    ui.print('选择要购买的碎片，或刷新商店(消耗20金币)/离开');
    const choices: [string, string | number][] = player.shopStock.map(
      (puzzle) => [`购买${puzzle.name}碎片`, puzzle.id],
    );
    choices.push(['刷新商店 (20金币)', 'R'], ['离开', 'Q']);

    const selected = await ui.input<string | number>(choices, '选择操作');
    if (selected === 'Q') {
      return;
    }
    if (selected === 'R') {
      if (player.gold < 20) {
        ui.print('金币不足，无法刷新商店');
        continue;
      }
      player.gold -= 20;
      player.resetShopStock();

      const roll = random();
      if (
        !player.hasPass('魔火残魂1')
        && player.shopCatalog.includes('魔火')
        && roll < 0.1
      ) {
        const text = '你很幸运的遇到了流浪商人, 你可以花费100金币购买魔火残魂1';
        await shopping(player, 100, text, magicFire1);
      }

      const secondRoll = random();
      if (secondRoll < 0.1 && !player.shopCatalog.includes('魔火')) {
        const text = '你很幸运的遇到了流浪商人, 你可以花费80金币向他们打听<神器·魔火>的下落';
        await shopping(player, 80, text, magicFireInfo);
      }

      ui.print('商店已刷新');
      continue;
    }

    const puzzle = player.shopStock.find((item) => item.id === selected);
    if (!puzzle) {
      continue;
    }
    ui.print('请输入购买数量');
    const text = await ui.inputText('请输入购买数量（正整数）');
    const numToBuy = Number(text);
    if (!Number.isInteger(numToBuy)) {
      ui.print('输入不合法，请重新输入!');
      await sleep(1);
      continue;
    }
    if (puzzle.num < numToBuy) {
      ui.print('购买数量超过库存，请重新输入');
      await sleep(1);
      continue;
    }
    if (player.gold < puzzle.price * numToBuy) {
      ui.print('金币不足，无法购买该碎片');
      await sleep(1);
      continue;
    }
    player.gold -= puzzle.price * numToBuy;
    puzzle.num -= numToBuy;
    player.shards[puzzle.name] = player.getShard(puzzle.name) + numToBuy;
    ui.print(`购买成功! 你现在拥有 ${player.shards[puzzle.name]} 个 ${puzzle.name} 碎片`);
    await ui.input([['返回', 'ok']], '');
  }
}

async function myPuzzle(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('我的碎片');
  const entries = Object.entries(player.shards);
  if (entries.length === 0) {
    ui.print('你目前还没有任何碎片');
  } else {
    for (const [name, count] of entries) {
      ui.print(`${name}碎片: ${count} 个`);
    }
  }
  await ui.input([['返回', 'ok']], '');
}

async function mysteriousActivity(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('老虎机');
  ui.print('游戏介绍: 有一个拥有10根拉杆的老虎机, 编号0~9, 每个拉杆拉下后都有一定概率中奖, 中奖概率有高有低');
  ui.print('你需要先输入抽奖总次数x(至多100), 并支付0.6x金币, 游戏开始后每轮输入两个数: 本轮选择的拉杆编号(0~9)和本轮的抽奖次数');
  ui.print('最后你会获得和总中奖次数相同的金币。');
  let times = 0;
  while (true) {
    const text = await ui.inputText('请输入抽奖总次数(至多100), 输入Q退出');
    if (text === 'Q' || text === 'q') {
      return;
    }
    times = Number(text);
    if (Number.isInteger(times) && times >= 1 && times <= 100) {
      break;
    }
    if (times > 100) {
      ui.print('抽奖总次数至多100');
    }
    ui.print('输入不合法，请重新输入');
    await sleep(1);
    ui.clearScreen();
  }

  const cost = Math.trunc(0.6 * times);
  ui.print(`消耗${cost}金币`);
  if (player.gold < cost) {
    ui.print('金币不足');
    return;
  }
  player.gold -= cost;
  ui.print('游戏开始');
  ui.clearScreen();
  await runBandit(player, times);
}

async function magicFireInfo(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('<神器·魔火>的下落');
  ui.print('传说上古神器·魔火可以烧穿小防，需要收集三缕残魂才能合成');
  ui.print('第一缕残魂在一位和我一样的流浪商人手上，刷新商店有概率遇上');
  ui.print('第二缕残魂在冰原之上，通过丁波的冰原试炼获得');
  ui.print('第三缕残魂在丁波手上，通过其试炼获得(丁波的魔火试炼解锁)');
  for (const name of ['冰原试炼', '魔火试炼']) {
    if (!player.trials.includes(name)) {
      player.trials.push(name);
    }
  }
  if (!player.shopCatalog.includes('魔火')) {
    player.shopCatalog.push('魔火');
  }
  await ui.input([['返回', 'ok']], '');
}

async function magicFire1(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('魔火残魂1');
  ui.print('恭喜获得魔火残魂1');
  player.setPass('魔火残魂1');
  await ui.input([['返回', 'ok']], '');
}

export async function shop(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('商店');
    ui.print('丁波：你可以在这里买卖招式碎片, 在“出战招式”界面可以合成新招式');
    ui.print('丁波: 你问我为什么要收钱? 因为我要在瓦里冲R点');
    ui.print('丁波: 好心告诉你刷新商店小概率会出现流浪商人，他们手上有好东西');
    const selected = await ui.input<string>([
      ['我的碎片', '3'],
      ['购买碎片', '1'],
      ['出售碎片', '4'],
      ['老虎机', '2'],
      ['离开', 'Q'],
    ], '请选择操作');
    if (selected === '3') {
      await myPuzzle(player);
    } else if (selected === '1') {
      await puzzleShop(player);
    } else if (selected === '4') {
      await sellShards(player);
    } else if (selected === '2') {
      await mysteriousActivity(player);
    } else if (selected === 'Q') {
      return;
    }
  }
}
