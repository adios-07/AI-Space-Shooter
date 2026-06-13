import torch
import numpy as np
import math
import gymnasium as gym
from game_file import SpaceShooterEnv
from NN import SpaceShooterNN

net = SpaceShooterNN()
net.load_state_dict(torch.load('space_shooter_weights.pth', weights_only=True))
net.eval()

env = SpaceShooterEnv()
scores = []
NUM_EPISODES = 100

for episode in range(NUM_EPISODES):
    obs, _ = env.reset()
    done = False
    
    while not done:
        obs_tensor = torch.tensor(obs, dtype=torch.float32)
        with torch.no_grad():
            action = torch.argmax(net(obs_tensor)).item()

        obs, reward, done, _, _ = env.step(action)
    
    scores.append(env.score)
    print(f"Episode {episode+1:03d} | Kills: {env.score}")

print(f"Mean Kills: {np.mean(scores):.1f}")
print(f"Max Kills:  {np.max(scores)}")
print(f"Min Kills:  {np.min(scores)}")
print(f"Hit 100:    {sum(s >= 100 for s in scores)}/{NUM_EPISODES} episodes")