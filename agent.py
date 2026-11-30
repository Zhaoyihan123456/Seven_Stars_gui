import numpy as np
import random
import ui

class Agent:
     def take_action(self):
        raise NotImplementedError


class agent_with_fixed_policy(Agent):
    def __init__(self, policy):
        super().__init__()
        self.policy = policy
    
    def take_action(self, s1, s2, a2, P, f1, f2):
        return self.policy(s1, s2, a2, P, f1, f2)


        
