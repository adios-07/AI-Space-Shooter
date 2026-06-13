import gymnasium as gym
import numpy as np
import random as rnd

class SpaceShooterEnv(gym.Env):

    def __init__(self):
        self.action_space = gym.spaces.Discrete(6)

        # self.observation_space = gym.spaces.Box(
        #     low = np.array([0, 0,0 , 0,0 , 0,0 , 0,0 , 0,0 , 0 , 0,0 , 0,0 , 0,0]),
        #     high = np.array([117, 120,51 , 120,51, 120,51 , 120,51, 120,51, 1 ,  122,53 , 122,53 , 122,53]),
        #     dtype = np.float32
        # )\

        self.observation_space = gym.spaces.Box(
            low = np.zeros(6, dtype=np.float32),
            high = np.ones(6, dtype=np.float32)
        )
    
    def _spawn_enemy(self):
        for e in self.enemies:
            if not e['active']:
                e['x'] = rnd.randint(0, 120)
                e['y'] = 10
                e['active'] = True
                return
            
    def _fire_bullet(self):
        for b in self.bullets:
            if not b['active']:
                b['x'] = self.player_x + 5
                b['y'] = 53
                b['active'] = True
                return
    
    def reset(self, *, seed = None, options = None):
        super().reset(seed=seed)
        self.player_x = 58
        self.score = 0
        self.spawn_timer = 0
        self.frame_count = 0
        self.game_over = False
        
        self.last_movement = 0
        self.last_min_dist = None

        self.enemies = [{'x': 0, 'y': 0, 'active': False} for _ in range(5)]
        self.bullets = [{'x': 0, 'y': 0, 'active': False} for _ in range(3)]
        self.bullet_flag = 1
        self._spawn_enemy()

        obs = [self.player_x / 117.0]

        active_enemies = [e for e in self.enemies if e['active']]
        if active_enemies:
            closest_enemy = max(active_enemies, key=lambda  e: e['y'])
            obs.append(closest_enemy['x'] / 120.0)
            obs.append(closest_enemy['y'] / 51.0)
        else:
            obs.append(0.0)
            obs.append(0.0)
        # for e in self.enemies:
        #     obs.append(e['x'] / 120.0)
        #     obs.append(e['y'] / 51.0)
        #     obs.append((self.player_x - e['x']) / 117.0)

        for b in self.bullets:
            if not b['active']:
                self.bullet_flag = True
                break
            else:
                self.bullet_flag = False
        
        obs.append(float(self.bullet_flag))

        active_bullets = [b for b in self.bullets if b['active']]
        if active_bullets:
            closest_bullet = min(active_bullets, key=lambda b: b['y'])
            obs.append(closest_bullet['x'] / 122.0)
            obs.append(closest_bullet['y'] / 53.0)
        else:
            obs.append(0.0)
            obs.append(0.0)
        
        # for b in self.bullets:
        #     obs.append(b['x'] / 122.0)
        #     obs.append(b['y'] / 53.0)
        

        return np.array(obs, dtype=np.float32), {}
        


    def step(self, action):
        # Define reward and iterate frame count
        reward = 0
        self.frame_count += 1
        reward += 1

        # Action Decoded
        movement = [-1, 0, 1, -1, 0, 1][action]
        fire = [0, 0, 0, 1, 1, 1][action]

        # Do Player Movement
        self.player_x += movement * 2
        self.player_x = np.clip(self.player_x, 0, 117)

        # if movement != 0 and movement == -self.last_movement:
        #     reward -= 2
        
        self.last_movement = movement

        # Check for Bullet Fire
        if fire == 1:
            self._fire_bullet()

        # Spawn Enemy
        self.spawn_timer += 1
        if(self.spawn_timer > 55):
            self._spawn_enemy()
            self.spawn_timer = 0

        # Move Bullet
        for b in self.bullets:
            if b['active']:
                b['y'] -= 4
                if b['y'] < 10:
                    b['active'] = False
                    # reward -= 10
        
        # Move Enemies and Check Game Over
        for e in self.enemies:
            if e['active']:
                # reward -= (e['y'] - 10) ** 2 * 0.01
                if self.frame_count % 2 == 0:
                    e['y'] += 1
                if e['y'] + 4 >= 55:
                    self.game_over = True
                    break
        
        # Check Bullet - Enemy Collision
        for b in self.bullets:
            if not b['active']: continue
            for e in self.enemies:
                if not e['active']: continue

                if (b['x'] >= e['x'] and
                    b['x'] <= e['x'] + 8 and
                    b['y'] >= e['y'] and
                    b['y'] <= e['y'] + 4):
                    b['active'] = False
                    e['active'] = False

                    self.score += 1
                    reward += 250
                    break

        active_enemy_distances = [abs(self.player_x - e['x']) for e in self.enemies if e['active']]

        if len(active_enemy_distances) > 0:
            current_min_dist = min(active_enemy_distances)

            if self.last_min_dist is not None:
                if current_min_dist < self.last_min_dist:
                    reward += 0.2
                elif current_min_dist > self.last_min_dist:
                    reward -= 0.2
            
            self.last_min_dist = current_min_dist
        else:
            self.last_min_dist = None
        
        # Check for Bullet - Flag
        for b in self.bullets:
            if not b['active']:
                self.bullet_flag = True
                break
            else:
                self.bullet_flag = False

        obs = [self.player_x / 117.0]

        active_enemies = [e for e in self.enemies if e['active']]
        if active_enemies:
            closest_enemy = max(active_enemies, key=lambda  e: e['y'])
            obs.append(closest_enemy['x'] / 120.0)
            obs.append(closest_enemy['y'] / 51.0)
        else:
            obs.append(0.0)
            obs.append(0.0)
        # for e in self.enemies:
        #     obs.append(e['x'] / 120.0)
        #     obs.append(e['y'] / 51.0)
        #     obs.append((self.player_x - e['x']) / 117.0)
        
        obs.append(float(self.bullet_flag))

        active_bullets = [b for b in self.bullets if b['active']]
        if active_bullets:
            closest_bullet = min(active_bullets, key=lambda b: b['y'])
            obs.append(closest_bullet['x'] / 122.0)
            obs.append(closest_bullet['y'] / 53.0)
        else:
            obs.append(0.0)
            obs.append(0.0)

        
        if self.game_over:
            reward -= 250
        
        done = False
        if self.score >= 100 or self.game_over:
            done = True
        
        return np.array(obs, dtype=np.float32), reward, done, False, {}


if __name__ == "__main__":
    env = SpaceShooterEnv()
    obs, _ = env.reset()

    done = False
    steps = 0

    for _ in range(1000):
        action = env.action_space.sample()
        obs, reward, done, _, _ = env.step(action)
        steps += 1
        if done:
            print(f"Episode ended at step {steps}, score: {env.score}")
            obs, _ = env.reset()
            steps = 0