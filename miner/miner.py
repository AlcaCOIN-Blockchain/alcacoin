"""
AlcaCOIN Miner
Proof-of-Temporal-Work Mining Implementation
"""
import time
import threading
import secrets
import os
import sys
from dataclasses import dataclass
from typing import Optional, Callable, List
from enum import Enum

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.blockchain import Blockchain
from core.block import Block, BlockHeader
from core.transaction import Transaction, TransactionPool
from consensus.potw import ProofOfTemporalWork, TemporalWorkProof, PoTWValidator
from consensus.pouw import WorkType
from ..crypto.hash import sha3_256, sha3_512
from ..crypto.dilithium import generate_keypair, get_address_from_public_key, sign
from config import NetworkConfig

class MinerState(Enum):
    """Miner states"""
    IDLE = "idle"
    MINING = "mining"
    PAUSED = "paused"
    STOPPED = "stopped"

@dataclass
class MiningStats:
    """Mining statistics"""
    blocks_mined: int = 0
    total_rewards: int = 0  # in Nakamoto
    useful_work_completed: int = 0
    hash_rate: float = 0.0  # hashes per second
    uptime: float = 0.0  # seconds
    last_block_time: int = 0

@dataclass
class MinerConfig:
    """Miner configuration"""
    miner_address: str
    threads: int = 1
    work_type: WorkType = WorkType.CRYPTO_RESEARCH
    auto_start: bool = False
    storage_path: str = "./miner_data"
    storage_size: int = 1024 * 1024 * 1024  # 1 GB default

class AlcaMiner:
    """
    AlcaCOIN Miner
    
    Mines blocks using Proof-of-Temporal-Work:
    1. Proof-of-History (PoH) - Temporal ordering
    2. Proof-of-Useful-Work (PoUW) - Scientific computation
    3. Proof-of-Space-Time (PoST) - Storage commitment
    """
    
    def __init__(
        self,
        config: MinerConfig,
        blockchain: Blockchain,
        tx_pool: Optional[TransactionPool] = None
    ):
        self.config = config
        self.blockchain = blockchain
        self.tx_pool = tx_pool or TransactionPool()
        self.network_config = NetworkConfig()
        
        self.state = MinerState.IDLE
        self.stats = MiningStats()
        self.start_time = 0
        
        # Mining components
        self.validator = PoTWValidator(
            address=config.miner_address,
            stake=0,  # Mining doesn't require stake
            storage_size=config.storage_size
        )
        
        # Threading
        self._mining_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        # Callbacks
        self.on_block_mined: Optional[Callable[[Block], None]] = None
        self.on_reward_received: Optional[Callable[[int], None]] = None

    def start(self):
        """Start mining"""
        if self.state == MinerState.MINING:
            print("[Miner] Already mining")
            return
        
        print(f"[Miner] Starting mining...")
        print(f"  Address: {self.config.miner_address}")
        print(f"  Work Type: {self.config.work_type.value}")
        print(f"  Threads: {self.config.threads}")
        
        self.state = MinerState.MINING
        self.start_time = time.time()
        self._stop_event.clear()
        
        # Start mining thread
        self._mining_thread = threading.Thread(target=self._mining_loop, daemon=True)
        self._mining_thread.start()
        
        print("[Miner] Mining started!")
    
    def stop(self):
        """Stop mining"""
        if self.state != MinerState.MINING:
            return
        
        print("[Miner] Stopping...")
        self._stop_event.set()
        self.state = MinerState.STOPPED
        
        if self._mining_thread:
            self._mining_thread.join(timeout=5)
        
        self.stats.uptime = time.time() - self.start_time
        print("[Miner] Stopped")
    
    def pause(self):
        """Pause mining"""
        if self.state == MinerState.MINING:
            self.state = MinerState.PAUSED
            print("[Miner] Paused")
    
    def resume(self):
        """Resume mining"""
        if self.state == MinerState.PAUSED:
            self.state = MinerState.MINING
            print("[Miner] Resumed")
    
    def _mining_loop(self):
        """Main mining loop"""
        iteration = 0
        
        while not self._stop_event.is_set():
            if self.state == MinerState.PAUSED:
                time.sleep(0.1)
                continue
            
            try:
                # Mine a block
                block = self._mine_block()
                
                if block:
                    # Add to blockchain
                    success, error = self.blockchain.add_block(block)
                    
                    if success:
                        reward = self.blockchain.get_block_reward(block.header.height)
                        self.stats.blocks_mined += 1
                        self.stats.total_rewards += reward
                        self.stats.last_block_time = int(time.time())
                        
                        print(f"\n{'='*60}")
                        print(f"[Miner] ⛏️  BLOCK MINED!")
                        print(f"  Height: {block.header.height}")
                        print(f"  Hash: {block.block_hash[:32]}...")
                        print(f"  Reward: {reward / 10**8} ALCA")
                        print(f"  Transactions: {len(block.transactions)}")
                        print(f"  Total Mined: {self.stats.blocks_mined} blocks")
                        print(f"  Total Rewards: {self.stats.total_rewards / 10**8} ALCA")
                        print(f"{'='*60}\n")
                        
                        if self.on_block_mined:
                            self.on_block_mined(block)
                        if self.on_reward_received:
                            self.on_reward_received(reward)
                    else:
                        print(f"[Miner] Block rejected: {error}")
                
                iteration += 1
                
                # Update hash rate estimate
                elapsed = time.time() - self.start_time
                if elapsed > 0:
                    self.stats.hash_rate = iteration / elapsed
                
            except Exception as e:
                print(f"[Miner] Error: {e}")
                time.sleep(1)
            
            # Small delay to prevent CPU overload in demo
            time.sleep(0.1)
    
    def _mine_block(self) -> Optional[Block]:
        """Mine a single block"""
        latest = self.blockchain.get_latest_block()
        if not latest:
            return None
        
        # Get pending transactions
        pending_txs = self.tx_pool.get_pending(limit=1000)
        tx_hashes = [tx.tx_hash for tx in pending_txs]
        
        # Generate PoTW proof
        previous_proof_hash = latest.header.temporal_proof or latest.block_hash
        
        proof = self.validator.potw.generate_proof(
            block_height=latest.header.height + 1,
            transactions=tx_hashes,
            previous_proof_hash=previous_proof_hash
        )
        
        if not proof:
            return None
        
        # Compute merkle root
        from crypto.hash import merkle_root as compute_merkle_root, sha3_512
        if pending_txs:
            mr = compute_merkle_root([tx.tx_hash for tx in pending_txs])
        else:
            mr = sha3_512("")
        
        # Create block header
        header = BlockHeader(
            version=1,
            height=latest.header.height + 1,
            timestamp=int(time.time()),
            previous_hash=latest.block_hash,
            merkle_root=mr,  # Set merkle root explicitly
            temporal_proof=proof.poh_proof.end_hash,
            useful_work_proof=proof.pouw_proof.get_hash(),
            space_time_proof=proof.post_response,
            validator=self.config.miner_address,
            difficulty=self.blockchain.calculate_difficulty(),
            shard_id=0,
            epoch=latest.header.height // 10
        )
        
        # Create block with pre-computed merkle root
        block = Block(header=header, transactions=pending_txs)
        block.block_hash = header.compute_hash()
        
        return block
    
    def get_stats(self) -> dict:
        """Get mining statistics"""
        uptime = time.time() - self.start_time if self.start_time else 0
        
        return {
            'state': self.state.value,
            'address': self.config.miner_address,
            'blocks_mined': self.stats.blocks_mined,
            'total_rewards_alca': self.stats.total_rewards / 10**8,
            'useful_work_completed': self.stats.useful_work_completed,
            'hash_rate': f"{self.stats.hash_rate:.2f} H/s",
            'uptime_seconds': uptime,
            'uptime_formatted': self._format_uptime(uptime),
            'last_block_time': self.stats.last_block_time,
            'work_type': self.config.work_type.value
        }
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime as human readable"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def print_stats(self):
        """Print mining statistics"""
        stats = self.get_stats()
        print(f"\n[Miner] Statistics")
        print(f"  State: {stats['state']}")
        print(f"  Address: {stats['address']}")
        print(f"  Blocks Mined: {stats['blocks_mined']}")
        print(f"  Total Rewards: {stats['total_rewards_alca']} ALCA")
        print(f"  Hash Rate: {stats['hash_rate']}")
        print(f"  Uptime: {stats['uptime_formatted']}")
        print(f"  Work Type: {stats['work_type']}")


def create_miner_wallet(name: str = "miner") -> tuple:
    """
    Create a new wallet for mining
    
    Returns:
        Tuple of (address, public_key, secret_key)
    """
    keypair = generate_keypair()
    address = get_address_from_public_key(keypair.public_key)
    
    return address, keypair.public_key, keypair.secret_key


def quick_mine(blocks: int = 1, address: Optional[str] = None):
    """
    Quick mining function for testing
    
    Args:
        blocks: Number of blocks to mine
        address: Miner address (generates new if not provided)
    """
    # Create address if not provided
    if not address:
        address, _, _ = create_miner_wallet()
        print(f"[QuickMine] Created miner address: {address}")
    
    # Initialize blockchain
    blockchain = Blockchain()
    
    # Create miner config
    config = MinerConfig(
        miner_address=address,
        threads=1,
        work_type=WorkType.CRYPTO_RESEARCH
    )
    
    # Create miner
    miner = AlcaMiner(config, blockchain)
    
    print(f"\n[QuickMine] Mining {blocks} block(s)...")
    print(f"  Current height: {blockchain.state.height}")
    
    mined = 0
    for i in range(blocks):
        block = miner._mine_block()
        if block:
            success, error = blockchain.add_block(block)
            if success:
                mined += 1
                reward = blockchain.get_block_reward(block.header.height)
                print(f"  ✓ Block {block.header.height} mined! Reward: {reward / 10**8} ALCA")
            else:
                print(f"  ✗ Block rejected: {error}")
    
    print(f"\n[QuickMine] Complete!")
    print(f"  Blocks mined: {mined}")
    print(f"  New height: {blockchain.state.height}")
    
    # Show miner balance
    balance = blockchain.get_balance(address)
    print(f"  Miner balance: {balance / 10**8} ALCA")
    
    return blockchain, miner


def interactive_mining():
    """
    Interactive mining session
    """
    print("""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                                                                               ║
║     █████╗ ██╗      ██████╗ █████╗  ██████╗ ██████╗ ██╗███╗   ██╗            ║
║    ██╔══██╗██║     ██╔════╝██╔══██╗██╔════╝██╔═══██╗██║████╗  ██║            ║
║    ███████║██║     ██║     ███████║██║     ██║   ██║██║██╔██╗ ██║            ║
║    ██╔══██║██║     ██║     ██╔══██║██║     ██║   ██║██║██║╚██╗██║            ║
║    ██║  ██║███████╗╚██████╗██║  ██║╚██████╗╚██████╔╝██║██║ ╚████║            ║
║    ╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝            ║
║                                                                               ║
║                           ⛏️  MINER v1.0.0                                    ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    # Create miner wallet
    address, pub_key, sec_key = create_miner_wallet()
    print(f"[Setup] Created miner wallet")
    print(f"  Address: {address}")
    
    # Initialize blockchain
    blockchain = Blockchain()
    print(f"[Setup] Blockchain initialized at height {blockchain.state.height}")
    
    # Create miner
    config = MinerConfig(
        miner_address=address,
        threads=1,
        work_type=WorkType.CRYPTO_RESEARCH
    )
    miner = AlcaMiner(config, blockchain)
    
    print("\nCommands:")
    print("  start  - Start mining")
    print("  stop   - Stop mining")
    print("  stats  - Show statistics")
    print("  mine N - Mine N blocks quickly")
    print("  balance - Show balance")
    print("  quit   - Exit")
    print()
    
    while True:
        try:
            cmd = input("miner> ").strip().lower()
            
            if cmd == "start":
                miner.start()
            elif cmd == "stop":
                miner.stop()
            elif cmd == "stats":
                miner.print_stats()
            elif cmd.startswith("mine"):
                parts = cmd.split()
                n = int(parts[1]) if len(parts) > 1 else 1
                for i in range(n):
                    block = miner._mine_block()
                    if block:
                        success, _ = blockchain.add_block(block)
                        if success:
                            reward = blockchain.get_block_reward(block.header.height)
                            miner.stats.blocks_mined += 1
                            miner.stats.total_rewards += reward
                            print(f"  ✓ Block {block.header.height} mined! +{reward/10**8} ALCA")
            elif cmd == "balance":
                balance = blockchain.get_balance(address)
                print(f"  Balance: {balance / 10**8} ALCA")
            elif cmd in ["quit", "exit", "q"]:
                miner.stop()
                print("Goodbye!")
                break
            elif cmd == "":
                continue
            else:
                print(f"Unknown command: {cmd}")
                
        except KeyboardInterrupt:
            miner.stop()
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="AlcaCOIN Miner")
    parser.add_argument("--quick", type=int, help="Quick mine N blocks")
    parser.add_argument("--address", help="Miner address")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    
    args = parser.parse_args()
    
    if args.quick:
        quick_mine(args.quick, args.address)
    elif args.interactive:
        interactive_mining()
    else:
        # Default: interactive mode
        interactive_mining()
