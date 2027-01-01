import { describe, expect, it } from 'vitest';
import { policies } from './policy';
import { setSeed } from './rng';

describe('AI policy', () => {
  it('读招命中且能立即击败七星时会选择光波', () => {
    const action = policies.policy0(1, 0, 0, 1, {}, {}, [0, 1, 2, 3, 4, 5])[0];
    expect(action).toBe(2);
  });

  it('未读招时不受玩家本回合实际出招影响', () => {
    for (let seed = 1; seed <= 200; seed += 1) {
      setSeed(seed);
      const first = policies.policy0(1, 0, 0, 0, {}, {}, [0, 1, 2, 3, 4, 5])[0];
      setSeed(seed);
      const second = policies.policy0(1, 0, 2, 0, {}, {}, [0, 1, 2, 3, 4, 5])[0];
      expect(first).toBe(second);
    }
  });

  it('没有小防时小防不再出现', () => {
    setSeed(7);
    const seen = new Set<number>();
    for (let index = 0; index < 300; index += 1) {
      seen.add(policies.policy4(0, 1, 0, -1, {}, {}, [0, 1, 2, 3, 4, 5])[0]);
    }
    expect(seen.has(1)).toBe(false);
    expect(seen.has(11)).toBe(true);
  });

  it('实际存档阵容下七星会作为正常候选出现', () => {
    setSeed(1122);
    const loadout = [0, 1, 19, 3, 20, 5, 8, 15, 16, 27];
    const counts = new Map<number, number>();
    const total = 3000;
    for (let index = 0; index < total; index += 1) {
      const action = policies.policy6(0, 2, 0, 0, {}, {}, loadout)[0];
      counts.set(action, (counts.get(action) ?? 0) + 1);
    }
    const seven = counts.get(0) ?? 0;
    const triangle = counts.get(17) ?? 0;
    expect(seven).toBeGreaterThan(total * 0.25);
    expect(seven).toBeLessThan(total * 0.5);
    expect(triangle).toBeGreaterThan(total * 0.4);
    expect(triangle).toBeLessThan(total * 0.65);
  });

  it('读招命中且当前出七星时，七星是安全选择', () => {
    const action = policies.policy6(0, 2, 0, 1, {}, {}, [0, 1, 19, 3, 20, 5, 8, 15, 16, 27])[0];
    expect(action).toBe(0);
  });
});
