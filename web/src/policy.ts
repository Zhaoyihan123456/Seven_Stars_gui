import { SevenStarsEnv } from './env';
import {
  actionIds as ACTION_IDS,
  actionInfo,
  validActionIds as VALID_IDS,
} from './data/gameData';
import { choice, random, weightedChoice } from './rng';
import type { Signals } from './types';

const BASE_ACTIONS = [0, 1, 2, 3, 4, 5] as const;
const SERIES_CORE_ACTIONS = [0, 1, 3, 5] as const;

export const POLICY_ACTIONS: Record<string, number[]> = {
  policy0: [...BASE_ACTIONS],
  policy1: [...SERIES_CORE_ACTIONS, 6, 7, 8],
  policy2: [...SERIES_CORE_ACTIONS, 6, 7, 8],
  policy_sky_horse: [...SERIES_CORE_ACTIONS, 6, 7, 8],
  policy3: [...SERIES_CORE_ACTIONS, 8, 9, 10],
  policy4: [...SERIES_CORE_ACTIONS, 8, 9, 10, 11, 12],
  policy_knife: [...SERIES_CORE_ACTIONS, 8, 9, 13, 14],
  policy5: [...SERIES_CORE_ACTIONS, 8, 19, 20],
  policy6: [...SERIES_CORE_ACTIONS, 8, 17, 18, 19, 20],
  policy7: [...SERIES_CORE_ACTIONS, 8, 20, 26, 27],
  policy8: [...SERIES_CORE_ACTIONS, 8, 17, 18, 20, 26, 27],
  policy_dragon: [...SERIES_CORE_ACTIONS, 8, 17, 18, 19, 20, 26, 27, 28],
  policy9: [...SERIES_CORE_ACTIONS, 8, 17, 18, 20, 26, 27],
};

export type Policy = ((
  s1: number,
  s2: number,
  a2: number,
  P: number,
  f1: Signals,
  f2: Signals,
  enemyActions?: Iterable<number | string> | null,
) => [number, string | null]) & { actions: readonly number[] };

interface BattleContext {
  ownQi: number;
  enemyQi: number;
  playerAction: number;
  changeProb: number;
  ownSignals: Signals;
  enemySignals: Signals;
  enemyActions: number[];
}

interface RoundOutcome {
  kind: 'win' | 'loss' | 'continue';
  ownQi: number;
  enemyQi: number;
  ownSignals: Signals;
  enemySignals: Signals;
}

interface RankedAction {
  action: number;
  tier: number;
  score: number;
  outcomeScores: number[];
}

const RESULT_WIN = 'win';
const RESULT_LOSS = 'loss';
const TIER_WIN = 2;
const TIER_SAFE = 1;
const TIER_RISKY = 0;

const WIN_SCORE = 6.5;
const LOSS_SCORE = -6.5;
const OWN_QI_WEIGHT = 4.0;
const ENEMY_QI_WEIGHT = 1.0;
const OWN_SIGNAL_WEIGHT = 0.08;
const ENEMY_SIGNAL_WEIGHT = 0.04;
const SOFTMAX_TEMPERATURE = 0.9;

function normalizeLoadout(actions: unknown): Set<number> {
  if (!actions) {
    return new Set();
  }
  const iterable = typeof actions === 'string' || typeof actions === 'number'
    ? [actions]
    : Array.from(actions as Iterable<unknown>);
  const result = new Set<number>();
  for (const item of iterable) {
    const id = typeof item === 'string'
      ? Object.entries(ACTION_IDS).find(([name]) => name === item)?.[1]
      : Number(item);
    if (id !== undefined && VALID_IDS.has(id)) {
      result.add(id);
    }
  }
  return result;
}

function availableAction(action: number, qi: number, signals: Signals): boolean {
  const info = actionInfo[action];
  if ((info.cost ?? 0) > qi) {
    return false;
  }
  for (const [need, count] of Object.entries(info.base ?? {})) {
    if ((signals[Number(need)] ?? 0) < count) {
      return false;
    }
  }
  return true;
}

function candidateActions(actions: readonly number[], context: BattleContext): number[] {
  const candidates = actions.filter(
    (action) => availableAction(action, context.ownQi, context.ownSignals),
  );
  if (candidates.length > 0) {
    return candidates;
  }
  if (availableAction(0, context.ownQi, context.ownSignals)) {
    return [0];
  }
  return [...actions];
}

function playerActions(context: BattleContext): number[] {
  const actions = [...context.enemyActions]
    .filter((action) => availableAction(action, context.enemyQi, context.enemySignals))
    .sort((a, b) => a - b);
  if (actions.length > 0) {
    return actions;
  }
  const fallback = BASE_ACTIONS.filter(
    (action) => availableAction(action, context.enemyQi, context.enemySignals),
  );
  return fallback.length > 0 ? fallback : [context.playerAction];
}

function playRound(aiAction: number, playerAction: number, context: BattleContext): RoundOutcome {
  const env = new SevenStarsEnv();
  env.s1 = context.enemyQi;
  env.s2 = context.ownQi;
  env.signal1 = { ...context.enemySignals };
  env.signal2 = { ...context.ownSignals };
  const result = env.step(playerAction, aiAction);
  let kind: RoundOutcome['kind'] = 'win';
  if (result.done2) {
    kind = RESULT_LOSS;
  } else if (result.done1) {
    kind = RESULT_WIN;
  } else {
    kind = 'continue';
  }
  return {
    kind,
    ownQi: result.s2,
    enemyQi: result.s1,
    ownSignals: result.f2,
    enemySignals: result.f1,
  };
}

function sumSignals(signals: Signals): number {
  return Object.values(signals).reduce((sum, value) => sum + value, 0);
}

function positionScore(outcome: RoundOutcome): number {
  return (
    OWN_QI_WEIGHT * outcome.ownQi
    - ENEMY_QI_WEIGHT * outcome.enemyQi
    + OWN_SIGNAL_WEIGHT * sumSignals(outcome.ownSignals)
    - ENEMY_SIGNAL_WEIGHT * sumSignals(outcome.enemySignals)
  );
}

function outcomeScore(outcome: RoundOutcome): number {
  if (outcome.kind === RESULT_WIN) {
    return WIN_SCORE;
  }
  if (outcome.kind === RESULT_LOSS) {
    return LOSS_SCORE;
  }
  return positionScore(outcome);
}

function rankActions(
  candidates: readonly number[],
  context: BattleContext,
  players: readonly number[],
  readMode: boolean,
): RankedAction[] {
  const results: RankedAction[] = [];
  for (const aiAction of candidates) {
    const outcomes = players.map(
      (playerAction) => playRound(aiAction, playerAction, context),
    );
    const outcomeScores = outcomes.map(outcomeScore);
    let tier: number;
    let score: number;
    if (readMode) {
      const outcome = outcomes[0];
      if (outcome.kind === RESULT_WIN) {
        tier = TIER_WIN;
      } else if (outcome.kind === RESULT_LOSS) {
        tier = TIER_RISKY;
      } else {
        tier = TIER_SAFE;
      }
      score = outcomeScore(outcome);
    } else {
      if (outcomes.every((outcome) => outcome.kind === RESULT_WIN)) {
        tier = TIER_WIN;
      } else if (outcomes.every((outcome) => outcome.kind !== RESULT_LOSS)) {
        tier = TIER_SAFE;
      } else {
        tier = TIER_RISKY;
      }
      score = outcomeScores.reduce((sum, value) => sum + value, 0) / outcomes.length;
    }
    results.push({ action: aiAction, tier, score, outcomeScores });
  }
  results.sort((a, b) => (b.tier - a.tier) || (b.score - a.score) || (a.action - b.action));
  return results;
}

function dominates(better: RankedAction, worse: RankedAction): boolean {
  if (better.outcomeScores.length !== worse.outcomeScores.length) {
    return false;
  }
  let strictlyBetter = false;
  for (let index = 0; index < better.outcomeScores.length; index += 1) {
    if (better.outcomeScores[index] < worse.outcomeScores[index]) {
      return false;
    }
    if (better.outcomeScores[index] > worse.outcomeScores[index]) {
      strictlyBetter = true;
    }
  }
  return strictlyBetter;
}

function pruneDominated(pool: RankedAction[]): RankedAction[] {
  const kept = pool.filter(
    (candidate) => !pool.some(
      (other) => other.action !== candidate.action && dominates(other, candidate),
    ),
  );
  return kept.length > 0 ? kept : pool;
}

function winningActions(ranking: RankedAction[]): number[] {
  return ranking.filter((item) => item.tier === TIER_WIN).map((item) => item.action);
}

function bestAction(ranking: RankedAction[]): number {
  const wins = winningActions(ranking);
  if (wins.length > 0) {
    return wins[0];
  }
  const pool = pruneDominated(ranking);
  pool.sort((a, b) => (b.score - a.score) || (a.action - b.action));
  return pool[0].action;
}

function chooseAction(ranking: RankedAction[]): number {
  const wins = winningActions(ranking);
  if (wins.length > 0) {
    return choice(wins);
  }
  const pool = [...pruneDominated(ranking)].sort(
    (a, b) => (b.score - a.score) || (a.action - b.action),
  );
  if (pool.length === 1) {
    return pool[0].action;
  }
  const best = pool[0].score;
  const weights = pool.map((item) => Math.exp((item.score - best) / SOFTMAX_TEMPERATURE));
  return weightedChoice(pool.map((item) => item.action), weights);
}

function changeText(baseAction: number, action: number): string {
  return `AI使用了变手, 他原本出的：${actionInfo[baseAction].name}, 他变成了${actionInfo[action].name}`;
}

function buildContext(
  s1: number,
  s2: number,
  a2: number,
  P: number,
  f1: Signals,
  f2: Signals,
  enemyActions: Iterable<number | string> | null | undefined,
): BattleContext {
  const playerAction = Number.isInteger(a2) && VALID_IDS.has(a2) ? a2 : 0;
  return {
    ownQi: s1,
    enemyQi: s2,
    playerAction,
    changeProb: P === null || P === undefined ? 0 : Number(P),
    ownSignals: f1 ?? {},
    enemySignals: f2 ?? {},
    enemyActions: [...normalizeLoadout(enemyActions)],
  };
}

function decide(actions: readonly number[], context: BattleContext): [number, string | null] {
  const candidates = candidateActions(actions, context);
  const predictionActions = playerActions(context);
  const prediction = rankActions(candidates, context, predictionActions, false);
  const current = rankActions(candidates, context, [context.playerAction], true);
  const read = context.changeProb > 0 && random() <= context.changeProb;
  const baseAction = bestAction(prediction);
  let action: number;

  if (current[0].tier === TIER_WIN) {
    action = choice(current.filter((item) => item.tier === TIER_WIN).map((item) => item.action));
  } else {
    const allowed = current[0].tier === TIER_SAFE
      ? current.filter((item) => item.tier !== TIER_RISKY).map((item) => item.action)
      : current.map((item) => item.action);
    if (read) {
      const ranking = current.filter((item) => allowed.includes(item.action));
      action = chooseAction(ranking);
    } else {
      const ranking = rankActions(
        allowed,
        context,
        predictionActions,
        false,
      );
      action = chooseAction(ranking);
    }
  }

  let text: string | null = null;
  if (read && action !== baseAction) {
    text = changeText(baseAction, action);
  }
  return [action, text];
}

function makePolicy(name: string, actions: readonly number[] = POLICY_ACTIONS[name]): Policy {
  const policy = ((
    s1: number,
    s2: number,
    a2: number,
    P: number,
    f1: Signals,
    f2: Signals,
    enemyActions?: Iterable<number | string> | null,
  ): [number, string | null] => decide(
    actions,
    buildContext(s1, s2, a2, P, f1, f2, enemyActions),
  )) as Policy;
  policy.actions = actions;
  return policy;
}

export const policies: Record<string, Policy> = {
  policy0: makePolicy('policy0'),
  policy1: makePolicy('policy1'),
  policy2: makePolicy('policy2'),
  policy_sky_horse: makePolicy('policy_sky_horse'),
  policy3: makePolicy('policy3'),
  policy4: makePolicy('policy4'),
  policy_knife: makePolicy('policy_knife'),
  policy5: makePolicy('policy5'),
  policy6: makePolicy('policy6'),
  policy7: makePolicy('policy7'),
  policy8: makePolicy('policy8'),
  policy_dragon: makePolicy('policy_dragon'),
  policy9: makePolicy('policy9'),
};
