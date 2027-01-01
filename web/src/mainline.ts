import { levels } from './data/gameData';
import { runSpec } from './level';
import type { Player } from './player';
import { runStory } from './stories';
import { ui } from './ui';

export async function mainline(player: Player): Promise<void> {
  while (true) {
    ui.clearScreen();
    ui.setHeader('主线');
    const maxChapter = Math.max(
      ...Object.keys(levels).map((level) => Math.ceil(Number(level) / 10)),
    );
    const unit = Math.min(Math.floor((player.progress - 1) / 10) + 1, maxChapter);
    ui.print(`目前解锁至第${unit}章`);
    const choices: [string, number][] = [['返回主界面', 0]];
    for (let chapter = 1; chapter <= unit; chapter += 1) {
      choices.push([`第${chapter}章`, chapter]);
    }
    const current = await ui.input<number>(choices, '选择章节');
    if (current === 0) {
      return;
    }
    while (true) {
      ui.clearScreen();
      ui.setHeader(`第${current}章`);
      if (current === unit) {
        if (player.progress > current * 10) {
          ui.print('本章关卡已经全部通关');
        } else {
          ui.print(`目前解锁至第${player.progress}关`);
        }
      } else {
        ui.print('本章关卡已经全部通关');
      }

      const chapterChoices: [string, number | string][] = [['返回章节界面', 0]];
      const last = Math.min(current * 10 + 1, player.progress + 1);
      for (let level = (current - 1) * 10 + 1; level < last; level += 1) {
        chapterChoices.push([`第${level}关`, level]);
      }
      if (current < unit || player.progress > current * 10) {
        chapterChoices.push(['章末剧情', 'D']);
      }

      const selected = await ui.input<number | string>(chapterChoices, '选择要挑战的关卡');
      if (selected === 'D') {
        await ui.input([['进入章末剧情', 'ok']], '');
        await runStory(current);
        await ui.input([['返回', 'ok']], '');
        continue;
      }
      if (selected === 0) {
        break;
      }
      ui.clearScreen();
      ui.setHeader(`第${selected}关`);
      try {
        const spec = levels[String(selected)];
        if (spec) {
          await runSpec(player, spec, Number(selected));
        }
      } catch (error) {
        console.error(error);
        ui.print('意外闪退，不过放心，这局之前的信息未丢失');
        await ui.input([['确定', 'ok']], '');
      }
    }
  }
}
