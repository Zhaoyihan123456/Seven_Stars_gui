import { describe, expect, it } from 'vitest';
import { levels, trials } from './data/gameData';
import { Player } from './player';

describe('web player compatibility', () => {
  it('新玩家没有小游戏菜单', () => {
    const player = new Player();
    expect(player.menus['小游戏']).toBeUndefined();
    expect(Object.values(player.menus)).not.toContain('5');
  });

  it('旧存档中的小游戏菜单会被过滤', () => {
    const player = new Player({
      menus: { 主线: '1', 小游戏: '5', 商店: '4' },
      shop_catalog: ['天马'],
      shop_stock: [],
    }, false);
    expect(player.menus['小游戏']).toBeUndefined();
    expect(player.menus['主线']).toBe('1');
  });

  it('已经买过魔火情报的旧存档自动补上冰原试炼', () => {
    const player = new Player({
      shop_catalog: ['天马', '魔火'],
      trials: ['天马试炼', '魔火试炼'],
      shop_stock: [],
    }, false);
    expect(player.trials).toContain('冰原试炼');
    expect(player.trials).toContain('魔火试炼');
  });

  it('关卡中的小游戏回合已替换为战斗', () => {
    expect(levels['2'].rounds.every((round) => typeof round.policy === 'string')).toBe(true);
    expect(levels['5'].rounds.every((round) => typeof round.policy === 'string')).toBe(true);
    expect(JSON.stringify(levels['2'])).not.toContain('小游戏');
  });

  it('冰原试炼首通给魔火残魂2', () => {
    expect(trials['冰原试炼'].firstPass).toBe('魔火残魂2');
    expect(trials['冰原试炼'].first.some(
      (op) => op.type === 'pass' && op.name === '魔火残魂2',
    )).toBe(true);
  });
});
