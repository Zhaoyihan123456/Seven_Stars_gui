import type { Player } from './player';
import { shopping } from './shop';
import { sleep, ui } from './ui';

const SKILL: Record<string, string> = {
  '1': '忍耐',
  '2': '天马回收',
  '3': '旌旗',
  '4': '神龙护盾',
};

const IMPROVE_PRICE: Record<string, number> = {
  '1': 40,
  '2': 60,
  '3': 60,
  '4': 80,
};

const STUDY_PRICE: Record<string, number> = {
  '1': 60,
  '2': 80,
  '3': 120,
  '4': 250,
};

export function syncSkillUnlocks(player: Player): void {
  if (player.progress > 15 && !('神龙护盾' in player.knownSkills)) {
    player.knownSkills['神龙护盾'] = '4';
  }
}

async function successStudy1(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('学习成功');
  ui.print('丁波：我看你个子不高，传你一门绝技——忍耐');
  ui.print('你出小防时有15%概率加一口气，这个概率可以通过升级提高');
  player.learnedSkills['忍耐'] = { prob: 0.15, level: 1, maxlevel: 4 };
  ui.print('忍耐学习成功');
  await ui.input([['返回', 'ok']], '');
}

async function successImprove1(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('升级成功');
  ui.print('你坚持洗冷水澡, 忍耐能力有所提高, 触发概率提高5%');
  player.learnedSkills['忍耐'].prob += 0.05;
  player.learnedSkills['忍耐'].level += 1;
  const prob = player.learnedSkills['忍耐'].prob;
  ui.print(`忍耐升级成功, 触发概率为${prob * 100}%`);
  await ui.input([['返回', 'ok']], '');
}

async function successStudy2(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('学习成功');
  ui.print('丁波：在出天马时注意对方手势，若情况不对，假意捶打胸口顺势变为七星');
  ui.print('天马打到防御上30%概率变手变成七星');
  player.learnedSkills['天马回收'] = { prob: 0.3, level: 1, maxlevel: 3 };
  ui.print('天马回收学习成功');
  await ui.input([['返回', 'ok']], '');
}

async function successImprove2(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('升级成功');
  ui.print('天马回收触发概率提高15%');
  player.learnedSkills['天马回收'].prob += 0.15;
  player.learnedSkills['天马回收'].level += 1;
  const prob = player.learnedSkills['天马回收'].prob;
  ui.print(`天马回收升级成功, 触发概率为${prob * 100}%`);
  await ui.input([['返回', 'ok']], '');
}

async function successStudy3(_player: Player): Promise<void> {
  return;
}

async function successImprove3(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('升级成功');
  ui.print('旌旗触发概率提高5%');
  player.learnedSkills['旌旗'].prob += 0.05;
  player.learnedSkills['旌旗'].level += 1;
  const prob = player.learnedSkills['旌旗'].prob;
  ui.print(`旌旗升级成功, 触发概率为${prob * 100}%`);
  await ui.input([['返回', 'ok']], '');
}

async function successStudy4(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('学习成功');
  ui.print('你学会了神龙护盾：敌方「龙行龘龘」的触发概率降低30%');
  ui.print('本回合小防被封印时，额外提供一个等同于小防的「神龙护盾」选项');
  player.learnedSkills['神龙护盾'] = { prob: 0.3, level: 1, maxlevel: 5 };
  ui.print('神龙护盾学习成功');
  await ui.input([['返回', 'ok']], '');
}

async function successImprove4(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('升级成功');
  ui.print('神龙护盾的减益提高10%');
  player.learnedSkills['神龙护盾'].prob += 0.1;
  player.learnedSkills['神龙护盾'].level += 1;
  const prob = player.learnedSkills['神龙护盾'].prob;
  ui.print(`神龙护盾升级成功, 龙行龘龘触发概率降低${prob * 100}%`);
  await ui.input([['返回', 'ok']], '');
}

const SUCCESS_STUDY: Record<string, (player: Player) => Promise<void>> = {
  '1': successStudy1,
  '2': successStudy2,
  '3': successStudy3,
  '4': successStudy4,
};

const SUCCESS_IMPROVE: Record<string, (player: Player) => Promise<void>> = {
  '1': successImprove1,
  '2': successImprove2,
  '3': successImprove3,
  '4': successImprove4,
};

async function check(player: Player): Promise<void> {
  ui.clearScreen();
  ui.setHeader('已学习的技能');
  const entries = Object.entries(player.learnedSkills);
  if (entries.length === 0) {
    ui.print('目前无技能');
  } else {
    for (const [name, info] of entries) {
      const label = name === '神龙护盾' ? '减益' : '触发概率';
      ui.print(`技能：${name} | ${label}：${info.prob} | 等级: ${info.level} |  满级：${info.maxlevel}`);
    }
  }
  await ui.input([['返回', 'ok']], '');
}

async function improveSkill(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('技能升级');
    const available = Object.entries(player.knownSkills).filter(
      ([name]) => player.learnedSkills[name]
        && player.learnedSkills[name].level < player.learnedSkills[name].maxlevel,
    );
    if (available.length === 0) {
      ui.print('暂无可升级的技能（未学习或已满级）');
      await ui.input([['返回', 'ok']], '');
      return;
    }

    ui.print('可升级技能：', available.map(([name]) => name).join(','));
    const choices: [string, string][] = available.map(([name, id]) => [name, id]);
    choices.push(['退出', 'Q']);
    const selected = await ui.input<string>(choices, '选择要升级的技能');
    if (selected === 'Q') {
      return;
    }
    if (available.some(([, id]) => id === selected)) {
      await improve(player, selected);
    } else {
      ui.print('输入不合法，请重新输入');
      await sleep(1);
    }
  }
}

async function improve(player: Player, id: string): Promise<void> {
  const name = SKILL[id];
  if (!player.learnedSkills[name]) {
    ui.print('该技能未学习');
    await sleep(1);
    return;
  }
  if (player.learnedSkills[name].level === player.learnedSkills[name].maxlevel) {
    ui.print('该技能已满级');
    await sleep(1);
    return;
  }
  const info = player.learnedSkills[name];
  const label = name === '神龙护盾' ? '减益' : '触发概率';
  const text = `目前${name}等级：${info.level}, ${label}：${info.prob * 100}%, 你是否愿意花费${IMPROVE_PRICE[id]}金币升级${name}?(满级${info.maxlevel}级)`;
  await shopping(player, IMPROVE_PRICE[id], text, SUCCESS_IMPROVE[id]);
}

async function studySkill(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('技能学习');
    const learnedNames = new Set(Object.keys(player.learnedSkills));
    const available = Object.entries(player.knownSkills).filter(
      ([name]) => !learnedNames.has(name),
    );
    if (available.length === 0) {
      ui.print('暂无可学习的技能');
      await ui.input([['返回', 'ok']], '');
      return;
    }

    ui.print('可学习技能：', available.map(([name]) => name).join(','));
    const choices: [string, string][] = available.map(([name, id]) => [name, id]);
    choices.push(['退出', 'Q']);
    const selected = await ui.input<string>(choices, '选择要学习的技能');
    if (selected === 'Q') {
      return;
    }
    if (available.some(([, id]) => id === selected)) {
      await study(player, selected);
    } else {
      ui.print('输入不合法，请重新输入');
      await sleep(1);
    }
  }
}

async function study(player: Player, id: string): Promise<void> {
  const name = SKILL[id];
  if (player.learnedSkills[name]) {
    ui.print('该技能已学习');
    await sleep(1);
    return;
  }
  const text = `你是否愿意花费${STUDY_PRICE[id]}金币学习${name}?`;
  await shopping(player, STUDY_PRICE[id], text, SUCCESS_STUDY[id]);
}

export async function skill(player: Player): Promise<void> {
  syncSkillUnlocks(player);
  while (true) {
    ui.clearScreen();
    ui.setHeader('技能');
    ui.print('你可以在这里进行技能学习和升级');
    const selected = await ui.input([['技能学习', '1'], ['技能升级', '2'], ['查看已学习的技能', '3'], ['退出', 'Q']], '请选择操作');
    if (selected === 'Q') {
      return;
    }
    if (selected === '1') {
      await studySkill(player);
    } else if (selected === '2') {
      await improveSkill(player);
    } else if (selected === '3') {
      await check(player);
    } else {
      ui.print('输入不合法，请重新输入');
      await sleep(1);
    }
  }
}
