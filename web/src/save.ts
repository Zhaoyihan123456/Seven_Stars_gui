import { Player, type PlayerStateV2 } from './player';

const SAVE_KEY = 'seven-stars-save';
const BACKUP_KEY = 'seven-stars-save-backup';

interface SaveEnvelope {
  version: number;
  saved_at: string;
  player: PlayerStateV2;
}

export function saveGame(player: Player): boolean {
  const data: SaveEnvelope = {
    version: 2,
    saved_at: new Date().toISOString(),
    player: player.toState(),
  };
  try {
    const previous = localStorage.getItem(SAVE_KEY);
    if (previous) {
      localStorage.setItem(BACKUP_KEY, previous);
    }
    localStorage.setItem(SAVE_KEY, JSON.stringify(data));
    return true;
  } catch {
    return false;
  }
}

export function loadGame(): Player | null {
  for (const key of [SAVE_KEY, BACKUP_KEY]) {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) {
        continue;
      }
      const parsed = JSON.parse(raw);
      const player = Player.fromRaw(parsed);
      if (player) {
        return player;
      }
    } catch {
      // 损坏的存档继续尝试备份。
    }
  }
  return null;
}

export function hasSave(): boolean {
  return Boolean(localStorage.getItem(SAVE_KEY) || localStorage.getItem(BACKUP_KEY));
}

export function clearSave(): void {
  localStorage.removeItem(SAVE_KEY);
  localStorage.removeItem(BACKUP_KEY);
}

export function exportSaveText(player: Player): string {
  return JSON.stringify(
    {
      version: 2,
      saved_at: new Date().toISOString(),
      player: player.toState(),
    },
    null,
    2,
  );
}

export function importSaveText(text: string): Player | null {
  try {
    return Player.fromRaw(JSON.parse(text));
  } catch {
    return null;
  }
}
