import gymnasium as gym
import pygame
import numpy as np
from seven_stars import ui

def run_game(Fps = 35):
    # 初始化环境
    env = gym.make("LunarLander-v3", render_mode="human")
    
    # 第一次重置
    observation, info = env.reset()
    
    running = True
    game_active = False # <--- 新增变量：控制游戏是否正在进行
    game_over = False
    total_reward = 0
    
    clock = pygame.time.Clock()
    fps = Fps

    ui.print("控制说明:")
    ui.print("↓ (下箭头): 主引擎 (向上推力)")
    ui.print("← (左箭头):喷射左侧引擎 (实际上是向右移动)")
    ui.print("→ (右箭头):喷射右侧引擎 (实际上是向左移动)")
    ui.print("目标：成功着陆，但只有两个支架可以接触陆地机身不能")
    ui.print("当前状态: 等待开始 (按任意键开始)")

    while running:
        action = 0 # 默认不操作
        
        # --- 1. 事件处理 ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.KEYDOWN:
                # 如果按了 ESC，随时退出
                if event.key == pygame.K_ESCAPE:
                    running = False          

                # 如果游戏还没开始（且不是R或ESC），按任意键开始
                elif not game_active:
                    game_active = True
                    ui.print(">>> 引擎启动！游戏开始 <<<")

        # --- 2. 游戏逻辑 ---
        if not game_active:
            # A. 等待状态
            # 即使暂停，我们也要刷新画面，防止窗口卡死
            # 在标题栏提示用户
            pygame.display.set_caption(f"LunarLander | 准备就绪: 按任意键开始 | 上一次得分: {total_reward:.2f}")
            # 重要：手动调用 render 确保画面显示飞船悬停的样子
            env.render() 
        
        else:
            # B. 游戏进行状态
            if not game_over:
                # 获取键盘输入控制
                keys = pygame.key.get_pressed()
                
                if keys[pygame.K_DOWN]:
                    action = 2
                elif keys[pygame.K_LEFT]:
                    action = 3 
                elif keys[pygame.K_RIGHT]:
                    action = 1

                # 物理推演
                observation, reward, terminated, truncated, info = env.step(action)
                total_reward += reward
                
                pygame.display.set_caption(f"LunarLander | 分数: {total_reward:.2f} ")

                if terminated or truncated:
                    game_over = True
                    result = "成功着陆! 🎉" if reward > 0 and not truncated else "坠毁! 💥"
                    pygame.display.set_caption(f"GAME OVER - {result} | Final: {total_reward:.2f} | Press 'R'")
                    ui.print(f"结束. 分数: {total_reward:.2f}")
                    running = False
            else:
                # 游戏结束了，但还没有按 R
                # 保持渲染，显示残骸
                env.render()

        clock.tick(fps)

    env.close()
    pygame.quit()
    if total_reward >= 200:
        return True 
    return False

if __name__ == "__main__":
    print(run_game())