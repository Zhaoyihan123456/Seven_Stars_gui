import gymnasium as gym
import pygame
from gymnasium.envs.toy_text.frozen_lake import generate_random_map
from seven_stars import ui

# === 游戏配置 ===
USE_SLIPPERY = True

def run_frozen_game(MAP_SIZE, p = 0.8):
    # 生成随机地图
    random_map = generate_random_map(size=MAP_SIZE, p = p) # p是安全冰面的比例
    
    # 初始化环境
    # desc: 传入自定义地图
    # render_mode="human": 开启图形界面
    env = gym.make(
        "FrozenLake-v1", 
        desc=random_map,
        is_slippery=USE_SLIPPERY, 
        render_mode="human"
    )
    
    observation, info = env.reset()
    
    running = True
    game_over = False
    success = False
    
    # 因为 FrozenLake 是回合制，不需要时钟控制 FPS，依靠事件等待
    ui.print("目标: 避开冰窟窿 (H)，拿到礼物 (G)")
    ui.print("控制: ↑ ↓ ← → 方向键")

    if USE_SLIPPERY:
        ui.print("警告: 当前为【湿滑模式】，移动方向有随机性！会等可能的向你选择的方向或你选择方向的两侧移动")
        ui.print('例如你选择上，会等可能的向上，左，右移动')
    else:
        ui.print("当前为【稳定模式】，按哪走哪。")

    while running:
        # --- 事件监听 ---
        # 这是一个回合制游戏，所以逻辑写在事件循环里
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                
                if not game_over:
                    action = None
                    
                    # 映射方向键到动作
                    # 0: Left, 1: Down, 2: Right, 3: Up
                    if event.key == pygame.K_LEFT:
                        action = 0
                    elif event.key == pygame.K_DOWN:
                        action = 1
                    elif event.key == pygame.K_RIGHT:
                        action = 2
                    elif event.key == pygame.K_UP:
                        action = 3
                    
                    # 如果按下了有效的方向键
                    if action is not None:
                        # 执行动作
                        observation, reward, terminated, truncated, info = env.step(action)
                        
                        # 检查结果
                        if terminated or truncated:
                            game_over = True
                            if reward == 1:
                                success = True
                                ui.print("恭喜！拿到了礼物！")
                                pygame.display.set_caption("胜利! 🎉")
                            else:
                                success = False
                                ui.print("掉进冰窟窿了...")
                                pygame.display.set_caption("失败! 💀 ")
                            running = False
                        else:
                            pygame.display.set_caption("小心脚下...")

    env.close()
    pygame.quit()
    return success

if __name__ == "__main__":
    success = run_frozen_game(6, 0.9)
    print(success)