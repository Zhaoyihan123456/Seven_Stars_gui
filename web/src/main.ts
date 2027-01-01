import { magicDragon } from './bandit';
import { challenge } from './challenge';
import { introduce } from './codex';
import { mainline } from './mainline';
import { outingCombat } from './outing';
import { Player } from './player';
import { policies } from './policy';
import {
  clearSave,
  exportSaveText,
  hasSave,
  importSaveText,
  loadGame,
  saveGame,
} from './save';
import { skill, syncSkillUnlocks } from './skills';
import { shop } from './shop';
import { runTutorialFight } from './level';
import { seedFromClock } from './rng';
import { sleep, ui } from './ui';
import './style.css';

let activePlayer: Player | null = null;

const landing = document.getElementById('landing')!;
const gameScreen = document.getElementById('game-screen')!;
const continueButton = document.getElementById('continue-button') as HTMLButtonElement;
const newButton = document.getElementById('new-button') as HTMLButtonElement;
const importInput = document.getElementById('import-input') as HTMLInputElement;
const exportButton = document.getElementById('export-button') as HTMLButtonElement;
const landingNote = document.getElementById('landing-note')!;

function setLandingNote(message: string, error = false): void {
  landingNote.textContent = message;
  landingNote.classList.toggle('error', error);
}

function showLanding(): void {
  activePlayer = null;
  gameScreen.hidden = true;
  landing.hidden = false;
  const available = hasSave();
  continueButton.hidden = !available;
  exportButton.hidden = !available;
  setLandingNote(available ? '检测到本机存档。' : '还没有存档，开始新游戏吧。');
}

function showGame(): void {
  landing.hidden = true;
  gameScreen.hidden = false;
}

async function beginnerTutorial(): Promise<void> {
  ui.clearScreen();
  ui.setHeader('新手教程');
  ui.print('下面有请七星大师丁波进行新手训练');
  await sleep(2);
  ui.print('丁波: 我相信大家都知道基本规则，至于技能的属性可以查阅图鉴');
  await sleep(2);
  ui.print('丁波: 或许实战中变手和狗叫更加重要，不过这毕竟是后话了');
  await sleep(2);
  ui.print('丁波: 每次出招前下方会有可选的招式');
  ui.print('丁波: 按下方的按钮即可');
  ui.print('');
  await sleep(3);
  ui.print('丁波: 下面开始实战训练吧！');
  const tutorialPlayer = new Player();
  const won = await runTutorialFight(tutorialPlayer, policies.policy0, 'AI');
  if (won) {
    ui.print('丁波: 不错，你已经掌握了基本的出招和结算。');
  } else {
    ui.print('丁波: 输赢不要紧，记住双方的气和招式结算就行。');
  }
  ui.print('丁波: 无论输赢想必你已经知道了战斗的基本模式，那么请开始你的冒险吧！');
}

async function playGame(player: Player): Promise<void> {
  activePlayer = player;
  while (true) {
    syncSkillUnlocks(player);
    ui.clearScreen();
    ui.setHeader('主界面');
    ui.setStatus(`金币: ${player.gold}    关卡进度: 第${player.progress}关`);
    const choices = Object.entries(player.maindict)
      .map(([label, key]) => [label, key] as [string, string]);
    choices.push(['保存并返回标题', 'Q']);
    ui.print('开始你的冒险吧！');
    const selected = await ui.input<string>(choices, '选择功能');
    if (selected === 'Q') {
      saveGame(player);
      ui.print('已存档，下次再见！');
      await sleep(1);
      activePlayer = null;
      showLanding();
      return;
    }
    if (!Object.values(player.maindict).includes(selected)) {
      ui.print('输入不合法，请重新输入');
      await sleep(1);
      continue;
    }
    if (selected === '1') {
      await mainline(player);
    } else if (selected === '2') {
      await introduce(player);
    } else if (selected === '3') {
      await outingCombat(player);
    } else if (selected === '4') {
      await shop(player);
    } else if (selected === '6') {
      await skill(player);
    } else if (selected === '7') {
      await challenge(player);
    } else if (selected === '8') {
      await magicDragon(player);
    }
    saveGame(player);
  }
}

async function startNewGame(): Promise<void> {
  if (hasSave() && !window.confirm('已有存档，确定要开始新游戏吗？')) {
    return;
  }
  clearSave();
  showGame();
  ui.clearScreen();
  ui.setHeader('游戏开始');
  await sleep(2);
  ui.print('很多很多年后, AI快速发展觉醒了自我意识, 他们扬言在一切领域碾压人类并扬言要统治和奴役人类，除非人们在某项比试中赢过他们');
  ui.print('这时人们想到了一款策略游戏——七星，以及在冷冻仓冰封数百年的你......');
  await sleep(2);
  const selected = await ui.input<string>(
    [['开始新手教程', 'tutorial'], ['跳过教程 ', '114514']],
  );
  if (selected === '114514') {
    ui.print('看来你已经是一个七星老手了，那么请开始你的冒险吧！');
  } else {
    await beginnerTutorial();
  }
  const player = new Player();
  activePlayer = player;
  saveGame(player);
  await sleep(2);
  await playGame(player);
}

async function continueGame(): Promise<void> {
  const player = loadGame();
  if (!player) {
    setLandingNote('存档读取失败，已保留备份。', true);
    return;
  }
  showGame();
  ui.clearScreen();
  ui.setHeader('主界面');
  ui.print('欢迎回来，已读取存档！');
  await sleep(1);
  await playGame(player);
}

function downloadSave(): void {
  const player = loadGame();
  if (!player) {
    setLandingNote('没有可以导出的存档。', true);
    return;
  }
  const blob = new Blob([exportSaveText(player)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'seven-stars-save.json';
  link.click();
  URL.revokeObjectURL(url);
  setLandingNote('存档已导出。');
}

async function importSave(file: File): Promise<void> {
  const player = importSaveText(await file.text());
  if (!player) {
    setLandingNote('导入失败：文件不是有效的七星存档。', true);
    return;
  }
  saveGame(player);
  showLanding();
  setLandingNote('存档导入成功，点击“继续游戏”即可使用。');
}

async function main(): Promise<void> {
  ui.init();
  seedFromClock();

  continueButton.addEventListener('click', () => {
    void continueGame();
  });
  newButton.addEventListener('click', () => {
    void startNewGame();
  });
  exportButton.addEventListener('click', downloadSave);
  importInput.addEventListener('change', () => {
    const file = importInput.files?.[0];
    if (file) {
      void importSave(file);
      importInput.value = '';
    }
  });
  window.addEventListener('seven-stars-return-title', () => {
    showLanding();
  });
  window.addEventListener('beforeunload', () => {
    if (activePlayer) {
      saveGame(activePlayer);
    }
  });
  if ('serviceWorker' in navigator && import.meta.env.PROD) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('./sw.js').catch((error) => {
        console.error('Service worker registration failed', error);
      });
    });
  }

  showLanding();
}

void main();
