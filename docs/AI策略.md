# AI 策略

> 源码根目录：`src/seven_stars/`。当前实现见 `policy.py`，旧版备份见 `policy_legacy.py`。

## 统一接口

所有策略函数对外使用同一签名：

```python
policy(s1, s2, a2, P, f1, f2, enemy_actions=None) -> (action_id, text)
```

- `s1`：AI 当前的气；
- `s2`：玩家当前的气；
- `a2`：玩家上一回合的招式 id；
- `P`：变手概率；
- `f1` / `f2`：AI / 玩家当前印记；
- `enemy_actions`：玩家当前出战招式的 id 集合，可选。

`enemy_actions` 由 `Level.fight` 从 `Player.equipped_actions` 读取，经 `agent_with_fixed_policy.take_action` 传给策略。直接调用策略不传该参数时，行为与原版一致。

## 出战招式适配

策略包装层会在原策略决定动作后，根据玩家当前装备再调整一次：

1. **避开明显会被击败的动作**
   - 用 `action_info` 的 `envy` 判断硬防/羊角刺的克制关系；
   - 小防会被魔火（15）直接击穿；
   - 硬防会被三昧真火（16）直接击穿；
   - 能量招（七星等）会被可支付的攻击击败；
   - 攻击伤害低于玩家装备的可支付攻击时，也可能被直接击败。
2. **利用玩家硬防**
   - 如果 AI 原本准备出七星/小防，而玩家装备了三角、羊角或陶碗，优先从 AI 自己的攻击池里选择能击破该硬防的招式。
3. **惩罚缺少小防**
   - 如果玩家没有装备小防，AI 原本准备出七星/小防时改成攻击。
4. 被调整时会追加提示：`AI根据你的出战招式，将X调整为Y`。

攻击池由 `POLICY_ATTACK_POOLS` 定义；不同策略只会使用自己主题内的攻击招式。每个候选还会检查当前气是否足够、印记是否满足 `base` 要求。

## 规范化内容

- 删除文件末尾重复的 `action_ids`（统一使用 `basic_information.action_ids`）；
- 抽取 `MAX_QI` / `MAX_HARM` / `MAX_ACTION_*` 常量；
- 统一变手提示文本，`change()` 改为内部 `_change_action()`；
- 修复 `policy_sky_horse` 面对剁（0.2 费）会算出非法招式 `2.2` 的问题；
- 增加 `policy_knife` 作为 `policy_kinfe` 的正确拼写别名；
- 策略统一由 `@_policy_rule` 装饰，集中处理玩家出战招式适配。

## 新增策略

1. 在 `policy.py` 写一个实现函数，返回 `(action_id, text)`；
2. 在 `POLICY_ATTACK_POOLS` 里加上函数名和该策略可用的攻击招式；
3. 给函数加 `@_policy_rule`；
4. 若它是新系列的拼写别名，保留旧名字并添加新别名；
5. 运行：

```powershell
python tests/test_policy.py
```

## 旧版备份

原始 `policy.py` 已复制为：

```text
src/seven_stars/policy_legacy.py
```

该文件不参与运行，仅用于对比或回滚。
