"""
AlcaCOIN Consensus Module
Proof-of-Temporal-Work (PoTW) Implementation
+ Bitcoin-style Proof-of-Work (PoW)
"""
from .poh import ProofOfHistory, PoHProof, PoHEntry, VerifiableDelayFunction
from .pouw import (
    ProofOfUsefulWork, 
    UsefulWorkProof, 
    UsefulWorkTask, 
    UsefulWorkTaskPool,
    WorkType
)
from .potw import (
    ProofOfTemporalWork,
    TemporalWorkProof,
    PoTWValidator
)
from .pow import (
    ProofOfWork,
    DifficultyAdjuster,
    PoWMiner
)

__all__ = [
    # Proof-of-History
    'ProofOfHistory', 'PoHProof', 'PoHEntry', 'VerifiableDelayFunction',
    # Proof-of-Useful-Work
    'ProofOfUsefulWork', 'UsefulWorkProof', 'UsefulWorkTask', 
    'UsefulWorkTaskPool', 'WorkType',
    # Proof-of-Temporal-Work
    'ProofOfTemporalWork', 'TemporalWorkProof', 'PoTWValidator',
    # Bitcoin-style Proof-of-Work
    'ProofOfWork', 'DifficultyAdjuster', 'PoWMiner'
]
