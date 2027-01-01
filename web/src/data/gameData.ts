import actionsJson from './actions.json';
import codexJson from './codex.json';
import levelsJson from './levels.json';
import trialsJson from './trials.json';
import type {
  AbilityEntry,
  ActionInfo,
  LevelData,
  SkillEntry,
} from '../types';

export const actionIds = actionsJson.actionIds as Record<string, number>;
export const actionInfo = actionsJson.actionInfo as unknown as ActionInfo[];
export const validActionIds = new Set<number>(Object.values(actionIds));

export const levels = levelsJson as unknown as Record<string, LevelData>;

/** 冰原试炼：替代被移除的冰湖迷宫，成为魔火残魂2的新来源。 */
export const iceTrial: LevelData = {
  name: '丁波',
  intro: ['挑战开始！'],
  rounds: [
    {
      text: '丁波：第二缕残魂就在冰原上。赢下我，它就是你的。',
      policy: 'policy4',
      p: 0.2,
      skills: { '无中生有': { prob: 0.15 } },
    },
    {
      text: '丁波：有点意思，再来！',
      policy: 'policy6',
      p: 0.25,
      skills: { '无中生有': { prob: 0.2 } },
    },
  ],
  first: [
    { type: 'say', text: '丁波：你赢了。冰原上的第二缕残魂，归你了。' },
    { type: 'say', text: '******恭喜首通!******' },
    { type: 'say', text: '获得魔火残魂2!' },
    { type: 'say', text: '获得60金币!' },
    { type: 'pass', name: '魔火残魂2' },
    { type: 'gold', amount: 60 },
  ],
  replay: [
    { type: 'say', text: '丁波：冰原上的风，还是那么冷。' },
    { type: 'say', text: '获得40金币!' },
    { type: 'gold', amount: 40 },
  ],
  firstPass: '魔火残魂2',
};

export const trials: Record<string, LevelData> = {
  ...(trialsJson as unknown as Record<string, LevelData>),
  '冰原试炼': iceTrial,
};

export const typeLabel = codexJson.typeLabel as Record<string, string>;
export const typeNote = codexJson.typeNote as Record<string, string>;
export const moveGroups = codexJson.moveGroups as [string, number[]][];
export const moveStories = codexJson.moveStories as Record<string, string[]>;
export const groupStories = codexJson.groupStories as Record<string, string[]>;
export const skillEntries = codexJson.skillEntries as SkillEntry[];
export const enemyAbilities = codexJson.enemyAbilities as AbilityEntry[];
