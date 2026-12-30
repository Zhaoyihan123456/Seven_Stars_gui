# -*- coding: utf-8 -*-
"""存档模块（v2）
================
- 读：同时支持 v1（无 version 字段的旧存档）与 v2；
- 写：一律写 v2；
- 路径：仍放在项目根目录的 `save_data.json`（源码移入 `src/seven_stars/` 后向上定位）。
- 写入采用「临时文件 + 替换」，替换前把旧文件备份为 `.bak`。
"""
import copy
import json
import os
import shutil
from datetime import datetime

from seven_stars.player.state import PlayerState

CURRENT_VERSION = 2

# 存档文件路径：固定为项目根目录（src/seven_stars/save.py -> 上三级）
SAVE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'save_data.json',
)


def has_save():
    """是否存在存档文件。"""
    return os.path.exists(SAVE_PATH)


def save_game(player):
    """把玩家状态写入 v2 存档。返回是否成功。"""
    data = {
        'version': CURRENT_VERSION,
        'saved_at': datetime.now().astimezone().isoformat(timespec='seconds'),
        'player': copy.deepcopy(player.to_state()).to_dict(),
    }
    try:
        _atomic_write(SAVE_PATH, data)
        return True
    except Exception:
        return False


def load_game(player_factory):
    """读取存档并返回玩家对象；无存档、损坏或版本过新时返回 None。

    v1 存档会被迁移成 v2 结构（但文件本身要等到下一次 save_game 才会变成 v2）。
    """
    raw = _read_json(SAVE_PATH)
    if raw is None:
        raw = _read_json(SAVE_PATH + '.bak')
    if raw is None:
        return None
    try:
        return _build_player(raw, player_factory)
    except Exception:
        return None


def _build_player(raw, player_factory):
    version = raw.get('version', 1)
    if not isinstance(version, int) or version < 1:
        version = 1
    if version > CURRENT_VERSION:
        return None

    if version == 1:
        # 旧加载器会先构造 Player（随机刷新商店），再用存档覆盖；
        # 存档里没有库存时保留那次刷新结果，这里保持一致。
        needs_shop_reset = 'shop_puzzle_state' not in raw
        state = PlayerState.from_v1(raw)
    else:
        needs_shop_reset = False
        state = PlayerState.from_dict(raw.get('player') or {})

    player = player_factory(state)
    if needs_shop_reset:
        player.shop_info.puzzle_shop_reset()
    return player


def _read_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _atomic_write(path, data):
    tmp = path + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        if os.path.exists(path):
            try:
                shutil.copy2(path, path + '.bak')
            except OSError:
                pass
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
