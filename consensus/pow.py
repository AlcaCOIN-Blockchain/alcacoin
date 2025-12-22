"""
AlcaCOIN Proof-of-Work (Bitcoin-style)
Pure PoW mining with dynamic difficulty adjustment
"""
import time
import struct
import threading
import sys
import os
from dataclasses import dataclass
from typing import Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto.hash import sha3_256

# Difficulty adjustment parameters
TARGET_BLOCK_TIME = 60          # Target: 1 block per 60 seconds
DIFFICULTY_ADJUSTMENT_INTERVAL = 10  # Adjust every 10 blocks
MAX_DIFFICULTY_CHANGE = 4       # Max 4x change per adjustment
INITIAL_DIFFICULTY = 1          # Starting difficulty

@dataclass
class ProofOfWork:
    """
    Bitcoin-style Proof-of-Work
    
    Mining = Find nonce where:
        SHA3-256(block_header + nonce) < target
    
    Target = MAX_TARGET / difficulty
    
    Higher difficulty = smaller target = harder to find valid hash
    """
    
    # Maximum target (difficulty 1)
    # 256-bit number with 4 leading zero bytes
    MAX_TARGET = 2**252  # Requires ~16 hash attempts at difficulty 1
    
    @staticmethod
    def calculate_target(difficulty: int) -> int:
        """
        Calculate target from difficulty
        
        target = MAX_TARGET / difficulty
        
        Lower target = harder to mine
        """
        if difficulty <= 0:
            difficulty = 1
        return ProofOfWork.MAX_TARGET // difficulty
    
    @staticmethod
    def hash_meets_target(hash_hex: str, target: int) -> bool:
        """Check if hash meets difficulty target"""
        hash_int = int(hash_hex, 16)
        return hash_int < target
    
    @staticmethod
    def get_block_hash(
        version: int,
        prev_hash: str,
        merkle_root: str,
        timestamp: int,
        difficulty: int,
        nonce: int
    ) -> str:
        """
        Calculate block hash (Bitcoin-style)
        
        hash = SHA3-256(version + prev_hash + merkle_root + timestamp + difficulty + nonce)
        """
        # Pack header data
        header_data = (
            struct.pack('<I', version) +           # 4 bytes
            bytes.fromhex(prev_hash[:64]) +        # 32 bytes
            bytes.fromhex(merkle_root[:64]) +      # 32 bytes
            struct.pack('<I', timestamp) +          # 4 bytes
            struct.pack('<I', difficulty) +         # 4 bytes
            struct.pack('<Q', nonce)                # 8 bytes
        )
        
        # Double SHA3-256 (like Bitcoin's double SHA-256)
        first_hash = sha3_256(header_data)
        return sha3_256(bytes.fromhex(first_hash))
    
    @staticmethod
    def mine_block(
        version: int,
        prev_hash: str,
        merkle_root: str,
        timestamp: int,
        difficulty: int,
        start_nonce: int = 0,
        max_nonce: int = 2**64,
        callback: Optional[callable] = None
    ) -> Tuple[Optional[int], Optional[str], int]:
        """
        Mine a block by finding valid nonce
        
        Args:
            version: Block version
            prev_hash: Previous block hash
            merkle_root: Merkle root of transactions
            timestamp: Block timestamp
            difficulty: Current difficulty
            start_nonce: Starting nonce value
            max_nonce: Maximum nonce to try
            callback: Optional callback(nonce, hashrate) called periodically
        
        Returns:
            Tuple of (nonce, hash, attempts) or (None, None, attempts) if not found
        """
        target = ProofOfWork.calculate_target(difficulty)
        nonce = start_nonce
        attempts = 0
        start_time = time.time()
        last_callback = start_time
        
        while nonce < max_nonce:
            # Calculate hash
            block_hash = ProofOfWork.get_block_hash(
                version, prev_hash, merkle_root, timestamp, difficulty, nonce
            )
            attempts += 1
            
            # Check if valid
            if ProofOfWork.hash_meets_target(block_hash, target):
                return nonce, block_hash, attempts
            
            nonce += 1
            
            # Periodic callback for progress reporting
            if callback and time.time() - last_callback >= 1.0:
                elapsed = time.time() - start_time
                hashrate = attempts / elapsed if elapsed > 0 else 0
                callback(nonce, hashrate)
                last_callback = time.time()
        
        return None, None, attempts


class DifficultyAdjuster:
    """
    Dynamic Difficulty Adjustment (like Bitcoin)
    
    Adjusts difficulty to maintain target block time:
    - If blocks too fast → increase difficulty
    - If blocks too slow → decrease difficulty
    """
    
    def __init__(
        self,
        target_block_time: int = TARGET_BLOCK_TIME,
        adjustment_interval: int = DIFFICULTY_ADJUSTMENT_INTERVAL,
        max_change: int = MAX_DIFFICULTY_CHANGE
    ):
        self.target_block_time = target_block_time
        self.adjustment_interval = adjustment_interval
        self.max_change = max_change
    
    def calculate_next_difficulty(
        self,
        current_difficulty: int,
        block_timestamps: list[int]
    ) -> int:
        """
        Calculate next difficulty based on recent block times
        
        Args:
            current_difficulty: Current difficulty
            block_timestamps: List of recent block timestamps
        
        Returns:
            New difficulty value
        """
        if len(block_timestamps) < 2:
            return current_difficulty
        
        # Calculate actual time for last N blocks
        actual_time = block_timestamps[-1] - block_timestamps[0]
        expected_time = self.target_block_time * (len(block_timestamps) - 1)
        
        if actual_time <= 0:
            actual_time = 1
        
        # Calculate adjustment ratio
        # If actual_time < expected_time: blocks too fast, increase difficulty
        # If actual_time > expected_time: blocks too slow, decrease difficulty
        ratio = expected_time / actual_time
        
        # Limit change to max_change factor
        if ratio > self.max_change:
            ratio = self.max_change
        elif ratio < 1 / self.max_change:
            ratio = 1 / self.max_change
        
        # Calculate new difficulty
        new_difficulty = int(current_difficulty * ratio)
        
        # Minimum difficulty is 1
        if new_difficulty < 1:
            new_difficulty = 1
        
        return new_difficulty
    
    def should_adjust(self, block_height: int) -> bool:
        """Check if difficulty should be adjusted at this height"""
        return block_height > 0 and block_height % self.adjustment_interval == 0


class PoWMiner:
    """
    Bitcoin-style PoW Miner
    
    Features:
    - Multi-threaded mining
    - Dynamic difficulty
    - Hashrate monitoring
    - Mining statistics
    """
    
    def __init__(self, num_threads: int = 1):
        self.num_threads = num_threads
        self.mining = False
        self.hashrate = 0.0
        self.total_hashes = 0
        self.blocks_found = 0
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._found_nonce = None
        self._found_hash = None
    
    def mine(
        self,
        version: int,
        prev_hash: str,
        merkle_root: str,
        timestamp: int,
        difficulty: int,
        on_progress: Optional[callable] = None
    ) -> Tuple[Optional[int], Optional[str]]:
        """
        Mine a block using multiple threads
        
        Args:
            version: Block version
            prev_hash: Previous block hash
            merkle_root: Merkle root
            timestamp: Block timestamp
            difficulty: Current difficulty
            on_progress: Callback(hashrate, attempts) for progress
        
        Returns:
            Tuple of (nonce, hash) or (None, None)
        """
        self.mining = True
        self._stop_event.clear()
        self._found_nonce = None
        self._found_hash = None
        
        target = ProofOfWork.calculate_target(difficulty)
        
        # Divide nonce space among threads
        nonce_range = 2**32  # 4 billion per thread
        threads = []
        
        start_time = time.time()
        total_attempts = [0] * self.num_threads
        
        def mine_thread(thread_id: int):
            start_nonce = thread_id * nonce_range
            end_nonce = start_nonce + nonce_range
            nonce = start_nonce
            local_attempts = 0
            
            while nonce < end_nonce and not self._stop_event.is_set():
                block_hash = ProofOfWork.get_block_hash(
                    version, prev_hash, merkle_root, timestamp, difficulty, nonce
                )
                local_attempts += 1
                
                if ProofOfWork.hash_meets_target(block_hash, target):
                    with self._lock:
                        if self._found_nonce is None:
                            self._found_nonce = nonce
                            self._found_hash = block_hash
                            self._stop_event.set()
                    return
                
                nonce += 1
                
                # Update attempts counter
                if local_attempts % 10000 == 0:
                    total_attempts[thread_id] = local_attempts
            
            total_attempts[thread_id] = local_attempts
        
        # Start mining threads
        for i in range(self.num_threads):
            t = threading.Thread(target=mine_thread, args=(i,))
            t.start()
            threads.append(t)
        
        # Monitor progress
        while not self._stop_event.is_set():
            time.sleep(0.5)
            elapsed = time.time() - start_time
            total = sum(total_attempts)
            self.hashrate = total / elapsed if elapsed > 0 else 0
            self.total_hashes += total
            
            if on_progress:
                on_progress(self.hashrate, total)
            
            # Check if all threads finished
            if all(not t.is_alive() for t in threads):
                break
        
        # Wait for threads
        for t in threads:
            t.join(timeout=1)
        
        self.mining = False
        
        if self._found_nonce is not None:
            self.blocks_found += 1
        
        return self._found_nonce, self._found_hash
    
    def stop(self):
        """Stop mining"""
        self._stop_event.set()
        self.mining = False
    
    def get_stats(self) -> dict:
        """Get mining statistics"""
        return {
            'mining': self.mining,
            'hashrate': self.hashrate,
            'hashrate_formatted': self._format_hashrate(self.hashrate),
            'total_hashes': self.total_hashes,
            'blocks_found': self.blocks_found,
            'threads': self.num_threads
        }
    
    def _format_hashrate(self, h: float) -> str:
        """Format hashrate for display"""
        if h >= 1e12:
            return f"{h/1e12:.2f} TH/s"
        elif h >= 1e9:
            return f"{h/1e9:.2f} GH/s"
        elif h >= 1e6:
            return f"{h/1e6:.2f} MH/s"
        elif h >= 1e3:
            return f"{h/1e3:.2f} KH/s"
        else:
            return f"{h:.2f} H/s"
