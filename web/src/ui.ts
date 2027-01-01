import { actionInfo } from './data/gameData';
import type { Choice, ChoiceValue, Signals } from './types';

interface Theme {
  icon: string;
  subtitle: string;
  accent: string;
  accentLight: string;
  accentDim: string;
  accentSoft: string;
}

const THEMES: Record<string, Theme> = {
  main: {
    icon: '✦', subtitle: 'SEVEN STARS · 七星',
    accent: '#a36a00', accentLight: '#bf7e00',
    accentDim: '#ecd8a7', accentSoft: '#fff8e4',
  },
  mainline: {
    icon: '⚔', subtitle: 'MAIN STORY · 主线征程',
    accent: '#c2410c', accentLight: '#dd5a1e',
    accentDim: '#f3c7b0', accentSoft: '#fff2ea',
  },
  codex: {
    icon: '▤', subtitle: 'CODEX · 七星图鉴',
    accent: '#0f766e', accentLight: '#12938a',
    accentDim: '#aee3dc', accentSoft: '#e9fbf8',
  },
  shop: {
    icon: '◈', subtitle: 'SHOP · 丁波的杂货铺',
    accent: '#b45309', accentLight: '#cf6a10',
    accentDim: '#f0d1aa', accentSoft: '#fff4e6',
  },
  outing: {
    icon: '◎', subtitle: 'LOADOUT · 出战招式',
    accent: '#4338ca', accentLight: '#5548e0',
    accentDim: '#c8cdf5', accentSoft: '#eef0ff',
  },
  skill: {
    icon: '✧', subtitle: 'SKILLS · 技能修行',
    accent: '#7c3aed', accentLight: '#8f5bf0',
    accentDim: '#ddc9f7', accentSoft: '#f5efff',
  },
  dragon: {
    icon: '❂', subtitle: 'DRAGON WHEEL · 神龙转盘',
    accent: '#be123c', accentLight: '#d62850',
    accentDim: '#f3bfca', accentSoft: '#fff0f3',
  },
  tutorial: {
    icon: '✎', subtitle: 'TUTORIAL · 新手教程',
    accent: '#0369a1', accentLight: '#087ebd',
    accentDim: '#b6d9ee', accentSoft: '#e9f6ff',
  },
  trial: {
    icon: '⚑', subtitle: 'CHALLENGE · 试炼',
    accent: '#4d7c0f', accentLight: '#5e9412',
    accentDim: '#d2e5b1', accentSoft: '#f3fbe7',
  },
};

const MARK_IDS = [11, 17, 19, 22, 26];
const STACK_IDS = [13];

function resolveTheme(title: string): string {
  const text = title.trim();
  if (text.includes('图鉴')) return 'codex';
  if (text.includes('神龙转盘')) return 'dragon';
  if (text.includes('新手教程')) return 'tutorial';
  if (text.includes('试炼')) return 'trial';
  if (['我的招式', '出战招式', '更换出战招式', '购买新槽位', '合成'].some((word) => text.includes(word))) return 'outing';
  if (['技能', '学习成功', '升级成功', '已学习的技能'].some((word) => text.includes(word))) return 'skill';
  if (['商店', '碎片', '出售', '购买', '确认购买', '老虎机', '魔火残魂'].some((word) => text.includes(word))) return 'shop';
  if (['主线', '章', '神器'].some((word) => text.includes(word)) || text.includes('关')) return 'mainline';
  return 'main';
}

function asArray<T>(value: T[] | readonly T[]): T[] {
  return Array.isArray(value) ? [...value] : [...value];
}

export function sleep(seconds: number): Promise<void> {
  const querySpeed = Number(new URLSearchParams(window.location.search).get('speed'));
  const speed = Number.isFinite(querySpeed) && querySpeed > 0 ? Math.min(querySpeed, 4) : 0.4;
  return new Promise((resolve) => {
    window.setTimeout(resolve, Math.max(0, seconds * 1000 * speed));
  });
}

export class GameUI {
  private headerLabel!: HTMLElement;

  private subtitleLabel!: HTMLElement;

  private brandIcon!: HTMLElement;

  private statusLabel!: HTMLElement;

  private battlePanel!: HTMLElement;

  private battleLog!: HTMLElement;

  private log!: HTMLElement;

  private logCaption!: HTMLElement;

  private promptLabel!: HTMLElement;

  private choicesEl!: HTMLElement;

  private textForm!: HTMLFormElement;

  private textInput!: HTMLInputElement;

  private signalsButton!: HTMLButtonElement;

  private signalDialog!: HTMLDialogElement;

  private signalTable!: HTMLElement;

  private signalClose!: HTMLButtonElement;

  private playerSignals: Signals = {};

  private enemySignals: Signals = {};

  private pendingTextResolve: ((value: string) => void) | null = null;

  private pendingTextReject: ((reason?: unknown) => void) | null = null;

  init(): void {
    this.headerLabel = document.getElementById('header-label')!;
    this.subtitleLabel = document.getElementById('subtitle-label')!;
    this.brandIcon = document.querySelector('.brand-icon')!;
    this.statusLabel = document.getElementById('status-label')!;
    this.battlePanel = document.getElementById('battle-panel')!;
    this.battleLog = document.getElementById('battle-log')!;
    this.log = document.getElementById('log')!;
    this.logCaption = document.getElementById('log-caption')!;
    this.promptLabel = document.getElementById('prompt-label')!;
    this.choicesEl = document.getElementById('choices')!;
    this.textForm = document.getElementById('text-form') as HTMLFormElement;
    this.textInput = document.getElementById('text-input') as HTMLInputElement;
    this.signalsButton = document.getElementById('signals-button') as HTMLButtonElement;
    this.signalDialog = document.getElementById('signal-dialog') as HTMLDialogElement;
    this.signalTable = document.getElementById('signal-table')!;
    this.signalClose = document.getElementById('signal-close') as HTMLButtonElement;

    this.signalsButton.addEventListener('click', () => this.openSignals());
    this.signalClose.addEventListener('click', () => this.signalDialog.close());
    this.textForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const value = this.textInput.value;
      const resolve = this.pendingTextResolve;
      this.pendingTextResolve = null;
      this.pendingTextReject = null;
      this.textForm.hidden = true;
      this.choicesEl.hidden = true;
      resolve?.(value);
    });
  }

  setHeader(title: string): void {
    const theme = THEMES[resolveTheme(title)] ?? THEMES.main;
    this.headerLabel.textContent = title;
    this.subtitleLabel.textContent = theme.subtitle;
    this.brandIcon.textContent = theme.icon;
    this.statusLabel.style.color = theme.accent;
    this.logCaption.style.color = theme.accent;
    document.documentElement.style.setProperty('--accent', theme.accent);
    document.documentElement.style.setProperty('--accent-light', theme.accentLight);
    document.documentElement.style.setProperty('--accent-dim', theme.accentDim);
    document.documentElement.style.setProperty('--accent-soft', theme.accentSoft);
    document.title = `${title} · 七星`;
  }

  setStatus(text: string): void {
    this.statusLabel.textContent = text;
  }

  print(...args: unknown[]): void {
    const text = args.map(String).join(' ');
    this.appendLogLine(this.log, text, 'log-line');
  }

  battlePrint(...args: unknown[]): void {
    const text = args.map(String).join(' ');
    const line = document.createElement('div');
    line.className = 'battle-line';
    // 战斗实况里只有游戏自己生成的 <span> 金色标记。
    line.innerHTML = text;
    this.battleLog.appendChild(line);
    this.scrollToBottom(this.battleLog);
  }

  private appendLogLine(target: HTMLElement, text: string, className: string): void {
    const line = document.createElement('div');
    line.className = className;
    line.textContent = text;
    target.appendChild(line);
    this.scrollToBottom(target);
  }

  private scrollToBottom(target: HTMLElement): void {
    target.scrollTop = target.scrollHeight;
  }

  clearScreen(): void {
    this.log.replaceChildren();
    this.battleLog.replaceChildren();
    this.battlePanel.hidden = true;
    this.logCaption.textContent = '✦ 信息 · LOG';
    this.promptLabel.textContent = '';
    this.choicesEl.replaceChildren();
    this.choicesEl.hidden = true;
    this.textForm.hidden = true;
    this.textInput.value = '';
    this.playerSignals = {};
    this.enemySignals = {};
  }

  roundClear(): void {
    this.log.replaceChildren();
    this.battleLog.replaceChildren();
  }

  battleEnter(): void {
    this.battleLog.replaceChildren();
    this.battlePanel.hidden = false;
    this.logCaption.textContent = '✦ 其他信息 · LOG';
    this.playerSignals = {};
    this.enemySignals = {};
  }

  battleLeave(): void {
    this.battlePanel.hidden = true;
    this.logCaption.textContent = '✦ 信息 · LOG';
  }

  battleSignals(playerSignals: Signals, enemySignals: Signals): void {
    this.playerSignals = { ...(playerSignals ?? {}) };
    this.enemySignals = { ...(enemySignals ?? {}) };
  }

  private signalRows(): [string, number, number][] {
    const known = new Set([...MARK_IDS, ...STACK_IDS]);
    const extras = [...new Set([
      ...Object.keys(this.playerSignals).map(Number),
      ...Object.keys(this.enemySignals).map(Number),
    ])]
      .filter((id) => !known.has(id))
      .sort((a, b) => a - b);
    return [...MARK_IDS, ...STACK_IDS, ...extras].map((actionId) => {
      const info = actionInfo[actionId];
      const name = info?.name ?? String(actionId);
      const label = STACK_IDS.includes(actionId) ? `${name}层数` : `${name}印记`;
      return [
        label,
        this.playerSignals[actionId] ?? 0,
        this.enemySignals[actionId] ?? 0,
      ];
    });
  }

  private openSignals(): void {
    this.signalTable.replaceChildren();
    const table = document.createElement('table');
    const head = document.createElement('thead');
    const headRow = document.createElement('tr');
    for (const label of ['印记', '你', '对手']) {
      const cell = document.createElement('th');
      cell.textContent = label;
      headRow.appendChild(cell);
    }
    head.appendChild(headRow);
    table.appendChild(head);
    const body = document.createElement('tbody');
    for (const [label, player, enemy] of this.signalRows()) {
      const row = document.createElement('tr');
      for (const value of [label, String(player), String(enemy)]) {
        const cell = document.createElement('td');
        cell.textContent = value;
        row.appendChild(cell);
      }
      body.appendChild(row);
    }
    table.appendChild(body);
    this.signalTable.appendChild(table);
    if (typeof this.signalDialog.showModal === 'function') {
      this.signalDialog.showModal();
    } else {
      this.signalDialog.setAttribute('open', '');
    }
  }

  /** 显示按钮组；返回被点击按钮的 value。 */
  input<T extends ChoiceValue = string>(choices: readonly Choice[], prompt = ''): Promise<T> {
    this.promptLabel.textContent = prompt ? `▸ ${prompt}` : '';
    this.clearChoices();
    this.textForm.hidden = true;
    return new Promise<T>((resolve) => {
      for (const [rawLabel, value] of choices) {
        const label = String(rawLabel);
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'choice-button';
        if (['退出', '离开', '返回', '取消', '跳过', '否'].some((word) => label.includes(word))) {
          button.classList.add('secondary');
        }
        button.textContent = label;
        button.addEventListener('click', () => {
          this.hideChoices();
          resolve(value as T);
        }, { once: true });
        this.choicesEl.appendChild(button);
      }
      this.choicesEl.hidden = false;
    });
  }

  /** 等待一行文本输入；返回用户输入的内容。 */
  inputText(prompt = ''): Promise<string> {
    this.promptLabel.textContent = prompt ? `▸ ${prompt}` : '';
    this.clearChoices();
    this.choicesEl.hidden = true;
    this.textForm.hidden = false;
    this.textInput.value = '';
    this.textInput.inputMode = /数量|次数|编号|答案/.test(prompt) ? 'numeric' : 'text';
    this.textInput.focus();
    return new Promise<string>((resolve, reject) => {
      this.pendingTextResolve = resolve;
      this.pendingTextReject = reject;
    });
  }

  private clearChoices(): void {
    this.choicesEl.replaceChildren();
    this.choicesEl.hidden = true;
  }

  private hideChoices(): void {
    this.choicesEl.hidden = true;
  }

  /** 供“退出游戏并存档”使用的浏览器版退出：返回标题界面。 */
  quitGame(): void {
    this.pendingTextReject?.(new Error('游戏退出'));
    this.pendingTextResolve = null;
    this.pendingTextReject = null;
    window.dispatchEvent(new CustomEvent('seven-stars-return-title'));
  }
}

export const ui = new GameUI();

export function choiceList<T extends ChoiceValue>(
  pairs: readonly [string, T][],
): [string, T][] {
  return asArray(pairs);
}
