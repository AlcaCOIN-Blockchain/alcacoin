"""
AlcaCOIN Transaction Module
"""
import time
import json
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from enum import IntEnum

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto.hash import sha3_512
from crypto.dilithium import (
    DilithiumSignature, sign, verify, 
    get_address_from_public_key
)

class TransactionType(IntEnum):
    """Transaction types"""
    TRANSFER = 0x00          # Simple ALCA transfer
    CONTRACT_DEPLOY = 0x01   # Deploy smart contract
    CONTRACT_CALL = 0x02     # Call smart contract
    STAKE = 0x03             # Stake ALCA
    UNSTAKE = 0x04           # Unstake ALCA
    GOVERNANCE = 0x05        # Governance vote
    NAME_REGISTER = 0x10     # Register wallet name (on-chain)
    NAME_CHANGE = 0x11       # Change wallet name (requires fee)


# Name change fee: 5 ALCA
NAME_CHANGE_FEE = 5 * 10**8

@dataclass
class Transaction:
    """AlcaCOIN Transaction"""
    version: int = 1
    tx_type: TransactionType = TransactionType.TRANSFER
    nonce: int = 0
    sender: str = ""           # Sender address
    sender_pubkey: bytes = b"" # Sender's Dilithium public key
    recipient: str = ""        # Recipient address or contract
    amount: int = 0            # Amount in Nakamoto
    fee: int = 0               # Fee in Nakamoto
    fuel_limit: int = 0        # Max fuel for contract execution
    data: bytes = b""          # Contract data or memo
    timestamp: int = field(default_factory=lambda: int(time.time()))
    signature: Optional[DilithiumSignature] = None
    tx_hash: str = ""
    
    def __post_init__(self):
        if not self.tx_hash:
            self.tx_hash = self.compute_hash()
    
    def compute_hash(self) -> str:
        """Compute transaction hash"""
        data = self._serialize_for_hash()
        return sha3_512(data)
    
    def _serialize_for_hash(self) -> bytes:
        """Serialize transaction for hashing (excludes signature)"""
        return json.dumps({
            'version': self.version,
            'type': int(self.tx_type),
            'nonce': self.nonce,
            'sender': self.sender,
            'recipient': self.recipient,
            'amount': self.amount,
            'fee': self.fee,
            'fuel_limit': self.fuel_limit,
            'data': self.data.hex(),
            'timestamp': self.timestamp
        }, sort_keys=True).encode()

    def sign_transaction(self, secret_key: bytes) -> None:
        """Sign the transaction with sender's secret key"""
        message = self._serialize_for_hash()
        self.signature = sign(message, secret_key)
        self.tx_hash = self.compute_hash()
    
    def verify_signature(self) -> bool:
        """Verify transaction signature"""
        if not self.signature or not self.sender_pubkey:
            return False
        
        message = self._serialize_for_hash()
        return verify(message, self.signature, self.sender_pubkey)
    
    def is_valid(self) -> tuple[bool, str]:
        """
        Validate transaction
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check version
        if self.version != 1:
            return False, "Invalid version"
        
        # Check addresses
        if not self.sender or not self.sender.startswith("alca1"):
            return False, "Invalid sender address"
        
        if self.tx_type == TransactionType.TRANSFER:
            if not self.recipient or not self.recipient.startswith("alca1"):
                return False, "Invalid recipient address"
        
        # Check amounts
        if self.amount < 0:
            return False, "Negative amount"
        
        if self.fee < 1000:  # MIN_FEE = 0.00001 ALCA
            return False, "Fee too low"
        
        # Check signature
        if not self.verify_signature():
            return False, "Invalid signature"
        
        # Verify sender address matches public key
        derived_addr = get_address_from_public_key(self.sender_pubkey)
        if derived_addr != self.sender:
            return False, "Sender address doesn't match public key"
        
        return True, ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'version': self.version,
            'type': int(self.tx_type),
            'nonce': self.nonce,
            'sender': self.sender,
            'sender_pubkey': self.sender_pubkey.hex(),
            'recipient': self.recipient,
            'amount': self.amount,
            'fee': self.fee,
            'fuel_limit': self.fuel_limit,
            'data': self.data.hex(),
            'timestamp': self.timestamp,
            'signature': self.signature.to_hex() if self.signature else None,
            'tx_hash': self.tx_hash
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Transaction':
        """Create transaction from dictionary"""
        tx = cls(
            version=data['version'],
            tx_type=TransactionType(data['type']),
            nonce=data['nonce'],
            sender=data['sender'],
            sender_pubkey=bytes.fromhex(data['sender_pubkey']),
            recipient=data['recipient'],
            amount=data['amount'],
            fee=data['fee'],
            fuel_limit=data.get('fuel_limit', 0),
            data=bytes.fromhex(data.get('data', '')),
            timestamp=data['timestamp']
        )
        if data.get('signature'):
            tx.signature = DilithiumSignature.from_hex(data['signature'])
        tx.tx_hash = data.get('tx_hash', tx.compute_hash())
        return tx
    
    def __repr__(self) -> str:
        return f"Transaction(hash={self.tx_hash[:16]}..., type={self.tx_type.name}, amount={self.amount})"


class TransactionPool:
    """Memory pool for pending transactions"""
    
    def __init__(self, max_size: int = 10000):
        self.transactions: Dict[str, Transaction] = {}
        self.max_size = max_size
    
    def add(self, tx: Transaction) -> tuple[bool, str]:
        """Add transaction to pool"""
        if len(self.transactions) >= self.max_size:
            return False, "Pool is full"
        
        if tx.tx_hash in self.transactions:
            return False, "Transaction already in pool"
        
        is_valid, error = tx.is_valid()
        if not is_valid:
            return False, error
        
        self.transactions[tx.tx_hash] = tx
        return True, ""
    
    def remove(self, tx_hash: str) -> Optional[Transaction]:
        """Remove transaction from pool"""
        return self.transactions.pop(tx_hash, None)
    
    def get(self, tx_hash: str) -> Optional[Transaction]:
        """Get transaction by hash"""
        return self.transactions.get(tx_hash)
    
    def get_pending(self, limit: int = 1000) -> list[Transaction]:
        """Get pending transactions sorted by fee (highest first)"""
        sorted_txs = sorted(
            self.transactions.values(),
            key=lambda tx: tx.fee,
            reverse=True
        )
        return sorted_txs[:limit]
    
    def size(self) -> int:
        """Get pool size"""
        return len(self.transactions)
    
    def clear(self) -> None:
        """Clear all transactions"""
        self.transactions.clear()


def create_name_change_transaction(
    sender: str,
    sender_pubkey: bytes,
    new_name: str,
    nonce: int,
    secret_key: bytes = None
) -> Transaction:
    """
    Create a NAME_CHANGE transaction.
    
    Args:
        sender: Sender wallet address
        sender_pubkey: Sender's public key
        new_name: New name to set
        nonce: Account nonce
        secret_key: Secret key for signing (optional)
    
    Returns:
        Signed NAME_CHANGE transaction
    """
    tx = Transaction(
        version=1,
        tx_type=TransactionType.NAME_CHANGE,
        nonce=nonce,
        sender=sender,
        sender_pubkey=sender_pubkey,
        recipient=sender,  # Self-transaction
        amount=0,
        fee=NAME_CHANGE_FEE,
        data=new_name.encode('utf-8')
    )
    
    if secret_key:
        tx.sign_transaction(secret_key)
    
    return tx
