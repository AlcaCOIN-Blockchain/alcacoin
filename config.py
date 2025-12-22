"""
AlcaCOIN Network Configuration
"""
from dataclasses import dataclass
from typing import Final
import math

# Golden Ratio
PHI: Final[float] = (1 + math.sqrt(5)) / 2  # 1.6180339887...

@dataclass(frozen=True)
class NetworkConfig:
    """Core network parameters"""
    # Network Identity
    NETWORK_NAME: str = "AlcaCOIN Mainnet"
    CHAIN_ID: int = 2026
    TESTNET_CHAIN_ID: int = 20260
    NATIVE_TOKEN: str = "ALCA"
    
    # Supply Economics (in Nakamoto - smallest unit)
    TOTAL_SUPPLY: int = 33_978_310 * 10**8  # 33,978,310 ALCA
    INITIAL_BLOCK_REWARD: int = 10 * 10**8   # 10 ALCA
    HALVING_INTERVAL: int = 1_050_000        # blocks
    NAKAMOTO_PER_ALCA: int = 10**8           # 1 ALCA = 100,000,000 Nakamoto
    
    # Timing
    BLOCK_TIME: int = 60                     # seconds
    EPOCH_DURATION: int = 6                  # seconds
    FINALITY_TIME: int = 1                   # seconds (probabilistic)
    
    # Sharding
    INITIAL_SHARDS: int = 64
    MAX_SHARDS: int = 1024
    
    # Fees
    MIN_FEE: int = 1000                      # 0.00001 ALCA in Nakamoto
    FEE_BURN_RATE: float = 0.70              # 70% burned
    FEE_VALIDATOR_RATE: float = 0.20         # 20% to validators
    FEE_ECOSYSTEM_RATE: float = 0.10         # 10% to ecosystem
    
    # Staking
    MIN_STAKE: int = 100 * 10**8             # 100 ALCA
    
    # Limits
    MAX_BLOCK_SIZE: int = 10 * 1024 * 1024   # 10 MB
    MAX_TX_SIZE: int = 2 * 1024 * 1024       # 2 MB
    MAX_CONTRACT_SIZE: int = 2 * 1024 * 1024 # 2 MB
