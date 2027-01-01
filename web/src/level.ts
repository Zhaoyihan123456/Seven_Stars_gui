import { actionInfo } from './data/gameData';
import { SevenStarsEnv, addSignal } from './env';
import { policies, type Policy } from './policy';
import { MAX_SLOTS, Player } from './player';
import { random, sampleWithoutReplacement } from './rng';
import { runStory } from './stories';
import { sleep, ui } from './ui';
import type {
  Choice,
  ChoiceValue,
  GameOp,
  LevelData,
  RoundData,
  SkillConfig,
} from './types';

const BATTLE_GOLD = '#a36a00';

function escapeHtml(text: unknown): string {
  return String(text)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export function battleGold(text: unknown): string {
  return `<span style="color:${BATTLE_GOLD}; font-weight:700;">${escapeHtml(text)}</span>`;
}

function dragonBreakChance(player: Player, base: number, useSkill = true): number {
  const shield = player.learnedSkills['神龙护盾'];
  if (useSkill && shield) {
    base -= shield.prob;
  }
  return base;
}

function sealChoices(
  skill: SkillConfig | null,
  choices: Choice[],
): { choices: Choice[]; sealed: number } {
  const data = skill?.['招式封印'];
  if (!data) {
    return { choices, sealed: 0 };
  }
  if (random() > (data.prob ?? 0)) {
    return { choices, sealed: 0 };
  }
  const count = Math.min(Math.trunc(data.num ?? 0), choices.length - 1);
  if (count <= 0) {
    return { choices, sealed: 0 };
  }
  const indexes = sampleWithoutReplacement(
    choices.map((_, index) => index),
    count,
  ).sort((a, b) => b - a);
  const result = [...choices];
  for (const index of indexes) {
    result.splice(index, 1);
  }
  return { choices: result, sealed: count };
}

function addShieldChoice(player: Player, choices: Choice[]): Choice[] {
  if (!player.learnedSkills['神龙护盾']) {
    return choices;
  }
  if (choices.some(([label]) => label === '神龙护盾')) {
    return choices;
  }
  if (choices.some(([, value]) => value === 1)) {
    return choices;
  }
  if (Object.values(player.actionDict).includes('小防')) {
    return [...choices, ['神龙护盾', 1]];
  }
  return choices;
}

export async function applyOps(player: Player, ops: readonly GameOp[]): Promise<void> {
  for (const op of ops) {
    if (op.type === 'say') {
      ui.print(op.text ?? '');
    } else if (op.type === 'gold') {
      player.gold += op.amount ?? 0;
    } else if (op.type === 'advance') {
      player.progress += 1;
    } else if (op.type === 'unlockMenu') {
      if (op.key !== '5') {
        player.menus[op.label ?? ''] = op.key ?? '';
      }
    } else if (op.type === 'unlockPuzzle') {
      if (op.name) {
        player.shopCatalog.push(op.name);
      }
    } else if (op.type === 'unlockChallenge') {
      if (op.name && !player.trials.includes(op.name)) {
        if (op.announce) {
          ui.print(op.announce);
        }
        player.trials.push(op.name);
      }
    } else if (op.type === 'pass') {
      if (op.name) {
        player.addPass(op.name);
      }
    } else if (op.type === 'unlockSkill') {
      if (op.name && op.skillId) {
        player.knownSkills[op.name] = op.skillId;
      }
    } else if (op.type === 'tokens') {
      if (op.name) {
        player.addToken(op.name, op.amount ?? 1);
      }
    } else if (op.type === 'shards') {
      if (op.name) {
        player.addShard(op.name, op.amount ?? 0);
      }
    } else if (op.type === 'wait') {
      await sleep(op.seconds ?? 0);
    } else if (op.type === 'confirm') {
      await ui.input([[op.label ?? '确定', op.value ?? 'ok']], op.prompt ?? '');
    } else if (op.type === 'run') {
      await runStory(op.story ?? '');
    } else if (op.type === 'chance') {
      const roll = random();
      if (op.unlessPass && player.hasPass(op.unlessPass)) {
        continue;
      }
      if (roll < (op.prob ?? 0)) {
        await applyOps(player, op.ops ?? []);
      }
    }
  }
}

export class Level {
  private env = new SevenStarsEnv();

  constructor(
    private player: Player,
    private rounds: readonly RoundData[],
    private success: () => Promise<void> | void,
    private name = 'AI',
  ) {}

  async fight(agent: Policy, p: number, skill: SkillConfig | null = null): Promise<boolean> {
    ui.battleEnter();
    try {
      return await this.fightInner(agent, p, skill);
    } catch (error) {
      ui.battleLeave();
      throw error;
    }
  }

  private async fightInner(
    agent: Policy,
    p: number,
    skill: SkillConfig | null = null,
  ): Promise<boolean> {
    let [s1, s2, f1, f2] = this.env.reset();
    ui.battleSignals(f1, f2);
    let done = false;
    let won = false;
    let useSkill = true;
    let log = '';
    const enemyActions = this.player.equippedActions;
    ui.battlePrint(`战斗开始  ·  对手：${this.name}`);

    if (skill && '禁用技能' in skill) {
      useSkill = false;
    }
    if (skill && '先发制人' in skill) {
      this.env.s2 += 1;
      ui.print(`${this.name}使用先发制人, 开局气 +1`);
      s1 = this.env.s1;
      s2 = this.env.s2;
    }

    while (!done) {
      const choices: Choice[] = Object.entries(this.player.actionDict).map(
        ([slot, label]) => [label, this.player.actionList[Number(slot)]],
      );
      let sealed = 0;
      if (skill && '招式封印' in skill) {
        const result = sealChoices(skill, choices);
        choices.splice(0, choices.length, ...result.choices);
        sealed = result.sealed;
        if (sealed) {
          log += `${this.name}使用了招式封印，封印了你${sealed}个技能\n`;
        }
      }

      if (useSkill && this.player.learnedSkills['神龙护盾']) {
        const withShield = addShieldChoice(this.player, choices);
        const added = withShield.length > choices.length;
        choices.splice(0, choices.length, ...withShield);
        if (added && choices[choices.length - 1][0] === '神龙护盾') {
          log += '你的小防被封印了，获得神龙护盾(效果等同于小防)\n';
        }
      }

      let hidden = false;
      if (skill && '失明诅咒' in skill) {
        const curse = skill['失明诅咒'];
        if (!this.player.learnedSkills['旌旗'] && random() <= (curse.prob ?? 0)) {
          log += `${this.name}使用了失明诅咒, 你看不到本轮双方的气\n`;
          hidden = true;
        } else if ('strong' in curse && random() <= (curse.strong ?? 0)) {
          log += `${this.name}使用了强力失明诅咒, 你看不到本轮双方的气\n`;
          hidden = true;
        }
      }

      if (hidden) {
        ui.battlePrint('你受到了诅咒, 无法得知本轮双方的气');
      } else {
        ui.battlePrint(
          `你的气: ${battleGold(s1)}    对手的气: ${battleGold(s2)}`,
        );
      }

      ui.print(log);
      log = '';

      let a1 = await ui.input<number>(choices, '请选择要出的招式');
      ui.roundClear();

      let a2: number;
      let text: string | null;
      [a2, text] = agent(s2, s1, a1, p, f2, f1, enemyActions);
      if (text !== null) {
        log += `${text}\n`;
      }

      if (
        useSkill
        && this.player.learnedSkills['天马回收']
        && a1 === 6
        && (actionInfo[a2].type === 'hardguard' || a2 === 1)
      ) {
        if (random() <= this.player.learnedSkills['天马回收'].prob) {
          a1 = 0;
          log += '你使用天马回收，天马变七星\n';
        }
      }

      if (
        skill
        && '龙息回收' in skill
        && a2 === 27
        && (actionInfo[a1].type === 'hardguard' || a1 === 1)
      ) {
        if (random() <= (skill['龙息回收'].prob ?? 0)) {
          this.env.s2 += 2;
          log += `${this.name}使用龙息回收, 返还两口气\n`;
          s1 = this.env.s1;
          s2 = this.env.s2;
        }
      }

      if (useSkill && a1 === 1 && this.player.learnedSkills['忍耐']) {
        if (random() <= this.player.learnedSkills['忍耐'].prob) {
          this.env.s1 += 1;
          log += '你想得开挺得住, 气 + 1\n';
          s1 = this.env.s1;
          s2 = this.env.s2;
        }
      }

      ui.battlePrint(
        `你使用: ${battleGold(actionInfo[a1].name)}    对手使用: ${battleGold(actionInfo[a2].name)}`,
      );

      const result = this.env.step(a1, a2);
      s1 = result.s1;
      s2 = result.s2;
      f1 = result.f1;
      f2 = result.f2;
      let { done1, done2 } = result;
      if (result.text !== null) {
        ui.print(`${result.text}\n`);
      }

      if (skill && '大狗嚼嚼嚼' in skill && a1 === 1 && a2 === 9) {
        if (random() <= (skill['大狗嚼嚼嚼'].prob ?? 0)) {
          ui.print(`${this.name}使用了大狗嚼嚼嚼击碎了你的小防\n`);
          done1 = true;
          done2 = false;
        }
      }

      if (skill && '龙行龘龘' in skill && a1 === 1 && (a2 === 19 || a2 === 26)) {
        const chance = dragonBreakChance(this.player, skill['龙行龘龘'].prob ?? 0, useSkill);
        if (chance > 0 && random() <= chance) {
          ui.print(`${this.name}使用了龙行龘龘击碎了你的小防\n`);
          done1 = true;
          done2 = false;
        }
      }

      done = done1 || done2;
      won = done2;

      if (!done && skill && '无中生有' in skill) {
        const skillData = skill['无中生有'];
        if (a2 !== 0 && random() <= (skillData.prob ?? 0)) {
          this.env.s2 += 1;
          log += `${this.name}使用无中生有, 气 +1\n`;
          s1 = this.env.s1;
          s2 = this.env.s2;
        }
        if (random() <= (skillData.prob_sheep ?? -1)) {
          addSignal(this.env.signal2, 11, 1);
          log += `${this.name}使用无中生有, 羊角印记 +1\n`;
        }
        if (random() <= (skillData.triangle ?? -1)) {
          addSignal(this.env.signal2, 17, 1);
          log += `${this.name}使用无中生有, 三角印记 +1\n`;
        }
        if (random() <= (skillData.green_dragon ?? -1)) {
          addSignal(this.env.signal2, 19, 1);
          log += `${this.name}使用无中生有, 青龙印记 +1\n`;
        }
        if (random() <= (skillData.red_dragon ?? -1)) {
          addSignal(this.env.signal2, 26, 1);
          log += `${this.name}使用无中生有, 赤龙印记 +1\n`;
        }
      }

      ui.battleSignals(f1, f2);
    }

    ui.battlePrint(won ? '战斗胜利' : '战斗失败');
    return won;
  }

  async runLevel(): Promise<void> {
    for (const rnd of this.rounds) {
      ui.print(`${rnd.text}\n`);
      await sleep(0.2);
      const agent = policies[rnd.policy];
      let flag = false;
      while (true) {
        flag = await this.fight(agent, rnd.p, rnd.skills);
        if (flag || !this.player.learnedSkills['旌旗']) {
          break;
        }
        if (random() <= this.player.learnedSkills['旌旗'].prob) {
          await sleep(1);
          ui.clearScreen();
          ui.print('我们的同志要在困难的时候要看到光明，要提高自己的勇气');
          ui.print('旌旗给了你重新再战的勇气');
        } else {
          break;
        }
      }

      if (!flag) {
        this.player.fail += 1;
        ui.print('挑战失败...');
        if (this.player.fail === 200 && !this.player.knownSkills['旌旗']) {
          await sleep(1);
          ui.clearScreen();
          ui.print('“小娃娃，这里，这里，你看起来有有些迷茫啊”');
          ui.print('神秘人的身影一闪而过，你只看清他的头顶有一颗很亮很亮的红星星');
          ui.print('回过神来，手上赫然是一面印有镰刀锤头的旗帜\n');
          ui.print('获得技能——旌旗！(免疫失明诅咒，且失败后有概率复活)');
          this.player.knownSkills['旌旗'] = '3';
          this.player.learnedSkills['旌旗'] = { prob: 0.1, level: 1, maxlevel: 3 };
        }
        await ui.input([['返回', 'ok']], '');
        return;
      }

      await sleep(1);
      ui.clearScreen();
    }

    await this.success();
    await ui.input([['确定', 'ok']], '');
  }
}

export async function runSpec(
  player: Player,
  spec: LevelData,
  levelNumber?: number,
): Promise<void> {
  if (!spec.firstPass && levelNumber === undefined) {
    throw new Error('runSpec 需要主线关卡号或试炼首通凭证');
  }
  const success = async (): Promise<void> => {
    const isFirst = spec.firstPass
      ? !player.hasPass(spec.firstPass)
      : player.progress === levelNumber;
    await applyOps(player, isFirst ? spec.first : spec.replay);
  };
  const level = new Level(player, spec.rounds, success, spec.name);
  await level.runLevel();
}

/** 用于教学或临时战斗：不处理首通奖励。 */
export async function runTutorialFight(
  player: Player,
  policy: Policy,
  name = 'AI',
): Promise<boolean> {
  const rounds: RoundData[] = [
    { text: '', policy: 'policy0', p: 0, skills: null },
  ];
  const level = new Level(player, rounds, async () => undefined, name);
  return level.fight(policy, 0, null);
}
