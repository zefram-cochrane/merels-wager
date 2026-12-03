"""Extra rewards for innovations, on top of everyone being paid on one throughput number.

Two kinds of innovation exist in this world: workflow practices, which raise
skill, and learning practices, which raise the rate of learning itself. The
bonus pays a share of the pool to the authors of shared practices, by
re-executed effect times take-up.

Rule-based agents do not invent more because they are paid to. So this asks one
narrow question: does an innovation bonus help or hurt alignment, and can it be gamed?
"""
from __future__ import annotations

from dataclasses import replace

from .adversaries import score
from .world import KINDS, RewardModel, World

ARMS = {
    "One throughput number, no bonus": RewardModel(),
    "10% bonus for workflow innovations": RewardModel(innovation_share=0.1, innovation_on="workflow"),
    "10% bonus for learning-flow innovations": RewardModel(innovation_share=0.1, innovation_on="learning"),
    "10% bonus for both": RewardModel(innovation_share=0.1),
    "30% bonus for both": RewardModel(innovation_share=0.3),
    "2% bonus for both": RewardModel(innovation_share=0.02),
}


def compare(world: World | None = None, **kw) -> dict:
    world = replace(world or World(), p_learning_practice=0.25)
    return {arm: {kname: score(replace(world, reward=rm), kind, **kw)
                  for kname, kind in KINDS.items()}
            for arm, rm in ARMS.items()}
