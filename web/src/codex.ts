import {
  actionInfo,
  enemyAbilities,
  groupStories,
  moveGroups,
  moveStories,
  skillEntries,
  typeLabel,
  typeNote,
} from './data/gameData';
import type { Player } from './player';
import { ui } from './ui';
import type { AbilityEntry, ChoiceValue, SkillEntry } from './types';

function formatNumber(value: number): string {
  if (Number.isInteger(value)) {
    return String(value);
  }
  return String(value);
}

function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

export function moveLines(actionId: number): string[] {
  const info = actionInfo[actionId];
  const lines = [
    `名称：${info.name}`,
    `类型：${typeLabel[info.type]}`,
  ];

  const cost = info.cost ?? 0;
  if (cost < 0) {
    lines.push(`加气：${formatNumber(-cost)}`);
  } else {
    lines.push(`耗气：${formatNumber(cost)}`);
  }

  if (info.damage !== undefined) {
    if (Array.isArray(info.damage)) {
      lines.push(`伤害：${info.damage.map(formatNumber).join(' / ')}（按印记层数循环）`);
    } else {
      lines.push(`伤害：${formatNumber(info.damage)}`);
    }
  }

  const xiqi = info.xiqi ?? 0;
  if (xiqi) {
    lines.push(`吸气：${formatNumber(xiqi)}（对方用防御抵挡时，额外消耗对方 ${formatNumber(xiqi)} 口气）`);
  }
  const qiangxi = info.qiangxi ?? 0;
  if (qiangxi) {
    lines.push(`强袭：${formatNumber(qiangxi)}（对方用硬防抵挡时，额外消耗对方 ${formatNumber(qiangxi)} 口气）`);
  }

  lines.push('', typeNote[info.type]);

  if (actionId === 1) lines.push('被「魔火」击穿');
  if (actionId === 15) lines.push('击穿「小防」');
  if (actionId === 16) lines.push('击穿硬防');

  if (info.skill !== undefined) {
    const mark = actionInfo[info.skill].name;
    lines.push(`印记：使用后获得 1 个「${mark}」印记`);
  }

  if (info.base) {
    const parts = Object.entries(info.base).map(
      ([mark, num]) => `${formatNumber(num)} 个「${actionInfo[Number(mark)].name}」印记`,
    );
    lines.push(`消耗：${parts.join('、')}（印记不足时本回合判负）`);
  }

  if (info.T !== undefined) {
    lines.push(`层数：每次使用叠 1 层，${formatNumber(info.T)} 层循环；伤害按当前层数取上面的数值`);
  }

  if (info.envy) {
    const names = info.envy
      .filter((id) => id !== -1)
      .map((id) => actionInfo[id].name)
      .join('、');
    if (names) {
      lines.push(`被击破：对方使用 ${names} 时，此招判负`);
    }
  }

  const story = moveStories[String(actionId)];
  if (story) {
    lines.push('', ...story);
  }
  return lines;
}

function skillStatus(player: Player, name: string, label: string): string {
  const learned = player.learnedSkills[name];
  if (learned) {
    return `状态：已学习 ${learned.level} 级 / 满级 ${learned.maxlevel}，当前${label} ${formatPercent(learned.prob)}`;
  }
  if (name in player.knownSkills) {
    return '状态：已解锁，尚未学习（可在「技能」界面学习）';
  }
  return '状态：未解锁';
}

export function skillLines(player: Player, entry: SkillEntry): string[] {
  const maxProb = entry.base + entry.growth * (entry.max_level - 1);
  const label = entry.label ?? '触发概率';
  const lines = [
    `名称：${entry.name}`,
    `获取：${entry.unlock}`,
    `触发：${entry.trigger}`,
    `效果：${entry.effect}`,
    `${label}：1 级 ${formatPercent(entry.base)}，每升 1 级 +${formatPercent(entry.growth)}，满级 ${entry.max_level} 级 ${formatPercent(maxProb)}`,
    skillStatus(player, entry.name, label),
  ];
  for (const note of entry.notes) {
    lines.push(`备注：${note}`);
  }
  return lines;
}

export function enemyLines(entry: AbilityEntry): string[] {
  const lines = [
    `名称：${entry.name}`,
    `触发：${entry.trigger}`,
    `效果：${entry.effect}`,
  ];
  for (const note of entry.notes) {
    lines.push(`备注：${note}`);
  }
  return lines;
}

async function show(lines: string[], title: string): Promise<void> {
  ui.clearScreen();
  ui.setHeader(title);
  for (const line of lines) {
    ui.print(line);
  }
  await ui.input([['返回', 'ok']], '');
}

async function choiceMenu<T extends ChoiceValue>(
  title: string,
  choices: [string, T][],
  render: (value: T) => string[],
  prompt: string,
  intro: readonly string[] = [],
): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader(title);
    for (const line of intro) {
      ui.print(line);
    }
    if (intro.length > 0) {
      ui.print('');
    }
    const selected = await ui.input<T>([...choices, ['返回', 'Q']], prompt);
    if (selected === 'Q') {
      return;
    }
    await show(render(selected), title);
  }
}

async function moveGroup(group: [string, number[]]): Promise<void> {
  const [title, ids] = group;
  await choiceMenu(
    `图鉴 · ${title}`,
    ids.map((id) => [actionInfo[id].name, id] as [string, number]),
    moveLines,
    '选择招式',
    groupStories[title] ?? [],
  );
}

async function movesMenu(): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('图鉴 · 招式');
    ui.print('攻击对拼比伤害；能量被攻击克制；防御挡攻击；硬防怕三昧真火');
    const choices: [string, number][] = moveGroups.map(
      ([title], index) => [title, index],
    );
    choices.push(['返回', -1]);
    const selected = await ui.input<number>(choices, '选择招式系列');
    if (selected === -1) {
      return;
    }
    await moveGroup(moveGroups[selected]);
  }
}

async function skillsMenu(player: Player): Promise<void> {
  await choiceMenu(
    '图鉴 · 技能',
    skillEntries.map((entry, index) => [entry.name, index] as [string, number]),
    (index) => skillLines(player, skillEntries[index]),
    '选择技能',
  );
}

async function enemyMenu(): Promise<void> {
  await choiceMenu(
    '图鉴 · 敌方能力',
    enemyAbilities.map((entry, index) => [entry.name, index] as [string, number]),
    (index) => enemyLines(enemyAbilities[index]),
    '选择能力',
  );
}

export async function introduce(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('图鉴');
    ui.print('查阅招式数值、技能效果与敌方能力');
    const selected = await ui.input<string>([
      ['招式', 'moves'],
      ['技能', 'skills'],
      ['敌方能力', 'enemy'],
      ['退出', 'Q'],
    ], '选择分类');
    if (selected === 'Q') {
      return;
    }
    if (selected === 'moves') {
      await movesMenu();
    } else if (selected === 'skills') {
      await skillsMenu(player);
    } else if (selected === 'enemy') {
      await enemyMenu();
    }
  }
}
