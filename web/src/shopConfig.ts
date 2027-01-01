export const SHARD_PRICE: Record<string, number> = {
  '魔火': -1,
  '天马': 5,
  '狗爪': 8,
  '剁': 10,
  '青龙': 12,
  '赤龙': 12,
};

export const SHARD_SPAWN_CHANCE: Record<string, number> = {
  '魔火': -1,
  '天马': 1,
  '狗爪': 0.8,
  '剁': 0.75,
  '青龙': 0.7,
  '赤龙': 0.7,
};

export function shardSellPrice(name: string): number {
  const price = SHARD_PRICE[name] ?? 0;
  return price > 0 ? Math.floor(price * 0.6) : 0;
}
