"""
AlcaCOIN Bitcoin-Style PoW Miner
Pure Proof-of-Work mining like Bitcoin
Supports both local and remote (API) mining
"""
import time
import threading
import os
import sys
import json
import requests
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.blockchain import Blockchain
from core.block import Block, BlockHeader
from core.transaction import TransactionPool
from consensus.pow import ProofOfWork, DifficultyAdjuster, PoWMiner
from ..crypto.hash import sha3_256, sha3_512, merkle_root
from ..crypto.dilithium import generate_keypair, get_address_from_public_key
from config import NetworkConfig

# Default API server URL
DEFAULT_API_URL = "http://localhost:8080"

# Wallet file location
WALLET_FILE = "miner_wallet.json"

# Word list for seed phrase (simplified - in production use BIP39)
WORD_LIST = [
    "abandon", "ability", "able", "about", "above", "absent", "absorb", "abstract",
    "absurd", "abuse", "access", "accident", "account", "accuse", "achieve", "acid",
    "acoustic", "acquire", "across", "act", "action", "actor", "actress", "actual",
    "adapt", "add", "addict", "address", "adjust", "admit", "adult", "advance",
    "advice", "aerobic", "affair", "afford", "afraid", "again", "age", "agent",
    "agree", "ahead", "aim", "air", "airport", "aisle", "alarm", "album",
    "alcohol", "alert", "alien", "all", "alley", "allow", "almost", "alone",
    "alpha", "already", "also", "alter", "always", "amateur", "amazing", "among",
    "amount", "amused", "analyst", "anchor", "ancient", "anger", "angle", "angry",
    "animal", "ankle", "announce", "annual", "another", "answer", "antenna", "antique",
    "anxiety", "any", "apart", "apology", "appear", "apple", "approve", "april",
    "arch", "arctic", "area", "arena", "argue", "arm", "armed", "armor",
    "army", "around", "arrange", "arrest", "arrive", "arrow", "art", "artefact",
    "artist", "artwork", "ask", "aspect", "assault", "asset", "assist", "assume",
    "asthma", "athlete", "atom", "attack", "attend", "attitude", "attract", "auction",
    "audit", "august", "aunt", "author", "auto", "autumn", "average", "avocado",
    "avoid", "awake", "aware", "away", "awesome", "awful", "awkward", "axis",
    "baby", "bachelor", "bacon", "badge", "bag", "balance", "balcony", "ball",
    "bamboo", "banana", "banner", "bar", "barely", "bargain", "barrel", "base",
    "basic", "basket", "battle", "beach", "bean", "beauty", "because", "become",
    "beef", "before", "begin", "behave", "behind", "believe", "below", "belt",
    "bench", "benefit", "best", "betray", "better", "between", "beyond", "bicycle",
    "bid", "bike", "bind", "biology", "bird", "birth", "bitter", "black",
    "blade", "blame", "blanket", "blast", "bleak", "bless", "blind", "blood",
    "blossom", "blouse", "blue", "blur", "blush", "board", "boat", "body",
    "boil", "bomb", "bone", "bonus", "book", "boost", "border", "boring",
    "borrow", "boss", "bottom", "bounce", "box", "boy", "bracket", "brain",
    "brand", "brass", "brave", "bread", "breeze", "brick", "bridge", "brief",
    "bright", "bring", "brisk", "broccoli", "broken", "bronze", "broom", "brother",
    "brown", "brush", "bubble", "buddy", "budget", "buffalo", "build", "bulb",
    "bulk", "bullet", "bundle", "bunker", "burden", "burger", "burst", "bus",
    "business", "busy", "butter", "buyer", "buzz", "cabbage", "cabin", "cable"
]


class MinerWallet:
    """Wallet management for miner with seed phrase support"""
    
    def __init__(self):
        self.address = None
        self.seed_phrase = None
        self.private_key = None
        self.public_key = None
        self.password_hash = None
    
    @staticmethod
    def generate_seed_phrase(word_count: int = 12) -> str:
        """Generate a random seed phrase"""
        import random
        import secrets
        # Use cryptographically secure random
        words = [secrets.choice(WORD_LIST) for _ in range(word_count)]
        return " ".join(words)
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password for storage"""
        return sha3_256(password + "alcacoin_salt")
    
    def create_new(self, password: str) -> tuple:
        """Create new wallet with seed phrase"""
        self.seed_phrase = self.generate_seed_phrase()
        self.password_hash = self.hash_password(password)
        
        # Generate keypair DETERMINISTICALLY from seed
        seed_hash = sha3_256(self.seed_phrase)
        keypair = generate_keypair(seed=bytes.fromhex(seed_hash))
        self.private_key = keypair.secret_key
        self.public_key = keypair.public_key
        self.address = get_address_from_public_key(self.public_key)
        
        return self.address, self.seed_phrase
    
    def import_from_seed(self, seed_phrase: str, password: str) -> str:
        """Import wallet from seed phrase - DETERMINISTIC"""
        self.seed_phrase = seed_phrase.strip().lower()
        self.password_hash = self.hash_password(password)
        
        # Generate keypair DETERMINISTICALLY from seed (same seed = same keys)
        seed_hash = sha3_256(self.seed_phrase)
        keypair = generate_keypair(seed=bytes.fromhex(seed_hash))
        self.private_key = keypair.secret_key
        self.public_key = keypair.public_key
        self.address = get_address_from_public_key(self.public_key)
        
        return self.address
    
    def verify_password(self, password: str) -> bool:
        """Verify password"""
        return self.hash_password(password) == self.password_hash
    
    def save_to_file(self, filename: str = WALLET_FILE):
        """Save wallet to encrypted file"""
        data = {
            'address': self.address,
            'password_hash': self.password_hash,
            # Note: In production, encrypt seed phrase with password
            'seed_encrypted': sha3_256(self.seed_phrase) if self.seed_phrase else None
        }
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"[Wallet] Saved to {filename}")
    
    def load_from_file(self, filename: str = WALLET_FILE) -> bool:
        """Load wallet from file"""
        if not os.path.exists(filename):
            return False
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            self.address = data.get('address')
            self.password_hash = data.get('password_hash')
            return True
        except:
            return False


def wallet_setup_wizard() -> tuple:
    """Interactive wallet setup - simplified, just ask for wallet address"""
    print("\n" + "="*60)
    print("MINER WALLET SETUP")
    print("="*60)
    print("\nMasukkan alamat wallet untuk menerima reward mining.")
    print("Alamat bisa didapat dari website: http://127.0.0.1:8080/wallet")
    print()
    
    address = input("Wallet address (alca1...): ").strip()
    
    if not address.startswith("alca1") or len(address) < 40:
        print("\nFormat alamat tidak valid!")
        print("Harus dimulai dengan 'alca1' dan minimal 40 karakter.")
        return None, None
    
    print(f"\nWallet address: {address}")
    print("Reward mining akan dikirim ke alamat ini.")
    
    try:
        with open(WALLET_FILE, 'w') as f:
            json.dump({'address': address}, f)
        print(f"Address disimpan ke {WALLET_FILE}")
    except:
        pass
    
    return address, None


class MinerState(Enum):
    IDLE = "idle"
    MINING = "mining"
    STOPPED = "stopped"

@dataclass 
class MiningStats:
    blocks_mined: int = 0
    total_rewards: int = 0
    total_hashes: int = 0
    current_hashrate: float = 0.0
    best_hashrate: float = 0.0
    uptime: float = 0.0
    current_difficulty: int = 1

class BitcoinStyleMiner:
    """
    Bitcoin-Style PoW Miner for AlcaCOIN
    
    Mining process:
    1. Get pending transactions
    2. Create block header
    3. Find nonce where SHA3-256(header + nonce) < target
    4. Submit block to network
    
    Difficulty adjusts automatically based on network hashrate
    """
    
    def __init__(
        self,
        miner_address: str,
        blockchain: Blockchain,
        num_threads: int = 1
    ):
        self.miner_address = miner_address
        self.blockchain = blockchain
        self.tx_pool = TransactionPool()
        self.num_threads = num_threads
        
        self.state = MinerState.IDLE
        self.stats = MiningStats()
        self.start_time = 0
        
        # PoW components
        self.pow_miner = PoWMiner(num_threads)
        self.difficulty_adjuster = DifficultyAdjuster()
        
        # Threading
        self._stop_event = threading.Event()
        self._mining_thread: Optional[threading.Thread] = None
    
    def start(self):
        """Start mining"""
        if self.state == MinerState.MINING:
            print("[Miner] Already mining")
            return
        
        print(f"\n{'='*60}")
        print(f"⛏️  AlcaCOIN Bitcoin-Style Miner")
        print(f"{'='*60}")
        print(f"  Address: {self.miner_address}")
        print(f"  Threads: {self.num_threads}")
        print(f"  Current Height: {self.blockchain.state.height}")
        print(f"  Difficulty: {self.blockchain.state.difficulty}")
        print(f"{'='*60}\n")
        
        self.state = MinerState.MINING
        self.start_time = time.time()
        self._stop_event.clear()
        
        self._mining_thread = threading.Thread(target=self._mining_loop, daemon=True)
        self._mining_thread.start()
        
        print("[Miner] Mining started! Looking for blocks...")
    
    def stop(self):
        """Stop mining"""
        if self.state != MinerState.MINING:
            return
        
        print("\n[Miner] Stopping...")
        self._stop_event.set()
        self.pow_miner.stop()
        self.state = MinerState.STOPPED
        
        if self._mining_thread:
            self._mining_thread.join(timeout=5)
        
        self.stats.uptime = time.time() - self.start_time
        self._print_final_stats()

    def _mining_loop(self):
        """Main mining loop"""
        while not self._stop_event.is_set():
            try:
                # Mine next block
                block = self._mine_block()
                
                if block and not self._stop_event.is_set():
                    # Add to blockchain
                    success, error = self.blockchain.add_block(block)
                    
                    if success:
                        reward = self.blockchain.get_block_reward(block.header.height)
                        self.stats.blocks_mined += 1
                        self.stats.total_rewards += reward
                        
                        # Check difficulty adjustment
                        if self.difficulty_adjuster.should_adjust(block.header.height):
                            self._adjust_difficulty()
                        
                        self._print_block_found(block, reward)
                    else:
                        print(f"[Miner] Block rejected: {error}")
                
            except Exception as e:
                print(f"[Miner] Error: {e}")
                time.sleep(1)
    
    def _mine_block(self) -> Optional[Block]:
        """Mine a single block using PoW"""
        latest = self.blockchain.get_latest_block()
        if not latest:
            return None
        
        # Get pending transactions
        pending_txs = self.tx_pool.get_pending(limit=1000)
        
        # Calculate merkle root
        if pending_txs:
            mr = merkle_root([tx.tx_hash for tx in pending_txs])
        else:
            mr = sha3_512("")
        
        # Prepare block header data
        version = 1
        prev_hash = latest.block_hash
        timestamp = int(time.time())
        difficulty = self.blockchain.state.difficulty
        height = latest.header.height + 1
        
        self.stats.current_difficulty = difficulty
        
        print(f"\n[Mining] Block {height}")
        print(f"  Difficulty: {difficulty}")
        target = ProofOfWork.calculate_target(difficulty)
        print(f"  Target: {target:064x}"[:40] + "...")
        print(f"  Searching for valid nonce...")
        
        # Mine with progress callback
        def on_progress(hashrate, attempts):
            self.stats.current_hashrate = hashrate
            if hashrate > self.stats.best_hashrate:
                self.stats.best_hashrate = hashrate
            print(f"\r  Hashrate: {self._format_hashrate(hashrate)} | Attempts: {attempts:,}", end="", flush=True)
        
        # Bitcoin-style mining: find nonce that makes block hash < target
        nonce = 0
        max_nonce = 2**32
        start_time = time.time()
        attempts = 0
        last_report = start_time
        
        while nonce < max_nonce:
            # Create block header with current nonce
            header = BlockHeader(
                version=version,
                height=height,
                timestamp=timestamp,
                previous_hash=prev_hash,
                merkle_root=mr,
                difficulty=difficulty,
                nonce=nonce,
                validator=self.miner_address
            )
            
            # Compute hash using the same method as validation
            block_hash = header.compute_hash()
            attempts += 1
            
            # Check if hash meets target (Bitcoin-style)
            hash_int = int(block_hash[:64], 16)  # Use first 256 bits
            if hash_int < target:
                # Found valid nonce!
                print()  # New line after progress
                self.stats.total_hashes += attempts
                
                block = Block(header=header, transactions=pending_txs)
                block.block_hash = block_hash
                return block
            
            nonce += 1
            
            # Progress report every second
            if time.time() - last_report >= 1.0:
                elapsed = time.time() - start_time
                hashrate = attempts / elapsed if elapsed > 0 else 0
                on_progress(hashrate, attempts)
                last_report = time.time()
        
        print()  # New line after progress
        return None
    
    def _adjust_difficulty(self):
        """Adjust difficulty based on recent block times"""
        # Get recent block timestamps
        recent_blocks = self.blockchain.chain[-11:]  # Last 11 blocks
        timestamps = [b.header.timestamp for b in recent_blocks]
        
        old_difficulty = self.blockchain.state.difficulty
        new_difficulty = self.difficulty_adjuster.calculate_next_difficulty(
            old_difficulty, timestamps
        )
        
        self.blockchain.state.difficulty = new_difficulty
        
        if new_difficulty != old_difficulty:
            change = "↑" if new_difficulty > old_difficulty else "↓"
            ratio = new_difficulty / old_difficulty
            print(f"\n[Difficulty] Adjusted: {old_difficulty} → {new_difficulty} ({change} {ratio:.2f}x)")
    
    def _print_block_found(self, block: Block, reward: int):
        """Print block found message"""
        print(f"\n{'='*60}")
        print(f"⛏️  BLOCK FOUND!")
        print(f"{'='*60}")
        print(f"  Height:     {block.header.height}")
        print(f"  Hash:       {block.block_hash[:32]}...")
        print(f"  Nonce:      {block.header.nonce:,}")
        print(f"  Difficulty: {block.header.difficulty}")
        print(f"  Reward:     {reward / 10**8} ALCA")
        print(f"  Time:       {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        print(f"  Total Blocks: {self.stats.blocks_mined}")
        print(f"  Total Rewards: {self.stats.total_rewards / 10**8} ALCA")
        print(f"{'='*60}\n")
    
    def _print_final_stats(self):
        """Print final mining statistics"""
        print(f"\n{'='*60}")
        print(f"Mining Session Complete")
        print(f"{'='*60}")
        print(f"  Blocks Mined:   {self.stats.blocks_mined}")
        print(f"  Total Rewards:  {self.stats.total_rewards / 10**8} ALCA")
        print(f"  Total Hashes:   {self.stats.total_hashes:,}")
        print(f"  Best Hashrate:  {self._format_hashrate(self.stats.best_hashrate)}")
        print(f"  Uptime:         {self._format_time(self.stats.uptime)}")
        print(f"{'='*60}\n")
    
    def _format_hashrate(self, h: float) -> str:
        """Format hashrate"""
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
    
    def _format_time(self, seconds: float) -> str:
        """Format time duration"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def get_stats(self) -> dict:
        """Get mining statistics"""
        return {
            'state': self.state.value,
            'blocks_mined': self.stats.blocks_mined,
            'total_rewards_alca': self.stats.total_rewards / 10**8,
            'total_hashes': self.stats.total_hashes,
            'current_hashrate': self._format_hashrate(self.stats.current_hashrate),
            'best_hashrate': self._format_hashrate(self.stats.best_hashrate),
            'current_difficulty': self.stats.current_difficulty,
            'uptime': self._format_time(time.time() - self.start_time if self.start_time else 0)
        }


def create_miner_address() -> str:
    """Create new miner address"""
    keypair = generate_keypair()
    return get_address_from_public_key(keypair.public_key)


class RemoteMiner:
    """
    Remote Miner - connects to AlcaCOIN API server
    Mines blocks and submits to server for rewards
    """
    
    def __init__(self, miner_address: str, api_url: str = DEFAULT_API_URL, num_threads: int = 1):
        self.miner_address = miner_address
        self.api_url = api_url.rstrip('/')
        self.num_threads = num_threads
        self.running = False
        self.stats = MiningStats()
        self.start_time = 0
        self._stop_event = threading.Event()
    
    def get_mining_info(self) -> dict:
        """Get current mining info from server"""
        try:
            resp = requests.get(f"{self.api_url}/api/mining/info", timeout=10)
            return resp.json()
        except Exception as e:
            print(f"[Error] Cannot connect to server: {e}")
            return None
    
    def submit_block(self, block_hash: str, nonce: int, height: int, difficulty: int) -> dict:
        """Submit mined block to server"""
        try:
            resp = requests.post(
                f"{self.api_url}/api/mining/submit",
                json={
                    'miner_address': self.miner_address,
                    'block_hash': block_hash,
                    'nonce': nonce,
                    'height': height,
                    'difficulty': difficulty
                },
                timeout=10
            )
            return resp.json()
        except Exception as e:
            print(f"[Error] Cannot submit block: {e}")
            return {'success': False, 'message': str(e)}
    
    def start(self):
        """Start remote mining"""
        print(f"\n{'='*60}")
        print(f"⛏️  AlcaCOIN Remote Miner")
        print(f"{'='*60}")
        print(f"  Server:  {self.api_url}")
        print(f"  Address: {self.miner_address}")
        print(f"  Threads: {self.num_threads}")
        
        # Test connection
        info = self.get_mining_info()
        if not info:
            print(f"\n❌ Cannot connect to server at {self.api_url}")
            print(f"   Make sure the website is running: python run.py website")
            return
        
        print(f"  Height:  {info.get('height', 0)}")
        print(f"  Difficulty: {info.get('difficulty', 1)}")
        print(f"{'='*60}\n")
        
        self.running = True
        self.start_time = time.time()
        self._stop_event.clear()
        
        print("[Miner] Connected! Starting mining...\n")
        self._mining_loop()
    
    def stop(self):
        """Stop mining"""
        self.running = False
        self._stop_event.set()
        print("\n[Miner] Stopped")
        self._print_stats()
    
    def _mining_loop(self):
        """Main mining loop"""
        while self.running and not self._stop_event.is_set():
            try:
                # Get current mining info
                info = self.get_mining_info()
                if not info:
                    print("[Miner] Lost connection, retrying in 5s...")
                    time.sleep(5)
                    continue
                
                height = info.get('height', 0) + 1
                difficulty = info.get('difficulty', 1)
                
                # Mine block
                block_hash, nonce = self._mine_block(height, difficulty)
                
                if block_hash and not self._stop_event.is_set():
                    # Submit to server
                    result = self.submit_block(block_hash, nonce, height, difficulty)
                    
                    if result.get('success'):
                        reward = result.get('reward', 0)
                        self.stats.blocks_mined += 1
                        self.stats.total_rewards += int(reward * 10**8)
                        
                        print(f"\n{'='*60}")
                        print(f"⛏️  BLOCK FOUND & ACCEPTED!")
                        print(f"{'='*60}")
                        print(f"  Height:  {height}")
                        print(f"  Hash:    {block_hash[:32]}...")
                        print(f"  Nonce:   {nonce:,}")
                        print(f"  Reward:  {reward} ALCA")
                        print(f"{'='*60}")
                        print(f"  Total Blocks: {self.stats.blocks_mined}")
                        print(f"  Total Rewards: {self.stats.total_rewards / 10**8} ALCA")
                        print(f"{'='*60}\n")
                    else:
                        print(f"\n[Miner] Block rejected: {result.get('message')}")
                
            except KeyboardInterrupt:
                self.stop()
                break
            except Exception as e:
                print(f"[Error] {e}")
                time.sleep(1)
    
    def _mine_block(self, height: int, difficulty: int) -> tuple:
        """Mine a single block"""
        print(f"[Mining] Block {height} | Difficulty: {difficulty}")
        
        target = ProofOfWork.calculate_target(difficulty)
        
        nonce = 0
        max_nonce = 2**32
        start_time = time.time()
        last_report = start_time
        
        # Create block data to hash
        prev_hash = sha3_256(f"block:{height-1}")
        timestamp = int(time.time())
        
        while nonce < max_nonce and not self._stop_event.is_set():
            # Create hash input
            data = f"{height}:{prev_hash}:{timestamp}:{self.miner_address}:{nonce}"
            block_hash = sha3_256(data)
            
            # Check if valid
            hash_int = int(block_hash[:64], 16)
            if hash_int < target:
                elapsed = time.time() - start_time
                hashrate = nonce / elapsed if elapsed > 0 else 0
                self.stats.total_hashes += nonce
                print(f"\r  Found! Hashrate: {self._format_hashrate(hashrate)}     ")
                return block_hash, nonce
            
            nonce += 1
            
            # Progress report
            if time.time() - last_report >= 1.0:
                elapsed = time.time() - start_time
                hashrate = nonce / elapsed if elapsed > 0 else 0
                self.stats.current_hashrate = hashrate
                if hashrate > self.stats.best_hashrate:
                    self.stats.best_hashrate = hashrate
                print(f"\r  Hashrate: {self._format_hashrate(hashrate)} | Attempts: {nonce:,}", end="", flush=True)
                last_report = time.time()
        
        return None, 0
    
    def _format_hashrate(self, h: float) -> str:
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
    
    def _print_stats(self):
        uptime = time.time() - self.start_time if self.start_time else 0
        print(f"\n{'='*60}")
        print(f"Mining Session Complete")
        print(f"{'='*60}")
        print(f"  Blocks Mined:  {self.stats.blocks_mined}")
        print(f"  Total Rewards: {self.stats.total_rewards / 10**8} ALCA")
        print(f"  Best Hashrate: {self._format_hashrate(self.stats.best_hashrate)}")
        print(f"{'='*60}\n")


def quick_pow_mine(blocks: int = 1, address: Optional[str] = None, threads: int = 1):
    """
    Quick PoW mining for testing
    
    Args:
        blocks: Number of blocks to mine
        address: Miner address (generates new if not provided)
        threads: Number of mining threads
    """
    if not address:
        address = create_miner_address()
        print(f"[Miner] Created address: {address}")
    
    blockchain = Blockchain()
    miner = BitcoinStyleMiner(address, blockchain, threads)
    
    print(f"\n[QuickMine] Mining {blocks} block(s) with PoW...")
    print(f"  Starting difficulty: {blockchain.state.difficulty}")
    
    mined = 0
    for i in range(blocks):
        block = miner._mine_block()
        if block:
            success, error = blockchain.add_block(block)
            if success:
                mined += 1
                reward = blockchain.get_block_reward(block.header.height)
                print(f"\n✓ Block {block.header.height} mined!")
                print(f"  Nonce: {block.header.nonce:,}")
                print(f"  Hash: {block.block_hash[:32]}...")
                print(f"  Reward: {reward / 10**8} ALCA")
                
                # Check difficulty adjustment
                if miner.difficulty_adjuster.should_adjust(block.header.height):
                    miner._adjust_difficulty()
    
    print(f"\n{'='*60}")
    print(f"Mining Complete!")
    print(f"  Blocks mined: {mined}")
    print(f"  Final height: {blockchain.state.height}")
    print(f"  Final difficulty: {blockchain.state.difficulty}")
    print(f"  Miner balance: {blockchain.get_balance(address) / 10**8} ALCA")
    print(f"{'='*60}\n")
    
    return blockchain, miner


def interactive_pow_mining(api_url: str = None, address: str = None):
    """Interactive PoW mining session"""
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
║                    ⛏️  BITCOIN-STYLE PoW MINER v1.0                           ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    # Wallet setup - if no address provided, run wallet wizard
    if not address:
        address, wallet = wallet_setup_wizard()
        if not address:
            print("\n❌ Wallet setup failed. Exiting...")
            return
    
    print(f"\n[Setup] Miner address: {address}")
    
    # Use remote or local mode
    if api_url:
        print(f"[Setup] Mode: REMOTE (connecting to {api_url})")
        miner = RemoteMiner(address, api_url)
        
        print("\nCommands:")
        print("  start     - Start mining (connect to server)")
        print("  stop      - Stop mining")
        print("  stats     - Show statistics")
        print("  quit      - Exit")
        print()
        
        while True:
            try:
                cmd = input("pow-miner> ").strip().lower()
                
                if cmd == "start":
                    miner.start()
                elif cmd == "stop":
                    miner.stop()
                elif cmd == "stats":
                    print(f"\n  Blocks: {miner.stats.blocks_mined}")
                    print(f"  Rewards: {miner.stats.total_rewards / 10**8} ALCA")
                    print(f"  Hashrate: {miner._format_hashrate(miner.stats.current_hashrate)}")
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
    else:
        # Local mode (original behavior)
        print(f"[Setup] Mode: LOCAL (standalone blockchain)")
        blockchain = Blockchain()
        print(f"[Setup] Blockchain at height {blockchain.state.height}")
        print(f"[Setup] Initial difficulty: {blockchain.state.difficulty}")
        
        miner = BitcoinStyleMiner(address, blockchain, num_threads=1)
        
        print("\nCommands:")
        print("  start     - Start continuous mining")
        print("  stop      - Stop mining")
        print("  mine N    - Mine N blocks")
        print("  stats     - Show statistics")
        print("  diff      - Show current difficulty")
        print("  balance   - Show balance")
        print("  quit      - Exit")
        print()
        
        while True:
            try:
                cmd = input("pow-miner> ").strip().lower()
                
                if cmd == "start":
                    miner.start()
                elif cmd == "stop":
                    miner.stop()
                elif cmd.startswith("mine"):
                    parts = cmd.split()
                    n = int(parts[1]) if len(parts) > 1 else 1
                    for _ in range(n):
                        block = miner._mine_block()
                        if block:
                            success, _ = blockchain.add_block(block)
                            if success:
                                reward = blockchain.get_block_reward(block.header.height)
                                miner.stats.blocks_mined += 1
                                miner.stats.total_rewards += reward
                                if miner.difficulty_adjuster.should_adjust(block.header.height):
                                    miner._adjust_difficulty()
                elif cmd == "stats":
                    stats = miner.get_stats()
                    print(f"\n  State: {stats['state']}")
                    print(f"  Blocks: {stats['blocks_mined']}")
                    print(f"  Rewards: {stats['total_rewards_alca']} ALCA")
                    print(f"  Hashrate: {stats['current_hashrate']}")
                    print(f"  Difficulty: {stats['current_difficulty']}")
                elif cmd == "diff":
                    print(f"  Current difficulty: {blockchain.state.difficulty}")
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
    
    parser = argparse.ArgumentParser(
        description="AlcaCOIN Bitcoin-Style PoW Miner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Mine locally (standalone)
  python pow_miner.py
  
  # Mine and connect to server (rewards go to website wallet)
  python pow_miner.py --server http://localhost:8080
  
  # Mine with specific wallet address
  python pow_miner.py --server http://localhost:8080 --address alca1xxx...
  
  # Quick mine N blocks locally
  python pow_miner.py --quick 5
        """
    )
    parser.add_argument("--quick", "-q", type=int, help="Quick mine N blocks (local only)")
    parser.add_argument("--address", "-a", help="Miner wallet address")
    parser.add_argument("--threads", "-t", type=int, default=1, help="Number of threads")
    parser.add_argument("--server", "-s", help="API server URL (e.g. http://localhost:8080)")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    
    args = parser.parse_args()
    
    if args.quick:
        quick_pow_mine(args.quick, args.address, args.threads)
    else:
        # Default to localhost if --server flag used without URL
        api_url = args.server if args.server else None
        interactive_pow_mining(api_url=api_url, address=args.address)
