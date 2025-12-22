"""
AlcaCOIN Block Module
"""
import time
import json
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto.hash import sha3_512, merkle_root
from .transaction import Transaction

@dataclass
class BlockHeader:
    """Block header containing metadata"""
    version: int = 1
    height: int = 0
    timestamp: int = field(default_factory=lambda: int(time.time()))
    previous_hash: str = "0" * 128
    merkle_root: str = ""
    state_root: str = ""
    
    # PoTW Consensus fields
    temporal_proof: str = ""      # Proof-of-History hash
    useful_work_proof: str = ""   # Proof-of-Useful-Work commitment
    space_time_proof: str = ""    # Proof-of-Space-Time commitment
    
    # Validator info
    validator: str = ""           # Validator address
    validator_name: str = ""      # Validator display name (on-chain registration)
    validator_signature: str = "" # Validator's Dilithium signature
    
    # Shard info
    shard_id: int = 0
    epoch: int = 0
    
    # Difficulty and nonce
    difficulty: int = 1
    nonce: int = 0
    
    def compute_hash(self) -> str:
        """Compute block header hash"""
        data = json.dumps({
            'version': self.version,
            'height': self.height,
            'timestamp': self.timestamp,
            'previous_hash': self.previous_hash,
            'merkle_root': self.merkle_root,
            'state_root': self.state_root,
            'temporal_proof': self.temporal_proof,
            'useful_work_proof': self.useful_work_proof,
            'space_time_proof': self.space_time_proof,
            'validator': self.validator,
            'validator_name': self.validator_name,
            'shard_id': self.shard_id,
            'epoch': self.epoch,
            'difficulty': self.difficulty,
            'nonce': self.nonce
        }, sort_keys=True)
        return sha3_512(data)

@dataclass
class Block:
    """AlcaCOIN Block"""
    header: BlockHeader
    transactions: List[Transaction] = field(default_factory=list)
    block_hash: str = ""
    size: int = 0
    
    def __post_init__(self):
        if not self.header.merkle_root and self.transactions:
            self.header.merkle_root = self._compute_merkle_root()
        if not self.block_hash:
            self.block_hash = self.header.compute_hash()
        if not self.size:
            self.size = self._compute_size()
    
    def _compute_merkle_root(self) -> str:
        """Compute Merkle root of transactions"""
        if not self.transactions:
            return sha3_512("")
        tx_hashes = [tx.tx_hash for tx in self.transactions]
        return merkle_root(tx_hashes)
    
    def _compute_size(self) -> int:
        """Compute block size in bytes"""
        return len(json.dumps(self.to_dict()).encode())
    
    def add_transaction(self, tx: Transaction) -> bool:
        """Add transaction to block"""
        self.transactions.append(tx)
        self.header.merkle_root = self._compute_merkle_root()
        self.block_hash = self.header.compute_hash()
        self.size = self._compute_size()
        return True
    
    def is_valid(self, previous_block: Optional['Block'] = None) -> tuple[bool, str]:
        """
        Validate block
        
        Args:
            previous_block: Previous block for chain validation
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Verify block hash
        computed_hash = self.header.compute_hash()
        if computed_hash != self.block_hash:
            return False, "Invalid block hash"
        
        # Verify merkle root
        computed_merkle = self._compute_merkle_root()
        if computed_merkle != self.header.merkle_root:
            return False, "Invalid merkle root"
        
        # Verify chain linkage
        if previous_block:
            if self.header.previous_hash != previous_block.block_hash:
                return False, "Invalid previous hash"
            if self.header.height != previous_block.header.height + 1:
                return False, "Invalid block height"
        
        # Verify all transactions
        for tx in self.transactions:
            is_valid, error = tx.is_valid()
            if not is_valid:
                return False, f"Invalid transaction: {error}"
        
        # Verify timestamp
        if self.header.timestamp > int(time.time()) + 120:  # 2 min future tolerance
            return False, "Block timestamp too far in future"
        
        return True, ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert block to dictionary"""
        return {
            'header': {
                'version': self.header.version,
                'height': self.header.height,
                'timestamp': self.header.timestamp,
                'previous_hash': self.header.previous_hash,
                'merkle_root': self.header.merkle_root,
                'state_root': self.header.state_root,
                'temporal_proof': self.header.temporal_proof,
                'useful_work_proof': self.header.useful_work_proof,
                'space_time_proof': self.header.space_time_proof,
                'validator': self.header.validator,
                'validator_name': self.header.validator_name,
                'validator_signature': self.header.validator_signature,
                'shard_id': self.header.shard_id,
                'epoch': self.header.epoch,
                'difficulty': self.header.difficulty,
                'nonce': self.header.nonce
            },
            'transactions': [tx.to_dict() for tx in self.transactions],
            'block_hash': self.block_hash,
            'size': self.size
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Block':
        """Create block from dictionary"""
        header = BlockHeader(
            version=data['header']['version'],
            height=data['header']['height'],
            timestamp=data['header']['timestamp'],
            previous_hash=data['header']['previous_hash'],
            merkle_root=data['header']['merkle_root'],
            state_root=data['header'].get('state_root', ''),
            temporal_proof=data['header'].get('temporal_proof', ''),
            useful_work_proof=data['header'].get('useful_work_proof', ''),
            space_time_proof=data['header'].get('space_time_proof', ''),
            validator=data['header'].get('validator', ''),
            validator_name=data['header'].get('validator_name', ''),
            validator_signature=data['header'].get('validator_signature', ''),
            shard_id=data['header'].get('shard_id', 0),
            epoch=data['header'].get('epoch', 0),
            difficulty=data['header'].get('difficulty', 1),
            nonce=data['header'].get('nonce', 0)
        )
        
        transactions = [Transaction.from_dict(tx) for tx in data.get('transactions', [])]
        
        return cls(
            header=header,
            transactions=transactions,
            block_hash=data.get('block_hash', ''),
            size=data.get('size', 0)
        )
    
    def __repr__(self) -> str:
        return f"Block(height={self.header.height}, hash={self.block_hash[:16]}..., txs={len(self.transactions)})"
