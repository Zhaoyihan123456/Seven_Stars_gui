import { describe, expect, it } from 'vitest';
import { SevenStarsEnv } from './env';

describe('battle environment', () => {
  it('七星在 0 气时增加一口气', () => {
    const env = new SevenStarsEnv();
    const result = env.step(0, 0);
    expect(result.s1).toBe(1);
    expect(result.s2).toBe(1);
    expect(result.done1).toBe(false);
    expect(result.done2).toBe(false);
  });

  it('气不足时本回合直接判负', () => {
    const env = new SevenStarsEnv();
    const result = env.step(2, 0);
    expect(result.done1).toBe(true);
    expect(result.done2).toBe(false);
    expect(result.text).toBe('你爆气了');
  });

  it('小防挡不住魔火', () => {
    const env = new SevenStarsEnv();
    env.s2 = 2;
    const result = env.step(1, 15);
    expect(result.done1).toBe(true);
    expect(result.done2).toBe(false);
    expect(result.text).toBe('你被魔火烧穿了');
  });

  it('硬防会被三昧真火击穿', () => {
    const env = new SevenStarsEnv();
    env.s2 = 3;
    const result = env.step(17, 16);
    expect(result.done1).toBe(true);
    expect(result.done2).toBe(false);
    expect(result.text).toBe('你被三昧真火烧穿了');
  });

  it('攻击对拼时伤害低的一方判负', () => {
    const env = new SevenStarsEnv();
    env.s1 = 1;
    env.s2 = 2;
    const result = env.step(2, 3);
    expect(result.done1).toBe(true);
    expect(result.done2).toBe(false);
    expect(result.text).toBe('你被击败了');
  });

  it('青龙击破三角', () => {
    const env = new SevenStarsEnv();
    env.s1 = 1;
    const result = env.step(19, 17);
    expect(result.done1).toBe(false);
    expect(result.done2).toBe(true);
  });

  it('能量被攻击击败', () => {
    const env = new SevenStarsEnv();
    env.s2 = 1;
    const result = env.step(0, 2);
    expect(result.done1).toBe(true);
    expect(result.done2).toBe(false);
    expect(result.text).toBe('你被击败了');
  });
});
