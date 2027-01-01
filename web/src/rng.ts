let state = 0x9e3779b9;

function nextUint32(): number {
  // mulberry32：短小、足够均匀，不依赖任何第三方包。
  state = (state + 0x6d2b79f5) >>> 0;
  let t = state;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return (t ^ (t >>> 14)) >>> 0;
}

export function setSeed(seed: number): void {
  state = seed >>> 0 || 0x9e3779b9;
}

export function seedFromClock(): void {
  const cryptoObject = globalThis.crypto;
  let seed = Date.now() ^ Math.floor(Math.random() * 0xffffffff);
  if (cryptoObject?.getRandomValues) {
    const buffer = new Uint32Array(1);
    cryptoObject.getRandomValues(buffer);
    seed ^= buffer[0];
  }
  setSeed(seed);
}

export function random(): number {
  return nextUint32() / 0x100000000;
}

/** 与 numpy.random.randint 的常用单参数/双参数形式对应。 */
export function randint(low: number, high?: number): number {
  if (high === undefined) {
    high = low;
    low = 0;
  }
  const span = Math.max(1, Math.floor(high - low));
  return low + Math.floor(random() * span);
}

export function choice<T>(items: readonly T[]): T {
  if (items.length === 0) {
    throw new Error('不能从空数组中选择');
  }
  return items[Math.floor(random() * items.length)];
}

export function weightedChoice<T>(items: readonly T[], weights: readonly number[]): T {
  if (items.length !== weights.length || items.length === 0) {
    throw new Error('加权选择的数组长度不一致');
  }
  const total = weights.reduce((sum, value) => sum + Math.max(0, value), 0);
  if (total <= 0) {
    return choice(items);
  }
  let roll = random() * total;
  for (let index = 0; index < items.length; index += 1) {
    roll -= Math.max(0, weights[index]);
    if (roll < 0) {
      return items[index];
    }
  }
  return items[items.length - 1];
}

export function sampleWithoutReplacement<T>(items: readonly T[], count: number): T[] {
  const pool = [...items];
  const selected: T[] = [];
  const take = Math.min(Math.max(0, count), pool.length);
  for (let index = 0; index < take; index += 1) {
    const pick = Math.floor(random() * pool.length);
    selected.push(pool.splice(pick, 1)[0]);
  }
  return selected;
}

export function uniform(count: number): number[] {
  return Array.from({ length: count }, () => random());
}
