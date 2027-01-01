import { actionInfo, validActionIds } from './data/gameData';
import { random } from './rng';
import { SHARD_PRICE, SHARD_SPAWN_CHANCE } from './shopConfig';

export const MAX_SLOTS = 10;
export const MAX_SAVE_VERSION = 2;

export interface LearnedSkill {
  prob: number;
  level: number;
  maxlevel: number;
}

export interface ShopStockItem {
  id: number;
  name: string;
  price: number;
  num: number;
}

export interface PlayerStateV2 {
  gold: number;
  fail: number;
  cleared: number[];
  menus: Record<string, string>;
  slot_count: number;
  slots: (number | null)[];
  unlocked_actions: number[];
  passes: string[];
  tokens: Record<string, number>;
  trials: string[];
  known_skills: Record<string, string>;
  learned_skills: Record<string, LearnedSkill>;
  shards: Record<string, number>;
  shop_catalog: string[];
  shop_stock: ShopStockItem[];
  games?: Record<string, string>;
}

const DEFAULT_MENUS: Record<string, string> = {
  '主线': '1',
  '图鉴': '2',
  '出战招式': '3',
};

const DEFAULT_SHARDS: Record<string, number> = {
  '天马': 0,
  '狗爪': 0,
};

const DEFAULT_CATALOG = ['天马'];
const DEFAULT_ACTIONS = [0, 1, 2, 3, 4, 5];

function toInt(value: unknown, fallback = 0): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? Math.trunc(parsed) : fallback;
}

function asRecord(value: unknown): Record<string, any> {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? { ...(value as Record<string, any>) }
    : {};
}

function asArray(value: unknown): any[] {
  return Array.isArray(value) ? [...value] : [];
}

export class Player {
  gold = 0;

  fail = 0;

  cleared: number[] = [];

  menus: Record<string, string> = { ...DEFAULT_MENUS };

  slotCount = 7;

  slots: (number | null)[] = [...DEFAULT_ACTIONS, ...Array(MAX_SLOTS - 6).fill(null)];

  unlockedActions: number[] = [...DEFAULT_ACTIONS];

  passes = new Set<string>();

  tokens: Record<string, number> = {};

  trials: string[] = [];

  knownSkills: Record<string, string> = { '忍耐': '1' };

  learnedSkills: Record<string, LearnedSkill> = {};

  shards: Record<string, number> = { ...DEFAULT_SHARDS };

  shopCatalog: string[] = [...DEFAULT_CATALOG];

  shopStock: ShopStockItem[] = [];

  constructor(state?: Partial<PlayerStateV2> | null, resetStock = true) {
    if (state) {
      this.gold = toInt(state.gold, 0);
      this.fail = toInt(state.fail, 0);
      this.cleared = asArray(state.cleared).map((n) => toInt(n)).filter((n) => n > 0);
      if (state.menus) {
        this.menus = { ...state.menus };
      }
      delete this.menus['小游戏'];
      this.slotCount = toInt(state.slot_count, 7);
      this.slots = Array.from({ length: MAX_SLOTS }, (_, index) => {
        const value = asArray(state.slots)[index];
        return value === null || value === undefined ? null : toInt(value);
      });
      this.unlockedActions = asArray(state.unlocked_actions).map((n) => toInt(n));
      if (this.unlockedActions.length === 0) {
        this.unlockedActions = [...DEFAULT_ACTIONS];
      }
      this.passes = new Set(asArray(state.passes).map((name) => String(name)));
      this.tokens = Object.fromEntries(
        Object.entries(asRecord(state.tokens)).map(([name, value]) => [name, toInt(value)]),
      );
      this.trials = asArray(state.trials).map((name) => String(name));
      this.knownSkills = asRecord(state.known_skills) as Record<string, string>;
      if (Object.keys(this.knownSkills).length === 0) {
        this.knownSkills = { '忍耐': '1' };
      }
      this.learnedSkills = asRecord(state.learned_skills) as Record<string, LearnedSkill>;
      this.shards = asRecord(state.shards) as Record<string, number>;
      if (Object.keys(this.shards).length === 0) {
        this.shards = { ...DEFAULT_SHARDS };
      }
      this.shopCatalog = asArray(state.shop_catalog).map((name) => String(name));
      if (this.shopCatalog.length === 0) {
        this.shopCatalog = [...DEFAULT_CATALOG];
      }
      this.shopStock = asArray(state.shop_stock).map((item) => ({ ...item }));
      if (this.shopCatalog.includes('魔火')) {
        for (const trial of ['冰原试炼', '魔火试炼']) {
          if (!this.trials.includes(trial)) {
            this.trials.push(trial);
          }
        }
      }
    }
    if (resetStock) {
      this.resetShopStock();
    }
  }

  static fromRaw(raw: any): Player | null {
    if (!raw || typeof raw !== 'object') {
      return null;
    }
    const version = Number.isInteger(raw.version) ? raw.version : 1;
    if (version > MAX_SAVE_VERSION) {
      return null;
    }
    if (version === 2) {
      const data = raw.player && typeof raw.player === 'object' ? raw.player : {};
      const hasStock = Array.isArray(data.shop_stock);
      return new Player(data, !hasStock);
    }

    // v1：旧桌面版扁平的存档结构。
    const progress = Math.max(1, toInt(raw.progress, 1));
    const assigned = raw.actiondict
      ? Object.keys(asRecord(raw.actiondict)).map((n) => toInt(n))
      : [...DEFAULT_ACTIONS];
    const actionList = Array.isArray(raw.actionlist)
      ? raw.actionlist
      : [...DEFAULT_ACTIONS, ...Array(30).fill(0)];
    const slots: (number | null)[] = Array(MAX_SLOTS).fill(null);
    for (const index of assigned) {
      if (index >= 0 && index < MAX_SLOTS) {
        slots[index] = index < actionList.length ? toInt(actionList[index], 0) : 0;
      }
    }
    const passes: string[] = [];
    const tokens: Record<string, number> = {};
    for (const [name, value] of Object.entries(asRecord(raw.Certificate))) {
      if (value === true) {
        passes.push(name);
      } else if (typeof value === 'number') {
        tokens[name] = toInt(value);
      }
    }
    let trials: string[] = [];
    if (Array.isArray(raw.challenge_list)) {
      trials = raw.challenge_list.map((name: unknown) => String(name));
    } else {
      if (progress >= 4) {
        trials.push('天马试炼');
      }
      if (progress >= 7) {
        trials.push('狗爪试炼');
      }
    }
    const state: Partial<PlayerStateV2> = {
      gold: toInt(raw.gold, 0),
      fail: toInt(raw.fail, 0),
      cleared: Array.from({ length: Math.max(0, progress - 1) }, (_, i) => i + 1),
      menus: raw.maindict ? asRecord(raw.maindict) : { ...DEFAULT_MENUS },
      slot_count: toInt(raw.num_of_action, 7),
      slots,
      unlocked_actions: raw.allactiondict
        ? Object.keys(asRecord(raw.allactiondict)).map((n) => toInt(n))
        : [...DEFAULT_ACTIONS],
      passes,
      tokens,
      trials,
      known_skills: raw.skill_allskill ? asRecord(raw.skill_allskill) : { '忍耐': '1' },
      learned_skills: raw.skill_my_skill ? asRecord(raw.skill_my_skill) : {},
      shards: raw.shop_my_puzzle ? asRecord(raw.shop_my_puzzle) : { ...DEFAULT_SHARDS },
      shop_catalog: raw.shop_puzzle_list ? asArray(raw.shop_puzzle_list) : [...DEFAULT_CATALOG],
      shop_stock: Array.isArray(raw.shop_puzzle_state) ? raw.shop_puzzle_state : [],
    };
    return new Player(state, !Array.isArray(raw.shop_puzzle_state));
  }

  get progress(): number {
    return this.cleared.length ? Math.max(...this.cleared) + 1 : 1;
  }

  set progress(value: number) {
    const count = Math.max(1, Math.trunc(value)) - 1;
    this.cleared = Array.from({ length: count }, (_, index) => index + 1);
  }

  get maindict(): Record<string, string> {
    return this.menus;
  }

  get challengeList(): string[] {
    return this.trials;
  }

  get actionDict(): Record<number, string> {
    const result: Record<number, string> = {};
    this.slots.forEach((actionId, index) => {
      if (actionId !== null && validActionIds.has(actionId)) {
        result[index] = actionInfo[actionId]?.name ?? String(actionId);
      }
    });
    return result;
  }

  get allActionDict(): Record<number, string> {
    const result: Record<number, string> = {};
    for (const actionId of this.unlockedActions) {
      if (validActionIds.has(actionId)) {
        result[actionId] = actionInfo[actionId]?.name ?? String(actionId);
      }
    }
    return result;
  }

  get actionList(): number[] {
    const values = this.slots.map((slot) => slot ?? 0);
    while (values.length < 36) {
      values.push(0);
    }
    return values.slice(0, 36);
  }

  get equippedActions(): number[] {
    return Object.keys(this.actionDict)
      .map((slot) => Number(slot))
      .map((slot) => this.slots[slot])
      .filter((actionId): actionId is number => actionId !== null);
  }

  setSlot(index: number, actionId: number): void {
    if (index < 0 || index >= MAX_SLOTS) {
      throw new RangeError(`槽位越界: ${index}`);
    }
    this.slots[index] = actionId;
  }

  unlockAction(actionId: number): void {
    if (!this.unlockedActions.includes(actionId)) {
      this.unlockedActions.push(actionId);
    }
  }

  hasPass(name: string): boolean {
    return this.passes.has(name);
  }

  setPass(name: string, value = true): void {
    if (value) {
      this.passes.add(name);
      delete this.tokens[name];
    } else {
      this.passes.delete(name);
      delete this.tokens[name];
    }
  }

  token(name: string): number {
    return this.tokens[name] ?? 0;
  }

  setToken(name: string, amount: number): void {
    this.passes.delete(name);
    this.tokens[name] = Math.trunc(amount);
  }

  addToken(name: string, amount: number): void {
    this.setToken(name, this.token(name) + amount);
  }

  certValue(name: string): boolean | number {
    if (this.hasPass(name)) {
      return true;
    }
    return this.token(name);
  }

  addPass(name: string): void {
    this.setPass(name, true);
  }

  getShard(name: string): number {
    return this.shards[name] ?? 0;
  }

  addShard(name: string, amount: number): void {
    this.shards[name] = this.getShard(name) + amount;
  }

  resetShopStock(): void {
    this.shopStock = [];
    let id = 0;
    for (const name of this.shopCatalog) {
      if (random() <= (SHARD_SPAWN_CHANCE[name] ?? -1)) {
        this.shopStock.push({
          id,
          name,
          price: SHARD_PRICE[name] ?? 0,
          num: 10,
        });
        id += 1;
      }
    }
  }

  toState(): PlayerStateV2 {
    return {
      gold: this.gold,
      fail: this.fail,
      cleared: [...this.cleared].sort((a, b) => a - b),
      menus: { ...this.menus },
      slot_count: this.slotCount,
      slots: [...this.slots],
      unlocked_actions: [...this.unlockedActions],
      passes: [...this.passes].sort(),
      tokens: { ...this.tokens },
      trials: [...this.trials],
      known_skills: { ...this.knownSkills },
      learned_skills: Object.fromEntries(
        Object.entries(this.learnedSkills).map(([name, info]) => [name, { ...info }]),
      ),
      shards: { ...this.shards },
      shop_catalog: [...this.shopCatalog],
      shop_stock: this.shopStock.map((item) => ({ ...item })),
    };
  }
}
