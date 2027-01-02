# -*- coding: utf-8 -*-
"""n 人回合制对战环境。

层级关系：

- 回合：所有存活玩家同时各出一个招式，按双人规则两两判定，生成一张有向图。
- 小局：相当于旧版的一次 ``fight``；每回合的图独立，不跨回合累计。
- 大局：由若干小局组成，淘汰者永久退出，直到只剩一名最终胜者。

本模块只处理招式、气、印记、自爆和图结算规则；玩家技能、关卡能力以及
交互界面不在这里实现。

用法示例::

    env = NPlayerEnv(4)
    env.qi[:] = [3, 3, 3, 3]
    result = env.step({0: 14, 1: 11, 2: 25, 3: 22})

``step`` 接受一个 ``{玩家编号: 招式编号}`` 映射，或按 ``env.alive``
顺序排列的招式序列。环境会推进一个小局或一个回合，并返回结算结果。
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from seven_stars.Env import check, get_done
from seven_stars.basic_information import action_info
from seven_stars.utils import add


OUTCOME_NO_EDGE_CONTINUE = 'no_edge_continue'
OUTCOME_STALEMATE_RESTART = 'stalemate_restart'
OUTCOME_NORMAL_NEXT_SMALL_GAME = 'normal_next_small_game'
OUTCOME_NORMAL_GRAND_WINNER = 'normal_grand_winner'
OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME = 'self_destruct_next_small_game'
OUTCOME_SELF_DESTRUCT_GRAND_WINNER = 'self_destruct_grand_winner'
OUTCOME_SELF_DESTRUCT_ALL_RESTART = 'self_destruct_all_restart'


@dataclass(frozen=True)
class GraphComponent:
    """一个弱连通分量及其本轮可判定淘汰的玩家。"""

    players: tuple[int, ...]
    targets: tuple[int, ...]
    qualifiers: tuple[int, ...]

    @property
    def m(self) -> int:
        return len(self.players)


@dataclass(frozen=True)
class GraphAnalysis:
    """一张回合有向图的连通分量分析结果。"""

    components: tuple[GraphComponent, ...]
    all_qualified: bool

    @property
    def eliminated(self) -> frozenset[int]:
        if not self.all_qualified:
            return frozenset()
        eliminated: set[int] = set()
        for component in self.components:
            eliminated.update(component.targets)
        return frozenset(eliminated)


def analyze_round_graph(edges: Iterable[tuple[int, int]]) -> GraphAnalysis:
    """按弱连通分量分析一回合的图。

    每个分量取所有有入边的玩家作为 ``targets``。如果分量中存在一个玩家
    对所有 targets 都有出边，该玩家就是该分量的合格击杀者。
    """

    edge_set: set[tuple[int, int]] = set()
    for edge in edges:
        try:
            source, target = edge
        except (TypeError, ValueError) as exc:
            raise ValueError(f'非法的有向边: {edge!r}') from exc
        if source == target:
            raise ValueError(f'不允许自环: {edge!r}')
        edge_set.add((source, target))

    vertices = sorted({vertex for edge in edge_set for vertex in edge})
    neighbours: dict[int, set[int]] = {vertex: set() for vertex in vertices}
    outgoing: dict[int, set[int]] = {vertex: set() for vertex in vertices}
    incoming: dict[int, set[int]] = {vertex: set() for vertex in vertices}
    for source, target in edge_set:
        neighbours[source].add(target)
        neighbours[target].add(source)
        outgoing[source].add(target)
        incoming[target].add(source)

    seen: set[int] = set()
    components: list[GraphComponent] = []
    for start in vertices:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        players: list[int] = []
        while stack:
            player = stack.pop()
            players.append(player)
            for neighbour in neighbours[player]:
                if neighbour not in seen:
                    seen.add(neighbour)
                    stack.append(neighbour)
        players.sort()
        targets = tuple(sorted(player for player in players if incoming[player]))
        qualifiers = tuple(
            sorted(
                player
                for player in players
                if targets and all(target in outgoing[player] for target in targets)
            )
        )
        components.append(
            GraphComponent(
                players=tuple(players),
                targets=targets,
                qualifiers=qualifiers,
            )
        )

    components.sort(key=lambda component: component.players[0])
    all_qualified = bool(components) and all(
        component.qualifiers for component in components
    )
    return GraphAnalysis(components=tuple(components), all_qualified=all_qualified)


@dataclass(frozen=True)
class NPlayerRoundResult:
    """一次 ``NPlayerEnv.step`` 的完整结算结果。

    ``round_index`` 和 ``small_game_index`` 是本回合/本小局的编号。
    ``max_xiqi``、``max_qiangxi`` 是本回合全场最大值；实际防御扣除只发生在
    没有边的回合，记录在 ``defense_drains`` 中。
    ``qi_after`` 是本回合结算完成、状态清空之前各玩家的气，供界面展示该回合
    结果使用。
    """

    round_index: int
    small_game_index: int
    actions: dict[int, int]
    edges: tuple[tuple[int, int], ...]
    graph: GraphAnalysis
    self_destructed: frozenset[int]
    eliminated: frozenset[int]
    outcome: str
    stalemate: bool
    small_game_ended: bool
    next_small_game: bool
    grand_winner: int | None
    alive: tuple[int, ...]
    defense_drains: dict[int, int | float]
    max_xiqi: int | float
    max_qiangxi: int | float
    qi_after: dict[int, int | float]

    @property
    def components(self) -> tuple[GraphComponent, ...]:
        return self.graph.components


def _normalize_qi(qi: int | float) -> int | float:
    qi = round(qi, 2)
    if qi == int(qi):
        return int(qi)
    return qi


def _defense_drain(defender_action: int, attacker_action: int) -> int:
    defender_type = action_info[defender_action]['type']
    if defender_type == 'guard':
        return action_info[attacker_action].get('xiqi', 0)
    if defender_type == 'hardguard':
        return action_info[attacker_action].get('qiangxi', 0)
    return 0


class NPlayerEnv:
    """n 人共享对局状态的环境，负责小局、回合和大局推进。

    环境状态字段：

    - ``qi``：各玩家的气，按玩家编号索引。
    - ``signals``：各玩家的印记、招式层数等信号，按玩家编号索引。
    - ``alive``：当前仍在场上的玩家编号（升序）。
    - ``eliminated``：已经永久淘汰的玩家编号。
    - ``winner``：最终胜者；尚未决出时为 ``None``。
    - ``round_no``：当前小局已完成的回合数；小局重开或进入下一小局时归零。
    - ``small_game_no``：当前小局编号，从 1 开始。
    - ``last_result``：最近一次 ``step`` 的返回结果。
    """

    def __init__(self, n: int):
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError('n 必须是正整数')
        self.n = n
        self.qi: list[int | float] = []
        self.signals: list[dict[int, int]] = []
        self.alive: list[int] = []
        self.eliminated: set[int] = set()
        self.winner: int | None = None
        self.small_game_no = 1
        self.round_no = 0
        self.last_result: NPlayerRoundResult | None = None
        self.reset()

    @property
    def is_over(self) -> bool:
        return self.winner is not None

    def reset(self) -> 'NPlayerEnv':
        """开始一局新的大局。"""

        self.qi = [0] * self.n
        self.signals = [{} for _ in range(self.n)]
        self.alive = list(range(self.n))
        self.eliminated = set()
        self.winner = 0 if self.n == 1 else None
        self.small_game_no = 1
        self.round_no = 0
        self.last_result = None
        return self

    def _normalize_actions(
        self, actions: Mapping[int, int] | Sequence[int]
    ) -> dict[int, int]:
        if isinstance(actions, Mapping):
            if set(actions) != set(self.alive):
                missing = sorted(set(self.alive) - set(actions))
                extra = sorted(set(actions) - set(self.alive))
                raise ValueError(
                    f'动作必须恰好覆盖当前存活玩家；缺少 {missing}，多出 {extra}'
                )
            action_map = dict(actions)
        elif isinstance(actions, Sequence) and not isinstance(
            actions, (str, bytes, bytearray)
        ):
            if len(actions) != len(self.alive):
                raise ValueError(
                    f'动作序列长度应为 {len(self.alive)}，实际为 {len(actions)}'
                )
            action_map = dict(zip(self.alive, actions))
        else:
            raise TypeError('actions 必须是 {玩家: 招式} 映射或招式序列')

        for player, action in action_map.items():
            if isinstance(action, bool) or not isinstance(action, int):
                raise TypeError(f'玩家 {player} 的招式编号不是整数: {action!r}')
            if action != -1 and not (0 <= action < len(action_info)):
                raise ValueError(f'玩家 {player} 使用了不存在的招式: {action}')
        return action_map

    def _settle_own_action(self, player: int, action: int) -> bool:
        """结算单个玩家的成本与自身印记变化；自爆时返回 True。"""

        info = action_info[action]
        self.qi[player] -= info['cost']
        failed, _ = check(action, self.qi[player], self.signals[player])
        if failed:
            return True

        if 'skill' in info:
            add(self.signals[player], info['skill'], 1)
        if 'T' in info:
            add(self.signals[player], action, 1)
            self.signals[player][action] %= info['T']
        if 'base' in info:
            for need, num in info['base'].items():
                self.signals[player][need] -= num
        self.qi[player] = _normalize_qi(self.qi[player])
        return False

    def _pair_edge(
        self, first: int, second: int, actions: Mapping[int, int]
    ) -> tuple[int, int] | None:
        first_action = actions[first]
        second_action = actions[second]

        # 防御的吸气/强袭要等整张图生成后才实际扣除，这里只在判定边时
        # 使用“扣除后是否会变负”的临时结果，不修改真实状态。
        first_qi = self.qi[first] - _defense_drain(first_action, second_action)
        second_qi = self.qi[second] - _defense_drain(second_action, first_action)

        first_done, _ = get_done(
            first_action,
            second_action,
            first_qi,
            second_qi,
            self.signals[first],
            self.signals[second],
        )
        second_done, _ = get_done(
            second_action,
            first_action,
            second_qi,
            first_qi,
            self.signals[second],
            self.signals[first],
        )

        if first_done and second_done:
            raise RuntimeError(
                f'玩家 {first} 与 {second} 在同一对局中同时被击败，'
                '违反两人对局不会产生双向边的规则'
            )
        if first_done:
            return second, first
        if second_done:
            return first, second
        return None

    def _clear_states(self) -> None:
        for player in range(self.n):
            self.qi[player] = 0
            self.signals[player] = {}

    def _make_result(
        self,
        *,
        round_index: int,
        small_game_index: int,
        actions: Mapping[int, int],
        edges: Iterable[tuple[int, int]],
        graph: GraphAnalysis,
        self_destructed: set[int],
        eliminated: set[int],
        outcome: str,
        qi_after: Mapping[int, int | float],
        defense_drains: Mapping[int, int | float] | None = None,
        max_xiqi: int | float = 0,
        max_qiangxi: int | float = 0,
    ) -> NPlayerRoundResult:
        result = NPlayerRoundResult(
            round_index=round_index,
            small_game_index=small_game_index,
            actions=dict(actions),
            edges=tuple(edges),
            graph=graph,
            self_destructed=frozenset(self_destructed),
            eliminated=frozenset(eliminated),
            outcome=outcome,
            stalemate=outcome
            in {
                OUTCOME_STALEMATE_RESTART,
                OUTCOME_SELF_DESTRUCT_ALL_RESTART,
            },
            small_game_ended=outcome
            in {
                OUTCOME_NORMAL_NEXT_SMALL_GAME,
                OUTCOME_NORMAL_GRAND_WINNER,
                OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME,
                OUTCOME_SELF_DESTRUCT_GRAND_WINNER,
            },
            next_small_game=outcome
            in {
                OUTCOME_NORMAL_NEXT_SMALL_GAME,
                OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME,
            },
            grand_winner=self.winner,
            alive=tuple(self.alive),
            defense_drains=dict(defense_drains or {}),
            max_xiqi=max_xiqi,
            max_qiangxi=max_qiangxi,
            qi_after=dict(qi_after),
        )
        self.last_result = result
        return result

    def step(
        self, actions: Mapping[int, int] | Sequence[int]
    ) -> NPlayerRoundResult:
        """结算一个回合。

        返回值始终是 ``NPlayerRoundResult``。调用方可用 ``outcome`` 判断
        本回合是继续、僵局、进入下一小局还是决出最终胜者。
        """

        if self.is_over:
            raise RuntimeError('大局已经结束，不能再出招')

        action_map = self._normalize_actions(actions)
        round_index = self.round_no + 1
        small_game_index = self.small_game_no
        players_before = tuple(self.alive)

        self_destructed: set[int] = set()
        for player in players_before:
            if self._settle_own_action(player, action_map[player]):
                self_destructed.add(player)

        empty_graph = GraphAnalysis(components=(), all_qualified=False)

        # 自爆是独立分支：丢弃本回合所有其他边，不进行图结算。
        if self_destructed:
            qi_after = {player: self.qi[player] for player in range(self.n)}
            survivors = [
                player
                for player in players_before
                if player not in self_destructed
            ]
            eliminated: set[int] = set()
            if len(self_destructed) == len(players_before):
                # 所有剩余玩家同时自爆：特殊处理为僵局，不淘汰任何人。
                self._clear_states()
                self.round_no = 0
                outcome = OUTCOME_SELF_DESTRUCT_ALL_RESTART
            elif len(survivors) == 1:
                eliminated = set(self_destructed)
                self.eliminated.update(eliminated)
                self.alive = survivors
                self.winner = survivors[0]
                self._clear_states()
                self.round_no = 0
                outcome = OUTCOME_SELF_DESTRUCT_GRAND_WINNER
            else:
                eliminated = set(self_destructed)
                self.eliminated.update(eliminated)
                self.alive = survivors
                self.small_game_no += 1
                self._clear_states()
                self.round_no = 0
                outcome = OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME

            return self._make_result(
                round_index=round_index,
                small_game_index=small_game_index,
                actions=action_map,
                edges=(),
                graph=empty_graph,
                self_destructed=self_destructed,
                eliminated=eliminated,
                outcome=outcome,
                qi_after=qi_after,
            )

        edges: list[tuple[int, int]] = []
        for index, first in enumerate(players_before):
            for second in players_before[index + 1 :]:
                edge = self._pair_edge(first, second, action_map)
                if edge is not None:
                    edges.append(edge)

        max_xiqi = max(
            action_info[action].get('xiqi', 0)
            for action in action_map.values()
        )
        max_qiangxi = max(
            action_info[action].get('qiangxi', 0)
            for action in action_map.values()
        )
        graph = analyze_round_graph(edges)

        if not edges:
            # 没有边：不出淘汰/僵局，进入下一回合并保留状态。
            defense_drains: dict[int, int | float] = {}
            for player in players_before:
                kind = action_info[action_map[player]]['type']
                if kind == 'guard':
                    amount = max_xiqi
                elif kind == 'hardguard':
                    amount = max_qiangxi
                else:
                    continue
                self.qi[player] = _normalize_qi(self.qi[player] - amount)
                defense_drains[player] = amount
                if self.qi[player] < 0:
                    raise RuntimeError(
                        f'玩家 {player} 在无边的回合被防御扣除后气变成负数，'
                        '与规则约定不符'
                    )
            self.round_no = round_index
            qi_after = {player: self.qi[player] for player in range(self.n)}
            return self._make_result(
                round_index=round_index,
                small_game_index=small_game_index,
                actions=action_map,
                edges=(),
                graph=graph,
                self_destructed=set(),
                eliminated=set(),
                outcome=OUTCOME_NO_EDGE_CONTINUE,
                qi_after=qi_after,
                defense_drains=defense_drains,
                max_xiqi=max_xiqi,
                max_qiangxi=max_qiangxi,
            )

        if not graph.all_qualified:
            # 有边但没有让所有分量同时满足条件：整回合僵局，不淘汰。
            qi_after = {player: self.qi[player] for player in range(self.n)}
            self._clear_states()
            self.round_no = 0
            return self._make_result(
                round_index=round_index,
                small_game_index=small_game_index,
                actions=action_map,
                edges=edges,
                graph=graph,
                self_destructed=set(),
                eliminated=set(),
                outcome=OUTCOME_STALEMATE_RESTART,
                qi_after=qi_after,
                max_xiqi=max_xiqi,
                max_qiangxi=max_qiangxi,
            )

        eliminated = set(graph.eliminated)
        self.eliminated.update(eliminated)
        self.alive = [player for player in players_before if player not in eliminated]
        qi_after = {player: self.qi[player] for player in range(self.n)}
        self._clear_states()
        self.round_no = 0
        if not self.alive:
            raise RuntimeError('正常图结算淘汰了所有玩家，这是规则不允许的情况')
        if len(self.alive) == 1:
            self.winner = self.alive[0]
            outcome = OUTCOME_NORMAL_GRAND_WINNER
        else:
            self.small_game_no += 1
            outcome = OUTCOME_NORMAL_NEXT_SMALL_GAME

        return self._make_result(
            round_index=round_index,
            small_game_index=small_game_index,
            actions=action_map,
            edges=edges,
            graph=graph,
            self_destructed=set(),
            eliminated=eliminated,
            outcome=outcome,
            qi_after=qi_after,
            max_xiqi=max_xiqi,
            max_qiangxi=max_qiangxi,
        )
