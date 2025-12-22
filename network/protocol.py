"""
AlcaCOIN Network Protocol
P2P message types and serialization
"""
import json
import struct
import os
import sys
from enum import IntEnum
from dataclasses import dataclass
from typing import Any, Dict, Optional, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto.hash import sha3_256

class MessageType(IntEnum):
    """Network message types"""
    # Consensus (0x00 - 0x0F)
    BLOCK_PROPOSAL = 0x01
    BLOCK_VOTE = 0x02
    BLOCK_COMMIT = 0x03
    TEMPORAL_PROOF = 0x04
    SHARD_HEADER = 0x05
    
    # Transactions (0x10 - 0x1F)
    TX_BROADCAST = 0x10
    TX_REQUEST = 0x11
    TX_RESPONSE = 0x12
    TX_BATCH = 0x13
    
    # Sync (0x20 - 0x2F)
    SYNC_REQUEST = 0x20
    SYNC_RESPONSE = 0x21
    STATE_REQUEST = 0x22
    STATE_RESPONSE = 0x23
    CHECKPOINT = 0x24
    
    # Peer (0x30 - 0x3F)
    PEER_DISCOVERY = 0x30
    PEER_LIST = 0x31
    PING = 0x32
    PONG = 0x33
    HANDSHAKE = 0x34
    
    # Validator (0x40 - 0x4F)
    VALIDATOR_ANNOUNCE = 0x40
    VALIDATOR_VOTE = 0x41
    VALIDATOR_SLASH = 0x42

@dataclass
class NetworkMessage:
    """Base network message"""
    msg_type: MessageType
    payload: Dict[str, Any]
    sender: str
    timestamp: int
    signature: Optional[str] = None
    
    def to_bytes(self) -> bytes:
        """Serialize message to bytes"""
        # Header: type (1) + payload_len (4) + sender_len (1) + timestamp (8)
        payload_json = json.dumps(self.payload).encode()
        sender_bytes = self.sender.encode()
        
        header = struct.pack(
            '>BIB Q',
            self.msg_type,
            len(payload_json),
            len(sender_bytes),
            self.timestamp
        )
        
        return header + sender_bytes + payload_json
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'NetworkMessage':
        """Deserialize message from bytes"""
        # Parse header
        msg_type, payload_len, sender_len, timestamp = struct.unpack(
            '>BIB Q', data[:14]
        )
        
        offset = 14
        sender = data[offset:offset + sender_len].decode()
        offset += sender_len
        
        payload = json.loads(data[offset:offset + payload_len].decode())
        
        return cls(
            msg_type=MessageType(msg_type),
            payload=payload,
            sender=sender,
            timestamp=timestamp
        )
    
    def get_hash(self) -> str:
        """Get message hash"""
        return sha3_256(self.to_bytes())
