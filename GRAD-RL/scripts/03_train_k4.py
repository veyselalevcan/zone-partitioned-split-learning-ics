"""Train the K4 PPO agent and compare it with baselines on held-out attacks.

Training replays train+val attacks (K2 outputs randomised); evaluation replays the
test-split attacks, which neither K2 nor K4 has seen.

Usage:  python scripts/03_train_k4.py --config swat [--timesteps N]
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env

from gradrl.config import load_config
from gradrl.k3_graph import RiskEngine
from gradrl.k4_agent import MonitorOnlyPolicy, PlaybookPolicy, PPOPolicy, RandomPolicy, ShutdownPolicy, evaluate
from gradrl.k4_env import EvidenceBank, ResponseEnv
from gradrl.rules import RuleEngine


def build_env(cfg, splits, seed, **kw):
    kd = cfg.resolve(cfg["k3"]["knowledge_dir"])
    risk = RiskEngine(kd, cfg["k3"])
    rules = RuleEngine(kd, risk.topology)
    bank = EvidenceBank(cfg.artifacts_dir / "evidence.npz", tuple(splits),
                        whole_episodes=cfg["k4"].get("whole_episodes", False))
    return ResponseEnv(cfg, risk, rules, bank, seed=seed, **kw)


def main(config: str, timesteps: int | None, repeats: int) -> None:
    cfg = load_config(config)
    k4 = cfg["k4"]
    total = timesteps or k4["total_timesteps"]
    venv = make_vec_env(lambda: build_env(cfg, k4["train_splits"], k4["seed"], prob_noise=0.5),
                        n_envs=k4["n_envs"], seed=k4["seed"])
    model = PPO("MlpPolicy", venv, n_steps=512, batch_size=512, gamma=0.97, gae_lambda=0.95, ent_coef=0.01,
                learning_rate=3e-4, policy_kwargs={"net_arch": [128, 128]}, seed=k4["seed"], verbose=0, device="cpu")
    t0 = time.time()
    model.learn(total_timesteps=total)
    model.save(cfg.artifacts_dir / "k4_ppo")
    print(f"[K4] trained {total} steps in {time.time() - t0:.0f}s on {len(venv.envs[0].unwrapped.bank.episodes)} attack episodes")

    env = build_env(cfg, k4["eval_splits"], k4["seed"] + 1)
    print(f"[K4] evaluating on {len(env.bank.episodes)} evaluation attack episodes x {repeats} + false alarms")
    results = {}
    for p in [PPOPolicy(model), PlaybookPolicy(), MonitorOnlyPolicy(), ShutdownPolicy(), RandomPolicy()]:
        results[p.name] = evaluate(p, env, repeats=repeats)
        s = results[p.name]["summary"]
        print(f"  {p.name:32s} attack-return={s['mean_return_attacks']:8.2f} contained={s['contained']:.2f} "
              f"safety={s['safety_incidents']:.2f} shutdown={s['shutdowns_on_attacks']:.2f} "
              f"FA-return={s['false_alarm_return']:.2f} FA-disrupted={s['false_alarm_disrupted']:.2f}")
    print("\n  PPO per class:")
    for k, v in results["PPO + rule shield (GRAD-RL)"]["per_scenario"].items():
        print(f"    {k:12s} n={v['episodes']:3d} return={v['mean_return']:8.2f} {v['outcomes']} first={v['first_disruptive_action']}")
    (cfg.results_dir / "k4.json").write_text(json.dumps({"timesteps": total, "results": results}, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="swat")
    ap.add_argument("--timesteps", type=int, default=None)
    ap.add_argument("--repeats", type=int, default=10)
    a = ap.parse_args()
    main(a.config, a.timesteps, a.repeats)
