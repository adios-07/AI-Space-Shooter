import torch
import numpy as np
import math
import gymnasium as gym
from game_file import SpaceShooterEnv
from NN import SpaceShooterNN


GENERATIONS = 500
POPULATION_SIZE = 350
RANK = 10
SIGMA = 0.05
LEARNING_RATE = 0.05
MAX_STEPS = 500

env = gym.vector.SyncVectorEnv([lambda: SpaceShooterEnv() for _ in range(POPULATION_SIZE)])

master_brain = SpaceShooterNN()
master_dict = master_brain.state_dict()

for gen in range(GENERATIONS):
    batch_perturbations = {}

    for name, param in master_dict.items():
        if len(param.shape) == 2:
            m, n = param.shape
            A = torch.randn(POPULATION_SIZE, m, RANK)
            B = torch.randn(POPULATION_SIZE, n, RANK)
            E = torch.bmm(A, B.transpose(1, 2)) * (SIGMA / math.sqrt(RANK))
            batch_perturbations[name] = E
        else:
            E = torch.randn(POPULATION_SIZE, param.shape[0]) * SIGMA
            batch_perturbations[name] = E

    # --- PRECOMPUTE PLUS EPSILON CLONE WEIGHTS ---
    w0_plus = (master_dict['network.0.weight'] + batch_perturbations['network.0.weight']).transpose(1, 2)
    b0_plus = master_dict['network.0.bias'] + batch_perturbations['network.0.bias']
    
    w2_plus = (master_dict['network.2.weight'] + batch_perturbations['network.2.weight']).transpose(1, 2)
    b2_plus = master_dict['network.2.bias'] + batch_perturbations['network.2.bias']
    
    w4_plus = (master_dict['network.4.weight'] + batch_perturbations['network.4.weight']).transpose(1, 2)
    b4_plus = master_dict['network.4.bias'] + batch_perturbations['network.4.bias']

    w_before = master_dict['network.0.weight'].clone()

    # --- EVALUATION PHASE PLUS ---
    obs, _ = env.reset()
    total_rewards = np.zeros(POPULATION_SIZE)
    dones = np.zeros(POPULATION_SIZE, dtype=bool)

    max_kills_plus = np.zeros(POPULATION_SIZE)

    for step in range(MAX_STEPS):
        if dones.all():
            break

        with torch.no_grad():
            # Add a batch dimension: (1000, 17) -> (1000, 1, 17)
            x = torch.tensor(obs, dtype=torch.float32).unsqueeze(1)
            
            # Custom Vectorized Forward Pass
            x = torch.relu(torch.bmm(x, w0_plus) + b0_plus.unsqueeze(1))
            x = torch.relu(torch.bmm(x, w2_plus) + b2_plus.unsqueeze(1))
            x = torch.bmm(x, w4_plus) + b4_plus.unsqueeze(1)
            
            # Get max action indices: (1000, 1, 6) -> (1000,)
            actions = torch.argmax(x.squeeze(1), dim=1).numpy()

        # Step all 1000 environments at once
        obs, rewards, terminated, truncated, _ = env.step(actions)

        current_kills = np.array(env.get_attr('score'))
        max_kills_plus = np.maximum(max_kills_plus, current_kills)

        # Accumulate rewards only for clones that are still playing
        total_rewards += rewards * (~dones)
        dones = dones | terminated | truncated
    
    rewards_plus = total_rewards.copy()

    # --- PRECOMPUTE MINUS EPSILON CLONE WEIGHTS ---
    w0_minus = (master_dict['network.0.weight'] - batch_perturbations['network.0.weight']).transpose(1, 2)
    b0_minus = master_dict['network.0.bias'] - batch_perturbations['network.0.bias']
    
    w2_minus = (master_dict['network.2.weight'] - batch_perturbations['network.2.weight']).transpose(1, 2)
    b2_minus = master_dict['network.2.bias'] - batch_perturbations['network.2.bias']
    
    w4_minus = (master_dict['network.4.weight'] - batch_perturbations['network.4.weight']).transpose(1, 2)
    b4_minus = master_dict['network.4.bias'] - batch_perturbations['network.4.bias']


    # --- EVALUATION PHASE MINUS ---
    obs, _ = env.reset()
    total_rewards = np.zeros(POPULATION_SIZE)
    dones = np.zeros(POPULATION_SIZE, dtype=bool)

    for step in range(MAX_STEPS):
        if dones.all():
            break

        with torch.no_grad():
            # Add a batch dimension: (1000, 17) -> (1000, 1, 17)
            x = torch.tensor(obs, dtype=torch.float32).unsqueeze(1)
            
            # Custom Vectorized Forward Pass
            x = torch.relu(torch.bmm(x, w0_minus) + b0_minus.unsqueeze(1))
            x = torch.relu(torch.bmm(x, w2_minus) + b2_minus.unsqueeze(1))
            x = torch.bmm(x, w4_minus) + b4_minus.unsqueeze(1)
            
            # Get max action indices: (1000, 1, 6) -> (1000,)
            actions = torch.argmax(x.squeeze(1), dim=1).numpy()

        # Step all 1000 environments at once
        obs, rewards, terminated, truncated, _ = env.step(actions)

        # Accumulate rewards only for clones that are still playing
        total_rewards += rewards * (~dones)
        dones = dones | terminated | truncated
    
    rewards_minus = total_rewards.copy()

    # --- ADVANTAGE NORMALIZATION ---
    advantage = torch.tensor(rewards_plus - rewards_minus, dtype=torch.float32)
    advantage = (advantage - advantage.mean()) / (advantage.std() + 1e-8)

    # --- UPDATE PHASE ---
    for name, param in master_dict.items():
        E_batch = batch_perturbations[name]

        if len(param.shape) == 2:
            update = torch.sum(E_batch * advantage.view(-1, 1, 1), dim=0)
        else:
            update = torch.sum(E_batch * advantage.view(-1, 1), dim=0)

        # Apply update (averaged across population)
        master_dict[name] += LEARNING_RATE * (update / POPULATION_SIZE)

    master_brain.load_state_dict(master_dict)

    # --- SCORES & DELTA PRINTING (MOVED TO BOTTOM) ---
    delta = (master_dict['network.0.weight'] - w_before).abs().mean()
    print(f"Gen {gen:03d} | Mean Kills: {np.mean(max_kills_plus):.1f} | Max Kills: {np.max(max_kills_plus):.1f} | Delta: {delta:.6f}")

# Save the trained Master Brain
torch.save(master_brain.state_dict(), "space_shooter_weights.pth")
print("Training complete. Weights saved.")