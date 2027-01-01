export type Signals = Record<number, number>;

export type ActionType = 'attack' | 'energy' | 'guard' | 'hardguard';

export interface ActionInfo {
  name: string;
  type: ActionType;
  cost: number;
  xiqi?: number;
  qiangxi?: number;
  damage?: number | number[];
  envy?: number[];
  skill?: number;
  base?: Record<number, number>;
  T?: number;
}

export type SkillConfig = Record<string, Record<string, number>>;

export interface RoundData {
  text: string;
  policy: string;
  p: number;
  skills: SkillConfig | null;
}

export interface GameOp {
  type:
    | 'say' | 'gold' | 'advance' | 'unlockMenu' | 'unlockPuzzle'
    | 'unlockChallenge' | 'pass' | 'unlockSkill' | 'tokens' | 'shards'
    | 'wait' | 'confirm' | 'run' | 'chance';
  text?: string;
  amount?: number;
  label?: string;
  key?: string;
  name?: string;
  announce?: string;
  skillId?: string;
  seconds?: number;
  value?: string;
  prompt?: string;
  story?: string;
  prob?: number;
  unlessPass?: string | null;
  ops?: GameOp[];
}

export interface LevelData {
  name: string;
  intro: string[];
  rounds: RoundData[];
  first: GameOp[];
  replay: GameOp[];
  firstPass: string | null;
  after?: string | null;
}

export interface SkillEntry {
  name: string;
  unlock: string;
  trigger: string;
  effect: string;
  base: number;
  growth: number;
  max_level: number;
  notes: string[];
  label?: string;
}

export interface AbilityEntry {
  name: string;
  trigger: string;
  effect: string;
  notes: string[];
}

export type ChoiceValue = string | number | null;
export type Choice = [string, ChoiceValue];

export interface ChoiceOption {
  label: string;
  value: ChoiceValue;
  secondary?: boolean;
}
