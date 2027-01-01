import { actionInfo } from './data/gameData';
import { moveLines } from './codex';
import type { Player } from './player';
import { sleep, ui } from './ui';

interface CraftConfig {
  needs: string[];
  num: number;
  actions: number[];
  text: string;
}

const CONFIG: Record<string, CraftConfig> = {
  '天马': {
    needs: ['天马凭证'],
    num: 20,
    actions: [6, 7, 8],
    text: '合成天马需要20个天马碎片, 和一个天马凭证',
  },
  '狗爪': {
    needs: ['狗爪凭证1', '狗爪凭证2'],
    num: 20,
    actions: [9, 10],
    text: '合成狗爪需要20个狗爪碎片, 和狗爪凭证1, 狗爪凭证2',
  },
  '魔火': {
    needs: ['魔火残魂1', '魔火残魂2', '魔火残魂3'],
    num: 0,
    actions: [15, 16],
    text: '合成魔火需要3个魔火残魂',
  },
  '剁': {
    needs: ['剁凭证', '刀柄'],
    num: 20,
    actions: [13, 14],
    text: '合成剁需要20个剁碎片, 剁凭证, 和刀柄(刀柄打第10关概率获得)',
  },
  '青龙': {
    needs: ['青龙凭证', '青龙鳞片'],
    num: 30,
    actions: [19, 20],
    text: '合成青龙需要30个青龙碎片, 青龙凭证, 和青龙鳞片',
  },
  '赤龙': {
    needs: ['赤龙凭证', '赤龙鳞片'],
    num: 30,
    actions: [26, 27],
    text: '合成赤龙需要30个赤龙碎片, 赤龙凭证, 和赤龙鳞片',
  },
};

async function showMyActions(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('我的招式');
    const choices: [string, number][] = Object.entries(player.allActionDict)
      .map(([id, name]) => [name, Number(id)]);
    if (choices.length === 0) {
      ui.print('尚未解锁任何招式');
      await ui.input([['返回', 'ok']], '');
      return;
    }
    choices.push(['返回', -1]);
    const actionId = await ui.input<number>(choices, '选择要查看的招式');
    if (actionId === -1) {
      return;
    }
    ui.clearScreen();
    ui.setHeader('我的招式');
    for (const line of moveLines(actionId)) {
      ui.print(line);
    }
    await ui.input([['返回', 'ok']], '');
  }
}

async function getAction(
  name: string,
  player: Player,
  config: CraftConfig,
): Promise<void> {
  ui.clearScreen();
  ui.setHeader(`合成${name}`);
  if (Object.values(player.allActionDict).includes(name)) {
    ui.print(`你已经拥有${name}了！`);
    await sleep(1);
    return;
  }
  ui.print(config.text);
  let success = true;
  if (config.num > 0) {
    ui.print(`你拥有的${name}碎片数：`, player.getShard(name));
    if (player.getShard(name) < config.num) {
      success = false;
    }
  }
  for (const need of config.needs) {
    const owned = Boolean(player.certValue(need));
    ui.print(`是否拥有${need}: `, owned ? '是' : '否');
    if (!owned) {
      success = false;
    }
  }

  if (success) {
    ui.print('合成成功!');
    if (config.num > 0) {
      player.shards[name] = player.getShard(name) - 20;
    }
    for (const actionId of config.actions) {
      player.unlockAction(actionId);
      ui.print(`你解锁了新的招式: ${actionInfo[actionId].name}`);
    }
    if (name === '天马') {
      ui.print('你现在可以学习技能——天马回收！(天马打到防御上概率变手变成七星)');
      player.knownSkills['天马回收'] = '2';
    }
  } else {
    ui.print('合成条件不满足，无法合成！');
  }
  await ui.input([['返回', 'ok']], '');
}

async function getNewAction(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('合成新招式');
    const names = [...player.shopCatalog];
    if (names.length === 0) {
      ui.print('暂无可合成的招式');
      await ui.input([['返回', 'ok']], '');
      return;
    }
    ui.print('你可以在这里合成新的招式！');
    const choices: [string, string][] = names.map((name) => [name, name]);
    choices.push(['退出', 'Q']);
    const selected = await ui.input<string>(choices, '选择要合成的招式');
    if (selected === 'Q') {
      return;
    }
    const config = CONFIG[selected];
    if (config) {
      await getAction(selected, player, config);
    }
  }
}

export async function outingCombat(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('出战招式');
    ui.print('你可以在这更换出战招式或合成新的招式');
    const selected = await ui.input([
      ['我的招式', '0'],
      ['更换出战招式', '1'],
      ['购买新槽位', '2'],
      ['合成新招式', '3'],
      ['离开', '4'],
    ], '请选择操作');
    if (selected === '0') {
      await showMyActions(player);
    } else if (selected === '1') {
      ui.clearScreen();
      ui.setHeader('更换出战招式');
      const lines = Array.from({ length: player.slotCount }, (_, slot) => {
        const name = player.actionDict[slot] ?? '空缺';
        return `位置${slot + 1}：${name}`;
      });
      ui.print(lines.join('\n'));
      ui.print('请选择要更换的出战招式：');
      const choices: [string, number | string][] = Array.from(
        { length: player.slotCount },
        (_, index) => [String(index + 1), index] as [string, number],
      );
      choices.push(['退出', 'Q']);
      const z = await ui.input<number | string>(
        choices,
        '选择要更换的出战招式位置(x对应当前出战招式的第x个位置)',
      );
      if (z === 'Q') {
        continue;
      }
      const slot = Number(z);
      ui.clearScreen();
      const current = player.actionDict[slot] ?? '空缺';
      ui.print(`你正在更改位置${slot + 1}，原招式是：${current}`);
      ui.print('请选择要更换成的招式：');
      const newChoices: [string, number][] = Object.entries(player.allActionDict)
        .map(([id, name]) => [name, Number(id)]);
      const newAction = await ui.input<number>(newChoices, '选择要更换成的招式');
      if (!(newAction in player.allActionDict)) {
        throw new Error('选择的招式不存在');
      }
      const now = actionInfo[newAction].name;
      player.setSlot(slot, newAction);
      ui.print('更换成功！');
      ui.print(`位置${slot + 1}的${current}已更换为${now}`);
      await ui.input([['返回', 'ok']], '');
    } else if (selected === '2') {
      ui.clearScreen();
      ui.setHeader('购买新槽位');
      if (player.slotCount === 10) {
        ui.print('至多10个槽位!');
        await ui.input([['返回', 'ok']], '');
        continue;
      }
      const cost = 50 + 30 * (player.slotCount - 7);
      ui.print(`是否花费${cost}金币购买一个新槽位？`);
      const confirm = await ui.input<string>([['是 ', 'Y'], ['否', 'N']], '是否购买新槽位？');
      if (confirm === 'Y') {
        if (player.gold >= cost) {
          ui.print('购买成功， 槽位+1');
          player.gold -= cost;
          player.slotCount += 1;
        } else {
          ui.print('金币不足！');
        }
        await sleep(1);
      }
    } else if (selected === '3') {
      ui.clearScreen();
      await getNewAction(player);
    } else if (selected === '4') {
      return;
    } else {
      ui.print('输入不合法，请重新输入!');
      await sleep(1);
    }
  }
}
