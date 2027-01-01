import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({
  input: vi.fn(async () => 'ok'),
}));

vi.mock('./ui', () => ({
  sleep: async () => undefined,
  ui: {
    print: () => undefined,
    clearScreen: () => undefined,
    input: mocks.input,
  },
}));

const { runSpec, Level } = await import('./level');
const { levels, trials } = await import('./data/gameData');
const { Player } = await import('./player');

describe('level flow', () => {
  beforeEach(() => {
    mocks.input.mockClear();
  });

  it('首通第 1 关会推进进度、发金币并解锁商店', async () => {
    const player = new Player({ gold: 0 }, false);
    const fight = vi.spyOn(Level.prototype, 'fight').mockResolvedValue(true);
    await runSpec(player, levels['1'], 1);
    expect(fight).toHaveBeenCalledTimes(2);
    expect(player.progress).toBe(2);
    expect(player.gold).toBe(20);
    expect(player.menus['商店']).toBe('4');
  });

  it('重复通关只走 replay 奖励', async () => {
    const player = new Player({ gold: 0, cleared: [1] }, false);
    vi.spyOn(Level.prototype, 'fight').mockResolvedValue(true);
    await runSpec(player, levels['1'], 1);
    expect(player.progress).toBe(2);
    expect(player.gold).toBe(15);
  });

  it('冰原试炼首通给魔火残魂2，重复通关不再给', async () => {
    const player = new Player({ gold: 0 }, false);
    vi.spyOn(Level.prototype, 'fight').mockResolvedValue(true);
    await runSpec(player, trials['冰原试炼']);
    expect(player.hasPass('魔火残魂2')).toBe(true);
    expect(player.gold).toBe(60);

    await runSpec(player, trials['冰原试炼']);
    expect(player.gold).toBe(100);
  });
});
