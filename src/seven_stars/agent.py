class Agent:
     def take_action(self, s1, s2, a2, P, f1, f2, enemy_actions=None):
        raise NotImplementedError


class agent_with_fixed_policy(Agent):
    def __init__(self, policy):
        super().__init__()
        self.policy = policy
    
    def take_action(self, s1, s2, a2, P, f1, f2, enemy_actions=None):
        return self.policy(s1, s2, a2, P, f1, f2, enemy_actions)


        
