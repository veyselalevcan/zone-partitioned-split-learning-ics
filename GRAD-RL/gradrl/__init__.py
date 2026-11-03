"""GRAD-RL: Graph-augmented hybrid AI for autonomous ICS cyber defense.

K1  LSTM autoencoder          -> is there an anomaly, and where?
K2  XGBoost classifier        -> which MITRE ATT&CK for ICS technique?
K3  Attack graph + IFTTT rules -> procedure on the topology, cascade, risk score
K4  PPO agent + rule shield   -> recommended response
Gate                          -> risk >= threshold or irreversible action -> human approval
XAI                           -> one report that explains every step
"""

__version__ = "2.0.0"
