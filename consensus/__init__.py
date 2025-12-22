"""
AlcaCOIN Consensus Module
Bitcoin-style Proof-of-Work (PoW)
"""
from .pow import (
    ProofOfWork,
    DifficultyAdjuster,
    PoWMiner
)

__all__ = [
    # Bitcoin-style Proof-of-Work
    'ProofOfWork', 'DifficultyAdjuster', 'PoWMiner'
]
