import { actionInfo } from './data/gameData';
import type { Signals } from './types';

export function addSignal(signals: Signals, key: number, amount = 1): void {
  signals[key] = (signals[key] ?? 0) + amount;
}

function actionDamage(action: number, signals: Signals): number {
  const info = actionInfo[action];
  if (Array.isArray(info.damage)) {
    return info.damage[signals[action] ?? 0] ?? 0;
  }
  return info.damage ?? 0;
}

export function getDone(
  a1: number,
  a2: number,
  s1: number,
  s2: number,
  f1: Signals,
  f2: Signals,
): [boolean, string | null] {
  if (s1 < 0) {
    return [true, '你被吸气而亡'];
  }
  if (a1 === 1 && a2 === 15) {
    return [true, '你被魔火烧穿了'];
  }
  if (actionInfo[a1].type === 'hardguard' && a2 === 16) {
    return [true, '你被三昧真火烧穿了'];
  }
  if (
    actionInfo[a1].type === 'attack'
    && actionInfo[a2].type === 'attack'
    && !(actionInfo[a2].envy ?? []).includes(a1)
  ) {
    const damage1 = actionDamage(a1, f1);
    const damage2 = actionDamage(a2, f2);
    if (damage1 < damage2) {
      return [true, '你被击败了'];
    }
  }
  if (actionInfo[a1].type === 'energy' && actionInfo[a2].type === 'attack') {
    return [true, '你被击败了'];
  }
  if ((actionInfo[a1].envy ?? []).includes(a2)) {
    return [true, '你被击败了'];
  }
  return [false, null];
}

export function upgrade(
  a1: number,
  a2: number,
  qi: number,
  signals: Signals,
): number {
  const info = actionInfo[a1];
  if (info.skill !== undefined) {
    addSignal(signals, info.skill, 1);
  }
  if (info.T !== undefined) {
    addSignal(signals, a1, 1);
    signals[a1] %= info.T;
  }
  if (info.base) {
    for (const [need, count] of Object.entries(info.base)) {
      const mark = Number(need);
      signals[mark] = (signals[mark] ?? 0) - count;
    }
  }
  if (info.type === 'guard') {
    qi -= actionInfo[a2].xiqi ?? 0;
  }
  if (info.type === 'hardguard') {
    qi -= actionInfo[a2].qiangxi ?? 0;
  }
  return qi;
}

export function check(
  action: number,
  qi: number,
  signals: Signals,
): [boolean, string | null] {
  if (qi < 0) {
    return [true, '你爆气了'];
  }
  const base = actionInfo[action].base;
  if (base) {
    for (const [need, count] of Object.entries(base)) {
      const mark = Number(need);
      if ((signals[mark] ?? 0) < count) {
        return [true, '印记不够'];
      }
    }
  }
  return [false, null];
}

export interface StepResult {
  s1: number;
  s2: number;
  done1: boolean;
  done2: boolean;
  f1: Signals;
  f2: Signals;
  text: string | null;
}

export class SevenStarsEnv {
  s1 = 0;

  s2 = 0;

  signal1: Signals = {};

  signal2: Signals = {};

  reset(): [number, number, Signals, Signals] {
    this.s1 = 0;
    this.s2 = 0;
    this.signal1 = {};
    this.signal2 = {};
    return [this.s1, this.s2, this.signal1, this.signal2];
  }

  step(a1: number, a2: number): StepResult {
    this.s1 -= actionInfo[a1].cost;
    this.s2 -= actionInfo[a2].cost;

    const [failed, failureText] = check(a1, this.s1, this.signal1);
    if (failed) {
      return {
        s1: this.s1,
        s2: this.s2,
        done1: true,
        done2: false,
        f1: this.signal1,
        f2: this.signal2,
        text: failureText,
      };
    }

    this.s1 = upgrade(a1, a2, this.s1, this.signal1);
    this.s2 = upgrade(a2, a1, this.s2, this.signal2);

    const [done1, text1] = getDone(a1, a2, this.s1, this.s2, this.signal1, this.signal2);
    const [done2] = getDone(a2, a1, this.s2, this.s1, this.signal2, this.signal1);

    this.s1 = Math.round(this.s1 * 100) / 100;
    this.s2 = Math.round(this.s2 * 100) / 100;

    return {
      s1: this.s1,
      s2: this.s2,
      done1,
      done2,
      f1: this.signal1,
      f2: this.signal2,
      text: text1,
    };
  }
}
