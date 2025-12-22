"""
AlcaCOIN SHA3-512 Hashing Module
Post-Quantum Secure Hash Functions
"""
import hashlib
from typing import Union

def sha3_512(data: Union[str, bytes]) -> str:
    """
    Compute SHA3-512 hash (Keccak)
    
    Args:
        data: Input data (string or bytes)
    
    Returns:
        Hexadecimal hash string (128 characters)
    """
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha3_512(data).hexdigest()

def sha3_256(data: Union[str, bytes]) -> str:
    """Compute SHA3-256 hash"""
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha3_256(data).hexdigest()

def shake256(data: Union[str, bytes], length: int = 64) -> str:
    """
    Compute SHAKE256 extendable-output hash
    
    Args:
        data: Input data
        length: Output length in bytes
    """
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.shake_256(data).hexdigest(length)

def double_sha3(data: Union[str, bytes]) -> str:
    """Double SHA3-512 for extra security"""
    first = sha3_512(data)
    return sha3_512(first)

def merkle_root(hashes: list[str]) -> str:
    """
    Compute Merkle root from list of hashes
    
    Args:
        hashes: List of transaction hashes
    
    Returns:
        Merkle root hash
    """
    if not hashes:
        return sha3_512("")
    
    if len(hashes) == 1:
        return hashes[0]

    # Pad to even number
    if len(hashes) % 2 == 1:
        hashes.append(hashes[-1])
    
    # Build tree
    while len(hashes) > 1:
        next_level = []
        for i in range(0, len(hashes), 2):
            combined = hashes[i] + hashes[i + 1]
            next_level.append(sha3_512(combined))
        hashes = next_level
    
    return hashes[0]

def hash_to_int(hash_str: str) -> int:
    """Convert hash string to integer"""
    return int(hash_str, 16)

def int_to_hash(num: int, length: int = 128) -> str:
    """Convert integer to hash string"""
    return format(num, f'0{length}x')

class MerkleTree:
    """Merkle Tree implementation for transaction verification"""
    
    def __init__(self, data: list[str]):
        self.leaves = [sha3_512(d) for d in data] if data else []
        self.root = self._build_tree()
    
    def _build_tree(self) -> str:
        return merkle_root(self.leaves.copy())
    
    def get_proof(self, index: int) -> list[tuple[str, str]]:
        """Get Merkle proof for leaf at index"""
        if index >= len(self.leaves):
            return []
        
        proof = []
        leaves = self.leaves.copy()
        
        if len(leaves) % 2 == 1:
            leaves.append(leaves[-1])
        
        while len(leaves) > 1:
            if index % 2 == 0:
                sibling_index = index + 1
                direction = 'right'
            else:
                sibling_index = index - 1
                direction = 'left'
            
            if sibling_index < len(leaves):
                proof.append((leaves[sibling_index], direction))
            
            next_level = []
            for i in range(0, len(leaves), 2):
                combined = leaves[i] + leaves[i + 1]
                next_level.append(sha3_512(combined))
            
            leaves = next_level
            index = index // 2
        
        return proof
    
    @staticmethod
    def verify_proof(leaf_hash: str, proof: list[tuple[str, str]], root: str) -> bool:
        """Verify a Merkle proof"""
        current = leaf_hash
        
        for sibling, direction in proof:
            if direction == 'left':
                current = sha3_512(sibling + current)
            else:
                current = sha3_512(current + sibling)
        
        return current == root
