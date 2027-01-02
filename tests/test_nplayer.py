# -*- coding: utf-8 -*-
"""n 人共享对战环境回归（无需 pytest）。

运行：python tests/test_nplayer.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from seven_stars.NPlayerEnv import (
    OUTCOME_NO_EDGE_CONTINUE,
    OUTCOME_NORMAL_GRAND_WINNER,
    OUTCOME_NORMAL_NEXT_SMALL_GAME,
    OUTCOME_SELF_DESTRUCT_ALL_RESTART,
    OUTCOME_SELF_DESTRUCT_GRAND_WINNER,
    OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME,
    OUTCOME_STALEMATE_RESTART,
    NPlayerEnv,
    analyze_round_graph,
)


def test_graph_analysis_weak_components_and_partial_qualification():
    analysis = analyze_round_graph([(0, 1), (2, 3), (3, 4)])
    assert not analysis.all_qualified
    assert not analysis.eliminated
    assert len(analysis.components) == 2

    qualified = next(component for component in analysis.components if component.players == (0, 1))
    unqualified = next(component for component in analysis.components if component.players == (2, 3, 4))
    assert qualified.targets == (1,)
    assert qualified.qualifiers == (0,)
    assert qualified.m == 2
    assert unqualified.targets == (3, 4)
    assert unqualified.qualifiers == ()

    both = analyze_round_graph([(0, 1), (2, 3)])
    assert both.all_qualified
    assert both.eliminated == frozenset({1, 3})

    # 0 和 1 都击败 2：只淘汰 2，且仍是一个弱连通分量。
    shared = analyze_round_graph([(0, 2), (1, 2)])
    assert shared.all_qualified
    assert shared.eliminated == frozenset({2})
    assert len(shared.components) == 1
    component = shared.components[0]
    assert component.players == (0, 1, 2)
    assert component.targets == (2,)
    assert component.qualifiers == (0, 1)

    empty = analyze_round_graph([])
    assert not empty.all_qualified
    assert not empty.eliminated


def test_two_components_all_qualified_eliminate_all_targets():
    env = NPlayerEnv(4)
    env.qi[:] = [3, 3, 3, 3]

    # 14 剁铁如泥 击败 11 羊角；25 八门金锁 击败 22 陶碗；
    # 两个攻击招式伤害相同，互不产生边。
    result = env.step({0: 14, 1: 11, 2: 25, 3: 22})

    assert set(result.edges) == {(0, 1), (2, 3)}
    assert result.graph.all_qualified
    assert result.eliminated == frozenset({1, 3})
    assert result.alive == (0, 2)
    assert result.outcome == OUTCOME_NORMAL_NEXT_SMALL_GAME
    assert result.small_game_ended and result.next_small_game
    assert not result.stalemate
    assert env.alive == [0, 2]
    assert env.eliminated == {1, 3}
    assert env.small_game_no == 2
    assert env.round_no == 0
    assert env.winner is None
    assert env.qi == [0, 0, 0, 0]
    assert env.signals == [{}, {}, {}, {}]
    assert result.defense_drains == {}
    assert result.qi_after == {0: 0, 1: 3, 2: 0, 3: 3}


def test_shared_target_does_not_require_beating_everyone_else():
    env = NPlayerEnv(3)
    env.qi[:] = [3, 3, 0]

    result = env.step({0: 14, 1: 25, 2: 0})

    assert set(result.edges) == {(0, 2), (1, 2)}
    assert result.components[0].players == (0, 1, 2)
    assert result.components[0].targets == (2,)
    assert result.components[0].qualifiers == (0, 1)
    assert result.eliminated == frozenset({2})
    assert result.alive == (0, 1)
    assert result.outcome == OUTCOME_NORMAL_NEXT_SMALL_GAME
    assert env.small_game_no == 2
    assert result.qi_after == {0: 0, 1: 0, 2: 1}


def test_unconnected_player_is_not_in_a_component_and_survives():
    env = NPlayerEnv(5)
    env.qi[:] = [3, 3, 3, 3, 3]

    # 0→1、2→3；4 出小防，蓄气足够，不参与任何胜负边。
    result = env.step({0: 14, 1: 11, 2: 25, 3: 22, 4: 1})

    assert set(result.edges) == {(0, 1), (2, 3)}
    assert all(4 not in component.players for component in result.components)
    assert result.eliminated == frozenset({1, 3})
    assert result.alive == (0, 2, 4)
    assert result.outcome == OUTCOME_NORMAL_NEXT_SMALL_GAME
    assert env.alive == [0, 2, 4]


def test_guard_defense_drain_can_create_edge():
    env = NPlayerEnv(2)
    env.qi[:] = [2, 0]

    # 3 六线 吸气 1，1 小防 的气为 0；按“吸成负数”应判 3 击败 1。
    result = env.step({0: 3, 1: 1})

    assert result.edges == ((0, 1),)
    assert result.eliminated == frozenset({1})
    assert result.alive == (0,)
    assert result.grand_winner == 0
    assert result.outcome == OUTCOME_NORMAL_GRAND_WINNER
    assert env.winner == 0


def test_hardguard_qiangxi_drain_can_create_edge():
    env = NPlayerEnv(2)
    env.qi[:] = [7, 2]

    # 21 猛牛青龙斩 强袭 3，22 陶碗 的气为 2；21 不在陶碗 envy 表中。
    result = env.step({0: 21, 1: 22})

    assert result.edges == ((0, 1),)
    assert result.eliminated == frozenset({1})
    assert result.outcome == OUTCOME_NORMAL_GRAND_WINNER
    assert result.grand_winner == 0


def test_no_edge_round_continues_and_applies_global_guard_drain():
    env = NPlayerEnv(3)
    env.qi[:] = [2, 2, 2]

    # 六线（吸气 1）对小防：每个小防只被判定为 1，不会被吸成负数，因此无边。
    result = env.step({0: 3, 1: 1, 2: 1})

    assert result.edges == ()
    assert result.outcome == OUTCOME_NO_EDGE_CONTINUE
    assert not result.stalemate and not result.small_game_ended
    assert result.eliminated == frozenset()
    assert result.self_destructed == frozenset()
    assert result.defense_drains == {1: 1, 2: 1}
    assert result.max_xiqi == 1
    assert result.max_qiangxi == 0
    assert result.qi_after == {0: 0, 1: 1, 2: 1}
    assert env.qi == [0, 1, 1]
    assert env.round_no == 1
    assert env.small_game_no == 1
    assert env.alive == [0, 1, 2]

    # 无边回合可以继续；进入下一回合后图重置，气和印记保留。
    second = env.step({0: 0, 1: 1, 2: 1})
    assert second.edges == ()
    assert second.outcome == OUTCOME_NO_EDGE_CONTINUE
    assert env.round_no == 2
    assert env.small_game_no == 1
    assert env.qi == [1, 1, 1]


def test_no_edge_round_uses_qiangxi_for_hardguard_not_xiqi():
    env = NPlayerEnv(2)
    env.qi[:] = [7, 3]

    # 21 的吸气为 7、强袭为 3；羊角是硬防，只应扣全场最大强袭。
    result = env.step({0: 21, 1: 11})

    assert result.edges == ()
    assert result.outcome == OUTCOME_NO_EDGE_CONTINUE
    assert result.max_xiqi == 7
    assert result.max_qiangxi == 3
    assert result.defense_drains == {1: 3}
    assert env.qi == [0, 0]
    assert env.round_no == 1


def test_graph_with_partial_components_is_stalemate():
    env = NPlayerEnv(3)
    env.qi[:] = [0, 1, 1]

    # 11 羊角 被 13 剁 克制；2 光波 又击败 13 剁。
    # 该分量的 targets 是 {0, 2}，没有任何人能同时击败 0 和 2。
    result = env.step({0: 11, 1: 2, 2: 13})

    assert set(result.edges) == {(2, 0), (1, 2)}
    assert result.components[0].players == (0, 1, 2)
    assert result.components[0].targets == (0, 2)
    assert result.components[0].qualifiers == ()
    assert not result.graph.all_qualified
    assert result.eliminated == frozenset()
    assert result.self_destructed == frozenset()
    assert result.outcome == OUTCOME_STALEMATE_RESTART
    assert result.stalemate and not result.small_game_ended
    assert result.alive == (0, 1, 2)
    assert env.qi == [0, 0, 0]
    assert env.signals == [{}, {}, {}]
    assert env.round_no == 0
    assert env.small_game_no == 1
    assert env.winner is None


def test_partial_self_destruct_starts_next_small_game():
    env = NPlayerEnv(3)
    env.qi[:] = [0, 2, 2]

    result = env.step({0: 2, 1: 1, 2: 1})

    assert result.self_destructed == frozenset({0})
    assert result.eliminated == frozenset({0})
    assert result.edges == ()
    assert result.alive == (1, 2)
    assert result.outcome == OUTCOME_SELF_DESTRUCT_NEXT_SMALL_GAME
    assert result.small_game_ended and result.next_small_game
    assert not result.stalemate
    assert env.alive == [1, 2]
    assert env.eliminated == {0}
    assert env.small_game_no == 2
    assert env.round_no == 0
    assert env.qi == [0, 0, 0]
    assert env.signals == [{}, {}, {}]


def test_self_destruct_leaving_one_player_wins_grand_game():
    env = NPlayerEnv(2)
    env.qi[:] = [0, 0]

    result = env.step({0: 2, 1: 1})

    assert result.self_destructed == frozenset({0})
    assert result.eliminated == frozenset({0})
    assert result.grand_winner == 1
    assert result.alive == (1,)
    assert result.outcome == OUTCOME_SELF_DESTRUCT_GRAND_WINNER
    assert result.small_game_ended and not result.next_small_game
    assert env.winner == 1
    assert env.alive == [1]


def test_all_self_destruct_restarts_same_small_game_without_elimination():
    env = NPlayerEnv(2)
    env.qi[:] = [0, 0]
    env.signals[0] = {99: 1}

    result = env.step({0: 2, 1: 2})

    assert result.self_destructed == frozenset({0, 1})
    assert result.eliminated == frozenset()
    assert result.alive == (0, 1)
    assert result.outcome == OUTCOME_SELF_DESTRUCT_ALL_RESTART
    assert result.stalemate and not result.small_game_ended
    assert not result.next_small_game
    assert env.winner is None
    assert env.alive == [0, 1]
    assert env.eliminated == set()
    assert env.small_game_no == 1
    assert env.round_no == 0
    assert env.qi == [0, 0]
    assert env.signals == [{}, {}]


def test_all_self_destruct_does_not_revive_previous_eliminations():
    env = NPlayerEnv(3)
    env.qi[:] = [3, 3, 0]

    # 第一小局：0、1 都击败 2，2 永久淘汰。
    first = env.step({0: 14, 1: 25, 2: 0})
    assert first.outcome == OUTCOME_NORMAL_NEXT_SMALL_GAME
    assert first.eliminated == frozenset({2})

    # 下一小局中，剩余两人同时自爆：只特殊重开当前小局，不能带回 2。
    second = env.step({0: 2, 1: 2})
    assert second.outcome == OUTCOME_SELF_DESTRUCT_ALL_RESTART
    assert second.eliminated == frozenset()
    assert env.alive == [0, 1]
    assert env.eliminated == {2}
    assert env.small_game_no == 2
    assert env.round_no == 0


def test_base_mark_shortage_causes_self_destruct():
    env = NPlayerEnv(2)
    env.qi[:] = [2, 0]

    # 18 七零八落需要 17 印记 1 个；没有印记时自爆。
    result = env.step({0: 18, 1: 1})

    assert result.self_destructed == frozenset({0})
    assert result.eliminated == frozenset({0})
    assert result.grand_winner == 1
    assert result.outcome == OUTCOME_SELF_DESTRUCT_GRAND_WINNER


def test_normal_graph_with_one_survivor_wins_grand_game():
    env = NPlayerEnv(2)
    env.qi[:] = [3, 3]

    result = env.step({0: 14, 1: 11})

    assert result.edges == ((0, 1),)
    assert result.eliminated == frozenset({1})
    assert result.grand_winner == 0
    assert result.alive == (0,)
    assert result.outcome == OUTCOME_NORMAL_GRAND_WINNER
    assert result.small_game_ended and not result.next_small_game
    assert env.winner == 0


def test_full_grand_game_from_zero_qi():
    env = NPlayerEnv(3)

    # 第一回合三人蓄气，没有边，继续下一回合。
    first = env.step({0: 0, 1: 0, 2: 0})
    assert first.outcome == OUTCOME_NO_EDGE_CONTINUE
    assert env.qi == [1, 1, 1]

    # 两人用光波击败七星，只淘汰 2；0、1 进入下一小局。
    second = env.step({0: 2, 1: 2, 2: 0})
    assert second.outcome == OUTCOME_NORMAL_NEXT_SMALL_GAME
    assert second.eliminated == frozenset({2})
    assert env.alive == [0, 1]
    assert env.small_game_no == 2
    assert env.qi == [0, 0, 0]

    # 下一小局重新蓄气后，0 用光波击败 1，成为最终胜者。
    third = env.step({0: 0, 1: 0})
    assert third.outcome == OUTCOME_NO_EDGE_CONTINUE
    assert env.qi == [1, 1, 0]

    fourth = env.step({0: 2, 1: 0})
    assert fourth.outcome == OUTCOME_NORMAL_GRAND_WINNER
    assert fourth.eliminated == frozenset({1})
    assert fourth.grand_winner == 0
    assert env.winner == 0
    assert env.eliminated == {1, 2}


def test_own_mark_changes_settle_once_per_round():
    env = NPlayerEnv(3)

    # 三人同时出羊角，两两不产生边；每人的羊角印记只增加一次。
    result = env.step({0: 11, 1: 11, 2: 11})

    assert result.edges == ()
    assert result.outcome == OUTCOME_NO_EDGE_CONTINUE
    assert env.signals == [{11: 1}, {11: 1}, {11: 1}]
    assert result.max_xiqi == 0
    assert result.max_qiangxi == 0
    assert result.defense_drains == {0: 0, 1: 0, 2: 0}


def test_actions_mapping_must_cover_current_alive_players():
    env = NPlayerEnv(2)
    for actions in ({0: 1}, {0: 1, 1: 1, 2: 1}, [1], [1, 1, 1]):
        try:
            env.step(actions)
        except ValueError:
            pass
        else:
            raise AssertionError(f'应拒绝非法动作集合: {actions!r}')

    try:
        env.step({0: 999, 1: 1})
    except ValueError:
        pass
    else:
        raise AssertionError('应拒绝不存在的招式')


def test_single_player_is_already_winner():
    env = NPlayerEnv(1)
    assert env.winner == 0
    assert env.alive == [0]
    try:
        env.step({0: 1})
    except RuntimeError:
        pass
    else:
        raise AssertionError('一人大局不应还能出招')


def main():
    tests = [
        test_graph_analysis_weak_components_and_partial_qualification,
        test_two_components_all_qualified_eliminate_all_targets,
        test_shared_target_does_not_require_beating_everyone_else,
        test_unconnected_player_is_not_in_a_component_and_survives,
        test_guard_defense_drain_can_create_edge,
        test_hardguard_qiangxi_drain_can_create_edge,
        test_no_edge_round_continues_and_applies_global_guard_drain,
        test_no_edge_round_uses_qiangxi_for_hardguard_not_xiqi,
        test_graph_with_partial_components_is_stalemate,
        test_partial_self_destruct_starts_next_small_game,
        test_self_destruct_leaving_one_player_wins_grand_game,
        test_all_self_destruct_restarts_same_small_game_without_elimination,
        test_all_self_destruct_does_not_revive_previous_eliminations,
        test_base_mark_shortage_causes_self_destruct,
        test_normal_graph_with_one_survivor_wins_grand_game,
        test_full_grand_game_from_zero_qi,
        test_own_mark_changes_settle_once_per_round,
        test_actions_mapping_must_cover_current_alive_players,
        test_single_player_is_already_winner,
    ]
    for test in tests:
        test()
    print(
        'NPLAYER TESTS OK: '
        '图分析 / 双分量 / 共享目标 / 吸气和强袭判边 / 无边续回合 / 僵局 / '
        '自爆三分支 / 最终胜者 / 印记结算 / 输入校验'
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
