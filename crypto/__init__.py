"""
AlcaCOIN Post-Quantum Cryptography Module
"""
from .hash import (
    sha3_512,
    sha3_256,
    shake256,
    double_sha3,
    merkle_root,
    MerkleTree
)
from .dilithium import (
    DilithiumKeyPair,
    DilithiumSignature,
    generate_keypair as dilithium_keygen,
    sign as dilithium_sign,
    verify as dilithium_verify,
    get_address_from_public_key
)
from .kyber import (
    KyberKeyPair,
    KyberCiphertext,
    generate_keypair as kyber_keygen,
    encapsulate,
    decapsulate
)
from .zkstark import (
    STARKProof,
    STARKParams,
    ZKSTARKProver,
    ZKSTARKVerifier,
    RecursiveSTARK
)

__all__ = [
    # Hash functions
    'sha3_512', 'sha3_256', 'shake256', 'double_sha3',
    'merkle_root', 'MerkleTree',
    # Dilithium signatures
    'DilithiumKeyPair', 'DilithiumSignature',
    'dilithium_keygen', 'dilithium_sign', 'dilithium_verify',
    'get_address_from_public_key',
    # Kyber KEM
    'KyberKeyPair', 'KyberCiphertext',
    'kyber_keygen', 'encapsulate', 'decapsulate',
    # ZK-STARKs
    'STARKProof', 'STARKParams',
    'ZKSTARKProver', 'ZKSTARKVerifier', 'RecursiveSTARK'
]
