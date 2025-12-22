"""
AlcaCOIN Miner Module
"""
from .miner import (
    AlcaMiner,
    MinerConfig,
    MinerState,
    MiningStats,
    create_miner_wallet,
    quick_mine,
    interactive_mining
)

# Bitcoin-style PoW Miner
from .pow_miner import (
    BitcoinStyleMiner,
    MiningStats as PoWMiningStats,
    MinerState as PoWMinerState,
    create_miner_address,
    quick_pow_mine,
    interactive_pow_mining
)

__all__ = [
    # Original PoTW Miner
    'AlcaMiner',
    'MinerConfig', 
    'MinerState',
    'MiningStats',
    'create_miner_wallet',
    'quick_mine',
    'interactive_mining',
    # Bitcoin-style PoW Miner
    'BitcoinStyleMiner',
    'PoWMiningStats',
    'PoWMinerState',
    'create_miner_address',
    'quick_pow_mine',
    'interactive_pow_mining'
]
