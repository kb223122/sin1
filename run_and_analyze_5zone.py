import gymnasium as gym
import sinergym
import numpy as np
import pandas as pd
import os
import logging
from sinergym.utils.controllers import RBC5ZoneZonal
from sinergym.utils.wrappers import LoggerWrapper, CSVLogger

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UnifiedRBC(RBC5ZoneZonal):
    def __init__(self, env, min_gap=0.5):
        super().__init__(env, min_gap)
        self.step_count = 0

    def act(self, observation):
        self.step_count += 1
        obs_dict = dict(zip(self.observation_variables, observation))
        month = obs_dict['month']

        actions = []
        for zone_index in range(5):
            if month == 1: # Extreme Heating
                heat_target = self.action_high[zone_index * 2]
                cool_target = self.action_high[zone_index * 2 + 1]
            elif month == 7: # Extreme Cooling
                heat_target = self.action_low[zone_index * 2]
                cool_target = self.action_low[zone_index * 2 + 1]
            else:
                occupied = obs_dict.get(self.zone_order[zone_index]['occupancy'], 0.0) > 0.0
                heat_target = self.occupied_heating if occupied else self.unoccupied_heating
                cool_target = self.occupied_cooling if occupied else self.unoccupied_cooling

            if cool_target - heat_target < self.min_gap:
                cool_target = heat_target + self.min_gap
            actions.extend([heat_target, cool_target])

        return np.array(actions, dtype=np.float32)

def run_and_analyze():
    # 1. Environment Setup
    env_name = 'Eplus-5zone-zonal-mixed-continuous-v1'
    logger.info(f"Creating environment {env_name}...")

    # Force 15 min steps (4 per hour) and 1991 full year via building_config
    # In sinergym, we can pass building_config to gym.make
    building_config = {
        'Timestep': {'Timestep 1': {'number_of_timesteps_per_hour': 4}},
        'RunPeriod': {'RUNPERIOD 1': {
            'begin_month': 1, 'begin_day_of_month': 1, 'begin_year': 1991,
            'end_month': 12, 'end_day_of_month': 31, 'end_year': 1991
        }}
    }

    try:
        env = gym.make(env_name, building_config=building_config)
    except Exception as e:
        logger.error(f"Failed to make environment: {e}")
        return

    env = LoggerWrapper(env)
    env = CSVLogger(env)

    # Get workspace path before closing
    workspace_path = env.get_wrapper_attr('workspace_path')

    # 2. Run Simulation
    obs, info = env.reset()
    controller = UnifiedRBC(env)
    logger.info("Starting simulation...")

    truncated = terminated = False
    while not (terminated or truncated):
        action = controller.act(obs)
        obs, reward, terminated, truncated, info = env.step(action)

    logger.info("Simulation complete. Closing environment to flush logs...")
    env.close()

    logger.info("Analyzing data...")

    # 3. Dynamic Path Resolution
    # Sinergym creates episode-1, episode-2, etc.
    episode_path = os.path.join(workspace_path, 'episode-1')
    monitor_path = os.path.join(episode_path, 'monitor')
    output_path = os.path.join(episode_path, 'output')

    obs_df = pd.read_csv(os.path.join(monitor_path, 'observations.csv'))

    # 4. Parsing Sizing Report
    eio_path = os.path.join(output_path, 'eplusout.eio')
    sizing_data = {}
    if os.path.exists(eio_path):
        with open(eio_path, 'r') as f:
            for line in f:
                if 'Design Size nominal_capacity [W]' in line or 'Design Size high_speed_gross_rated_total_cooling_capacity [W]' in line:
                    parts = line.split(',')
                    comp_name = parts[2].strip()
                    capacity = float(parts[-1].strip())
                    sizing_data[comp_name] = capacity

    # 5. Answering Questions
    print("\n" + "="*50)
    print("SIMULATION RESULTS & ANSWERS")
    print("="*50)

    # Q1: Max Capacity
    main_cool = sizing_data.get('MAIN COOLING COIL 1', 0)
    main_heat = sizing_data.get('MAIN HEATING COIL 1', 0)
    reheat_sum = sum([v for k,v in sizing_data.items() if 'ZONE COIL' in k])
    print(f"1. Max Capacity: Cooling={main_cool:.2f}W, Main Heating={main_heat:.2f}W, Reheat Sum={reheat_sum:.2f}W")

    # Q2: Which coil for heating?
    main_heat_active = obs_df['heating_coil_electricity_rate'].sum() > 0
    reheat_active = sum([obs_df[f'reheat_energy_space{i}'].sum() for i in range(1,6)]) > 0
    print(f"2. Heating usage: Main={main_heat_active}, Reheat={reheat_active} (Both Electric)")

    # Q4: HVAC power demand sum
    # Pick a random step where things are active
    active_steps = obs_df[obs_df['HVAC_electricity_demand_rate'] > 1000].iloc[10:11]
    if not active_steps.empty:
        step = active_steps.iloc[0]
        reheat_step_W = sum([step[f'reheat_energy_space{i}'] for i in range(1,6)]) / 900
        calc_W = step['cooling_coil_electricity_rate'] + step['heating_coil_electricity_rate'] + step['fan_electricity_rate'] + reheat_step_W + (step['cooling_coil_basin_heater_electricity_energy']/900)
        print(f"4. Power Demand Verification: Calculated={calc_W:.2f}W, Reported={step['HVAC_electricity_demand_rate']:.2f}W")

    # Q6: Max HVAC power
    print(f"6. Max HVAC power demand observed: {obs_df['HVAC_electricity_demand_rate'].max():.2f}W")

    env.close()

if __name__ == "__main__":
    run_and_analyze()
