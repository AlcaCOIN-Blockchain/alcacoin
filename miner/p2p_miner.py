"""
AlcaCOIN P2P Miner
Bitcoin-style miner that connects to P2P network
No central server needed!
"""
import asyncio
import time
import threading
import os
import sys
import json
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.blockchain import Blockchain
from core.block import Block, BlockHeader
from consensus.pow import ProofOfWork
from crypto.hash import sha3_256, sha3_512, merkle_root
from crypto.dilithium import generate_keypair, get_address_from_public_key
from network.p2p_node import P2PNode, DEFAULT_PORT


# ============================================
# CONFIGURATION
# ============================================
WALLET_FILE = "miner_wallet.json"
DEFAULT_SEEDS = [
    # Add your seed nodes here
    # ("seed1.alcacoin.io", 26260),
    # ("seed2.alcacoin.io", 26260),
]


class MinerState(Enum):
    IDLE = "idle"
    SYNCING = "syncing"
    MINING = "mining"
    STOPPED = "stopped"


@dataclass
class MiningStats:
    blocks_mined: int = 0
    total_rewards: int = 0
    total_hashes: int = 0
    current_hashrate: float = 0.0
    best_hashrate: float = 0.0
    start_time: float = 0


class P2PMiner:
    """
    P2P Miner for AlcaCOIN
    
    - Connects to P2P network
    - Syncs blockchain from peers
    - Mines blocks locally
    - Broadcasts found blocks to network
    
    No central server needed!
    """
    
    def __init__(
        self,
        miner_address: str,
        listen_port: int = DEFAULT_PORT,
        seed_nodes: List[tuple] = None,
        num_threads: int = 1
    ):
        self.miner_address = miner_address
        self.num_threads = num_threads
        self.state = MinerState.IDLE
        self.stats = MiningStats()
        
        # Blockchain (local copy)
        self.blockchain = Blockchain()
        
        # P2P Node
        self.node = P2PNode(
            port=listen_port,
            seed_nodes=seed_nodes or DEFAULT_SEEDS
        )
        self.node.blockchain = self.blockchain
        self.node.on_new_block = self._on_new_block
        
        # Mining control
        self._stop_mining = threading.Event()
        self._mining_thread: Optional[threading.Thread] = None
        self._current_block_height = 0
        
        # Event loop
        self._loop = None
    
    def _on_new_block(self, block: Block):
        """Called when new block received from network"""
        print(f"\n[Network] Received block {block.header.height} from peer")
        
        # If we're mining the same height, restart mining
        if self._current_block_height == block.header.height:
            print("[Miner] Block already found by peer, restarting...")
            self._restart_mining()
    
    def _restart_mining(self):
        """Restart mining for next block"""
        self._stop_mining.set()
    
    async def start(self):
        """Start the P2P miner"""
        print(f"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                                                                               ║
║     █████╗ ██╗      ██████╗ █████╗  ██████╗ ██████╗ ██╗███╗   ██╗            ║
║    ██╔══██╗██║     ██╔════╝██╔══██╗██╔════╝██╔═══██╗██║████╗  ██║            ║
║    ███████║██║     ██║     ███████║██║     ██║   ██║██║██╔██╗ ██║            ║
║    ██╔══██║██║     ██║     ██╔══██║██║     ██║   ██║██║██║╚██╗██║            ║
║    ██║  ██║███████╗╚██████╗██║  ██║╚██████╗╚██████╔╝██║██║ ╚████║            ║
║    ╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝            ║
║                                                                               ║
║                       ⛏️  P2P MINER v1.0                                      ║
║                    Decentralized Bitcoin-Style Mining                         ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
        """)
        
        print(f"  Address: {self.miner_address}")
        print(f"  Port:    {self.node.port}")
        print(f"  Threads: {self.num_threads}")
        print(f"  Height:  {self.blockchain.state.height}")
        print()
        
        self._loop = asyncio.get_event_loop()
        self.stats.start_time = time.time()
        
        # Start P2P node in background
        asyncio.create_task(self._run_node())
        
        # Wait for peers
        await self._wait_for_peers()
        
        # Sync blockchain
        await self._sync_blockchain()
        
        # Broadcast wallet registration if pending
        await self._broadcast_wallet_if_pending()
        
        # Start mining
        self.state = MinerState.MINING
        await self._mining_loop()
    
    async def _broadcast_wallet_if_pending(self):
        """Broadcast wallet registration to network if not yet broadcasted"""
        try:
            if os.path.exists(WALLET_FILE):
                with open(WALLET_FILE, 'r') as f:
                    data = json.load(f)
                
                if data.get('broadcast_pending'):
                    name = data.get('name')
                    address = data.get('address')
                    
                    if name and address and self.node.get_peer_count() > 0:
                        await self.node.broadcast_wallet_registration(address, name, is_miner=True)
                        
                        # Mark as broadcasted
                        data['broadcast_pending'] = False
                        with open(WALLET_FILE, 'w') as f:
                            json.dump(data, f, indent=2)
                        
                        print(f"[Wallet] Registration broadcasted to network: {name}")
        except Exception as e:
            print(f"[Wallet] Error broadcasting registration: {e}")
    
    async def _run_node(self):
        """Run P2P node"""
        try:
            self.node.server = await asyncio.start_server(
                self.node._handle_connection,
                self.node.host,
                self.node.port
            )
            
            print(f"[P2P] Listening on port {self.node.port}")
            self.node.running = True
            
            # Connect to seeds
            await self.node._connect_to_seeds()
            
            # Start maintenance tasks
            asyncio.create_task(self.node._peer_maintenance())
            asyncio.create_task(self.node._ping_peers())
            
        except Exception as e:
            print(f"[P2P] Error starting node: {e}")
    
    async def _wait_for_peers(self):
        """Wait for peer connections"""
        print("[P2P] Connecting to network...")
        
        for i in range(30):  # Wait up to 30 seconds
            await asyncio.sleep(1)
            peers = self.node.get_peer_count()
            
            if peers > 0:
                print(f"[P2P] Connected to {peers} peer(s)")
                return
            
            if i % 5 == 0:
                print(f"[P2P] Waiting for peers... ({i}s)")
        
        print("[P2P] No peers found. Mining in solo mode.")
    
    async def _sync_blockchain(self):
        """Sync blockchain from peers"""
        self.state = MinerState.SYNCING
        
        peers = self.node.get_peers()
        if not peers:
            print("[Sync] No peers, using local blockchain")
            return
        
        # Find peer with highest height
        best_peer = max(peers, key=lambda p: p['height'])
        
        if best_peer['height'] > self.blockchain.state.height:
            print(f"[Sync] Syncing from height {self.blockchain.state.height} to {best_peer['height']}")
            
            # Request blocks
            for peer in self.node.peers.values():
                if peer.handshake_complete:
                    await self.node._request_blocks(peer)
                    break
            
            # Wait for sync
            await asyncio.sleep(5)
        
        print(f"[Sync] Blockchain at height {self.blockchain.state.height}")

    
    async def _mining_loop(self):
        """Main mining loop"""
        print("\n[Miner] Starting mining...")
        print("  Press Ctrl+C to stop\n")
        
        while self.state == MinerState.MINING:
            try:
                # Mine next block
                block = await self._mine_block()
                
                if block:
                    # Add to our blockchain
                    success, error = self.blockchain.add_block(block)
                    
                    if success:
                        reward = self.blockchain.get_block_reward(block.header.height)
                        self.stats.blocks_mined += 1
                        self.stats.total_rewards += reward
                        
                        self._print_block_found(block, reward)
                        
                        # Broadcast to network
                        await self.node.broadcast_block(block)
                    else:
                        print(f"[Miner] Block rejected: {error}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Miner] Error: {e}")
                await asyncio.sleep(1)
    
    async def _mine_block(self) -> Optional[Block]:
        """Mine a single block"""
        latest = self.blockchain.get_latest_block()
        if not latest:
            return None
        
        height = latest.header.height + 1
        self._current_block_height = height
        difficulty = self.blockchain.state.difficulty
        
        print(f"\n[Mining] Block {height} | Difficulty: {difficulty} | Peers: {self.node.get_peer_count()}")
        
        # Prepare block data
        prev_hash = latest.block_hash
        timestamp = int(time.time())
        mr = sha3_512("")  # Empty merkle root for now
        
        target = ProofOfWork.calculate_target(difficulty)
        
        # Mining loop
        self._stop_mining.clear()
        nonce = 0
        max_nonce = 2**32
        start_time = time.time()
        last_report = start_time
        
        while nonce < max_nonce and not self._stop_mining.is_set():
            # Create block header
            header = BlockHeader(
                version=1,
                height=height,
                timestamp=timestamp,
                previous_hash=prev_hash,
                merkle_root=mr,
                difficulty=difficulty,
                nonce=nonce,
                validator=self.miner_address
            )
            
            # Compute hash
            block_hash = header.compute_hash()
            
            # Check if valid
            hash_int = int(block_hash[:64], 16)
            if hash_int < target:
                # Found!
                self.stats.total_hashes += nonce
                block = Block(header=header, transactions=[])
                block.block_hash = block_hash
                return block
            
            nonce += 1
            
            # Progress report
            if time.time() - last_report >= 1.0:
                elapsed = time.time() - start_time
                hashrate = nonce / elapsed if elapsed > 0 else 0
                self.stats.current_hashrate = hashrate
                if hashrate > self.stats.best_hashrate:
                    self.stats.best_hashrate = hashrate
                
                print(f"\r  Hashrate: {self._format_hashrate(hashrate)} | Nonce: {nonce:,}", end="", flush=True)
                last_report = time.time()
                
                # Allow async tasks to run
                await asyncio.sleep(0)
        
        print()
        return None
    
    def _print_block_found(self, block: Block, reward: int):
        """Print block found message"""
        print(f"\n{'='*60}")
        print(f"⛏️  BLOCK FOUND!")
        print(f"{'='*60}")
        print(f"  Height:     {block.header.height}")
        print(f"  Hash:       {block.block_hash[:32]}...")
        print(f"  Nonce:      {block.header.nonce:,}")
        print(f"  Reward:     {reward / 10**8} ALCA")
        print(f"  Peers:      {self.node.get_peer_count()}")
        print(f"{'='*60}")
        print(f"  Total Blocks: {self.stats.blocks_mined}")
        print(f"  Total Rewards: {self.stats.total_rewards / 10**8} ALCA")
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
    
    def stop(self):
        """Stop mining"""
        print("\n[Miner] Stopping...")
        self.state = MinerState.STOPPED
        self._stop_mining.set()
        
        uptime = time.time() - self.stats.start_time
        
        print(f"\n{'='*60}")
        print(f"Mining Session Complete")
        print(f"{'='*60}")
        print(f"  Blocks Mined:  {self.stats.blocks_mined}")
        print(f"  Total Rewards: {self.stats.total_rewards / 10**8} ALCA")
        print(f"  Best Hashrate: {self._format_hashrate(self.stats.best_hashrate)}")
        print(f"  Uptime:        {int(uptime // 3600)}h {int((uptime % 3600) // 60)}m")
        print(f"{'='*60}\n")


# ============================================
# WALLET HELPERS
# ============================================

def load_or_create_wallet() -> tuple:
    """Load existing wallet or create new one with name"""
    from core.wallet_registry import get_registry
    registry = get_registry()
    
    if os.path.exists(WALLET_FILE):
        try:
            with open(WALLET_FILE, 'r') as f:
                data = json.load(f)
                addr = data.get('address')
                name = data.get('name')
                if addr and name:
                    if not registry.is_registered(addr):
                        registry.register(addr, name, is_miner=True)
                    return addr, name
        except:
            pass
    
    # Create new wallet - MUST have name first!
    print("\n" + "="*60)
    print("🔐 CREATE NEW MINER WALLET")
    print("="*60)
    print("\n⚠️  You must create a wallet with a username before mining!")
    
    while True:
        name = input("Enter wallet name: ").strip()
        if not name or len(name) < 3:
            print("❌ Name must be at least 3 characters!")
            continue
        if len(name) > 20:
            print("❌ Name must be 20 characters or less!")
            continue
        if registry.name_exists(name):
            print(f"❌ Name '{name}' is already taken!")
            continue
        break
    
    keypair = generate_keypair()
    address = get_address_from_public_key(keypair.public_key)
    
    registry.register(address, name, is_miner=True)
    
    with open(WALLET_FILE, 'w') as f:
        json.dump({
            'address': address, 
            'name': name,
            'broadcast_pending': True  # Flag to broadcast when P2P connects
        }, f)
    
    print(f"\n✅ Wallet Created!")
    print(f"   Name:    {name}")
    print(f"   Address: {address}")
    print(f"   Saved to {WALLET_FILE}")
    
    return address, name


def wallet_setup() -> tuple:
    """Interactive wallet setup"""
    from core.wallet_registry import get_registry
    registry = get_registry()
    
    print("\n" + "="*60)
    print("MINER WALLET SETUP")
    print("="*60)
    
    if os.path.exists(WALLET_FILE):
        with open(WALLET_FILE, 'r') as f:
            data = json.load(f)
            existing = data.get('address')
            name = data.get('name', '')
        
        if existing and name:
            print(f"\nExisting wallet found:")
            print(f"  Name:    {name}")
            print(f"  Address: {existing}")
            choice = input("Use this wallet? (Y/n): ").strip().lower()
            
            if choice != 'n':
                if not registry.is_registered(existing):
                    registry.register(existing, name, is_miner=True)
                return existing, name
    
    print("\nOptions:")
    print("  1. Create new wallet")
    print("  2. Enter existing address")
    
    choice = input("\nChoice (1/2): ").strip()
    
    if choice == '2':
        address = input("Enter wallet address (alca1...): ").strip()
        if not address.startswith('alca1'):
            print("Invalid address!")
            return wallet_setup()
        
        # Must have name
        if not registry.is_registered(address):
            while True:
                name = input("Enter wallet name: ").strip()
                if not name or len(name) < 3:
                    print("❌ Name must be at least 3 characters!")
                    continue
                if registry.name_exists(name):
                    print(f"❌ Name '{name}' is already taken!")
                    continue
                break
            registry.register(address, name, is_miner=True)
        else:
            name = registry.get_name(address)
    else:
        return load_or_create_wallet()
    
    with open(WALLET_FILE, 'w') as f:
        json.dump({'address': address, 'name': name}, f)
    
    print(f"Saved to {WALLET_FILE}")
    return address, name


# ============================================
# MAIN
# ============================================

async def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='AlcaCOIN P2P Miner')
    parser.add_argument('--address', '-a', help='Miner wallet address')
    parser.add_argument('--port', '-p', type=int, default=DEFAULT_PORT, help='P2P listen port')
    parser.add_argument('--seeds', '-s', nargs='*', help='Seed nodes (host:port)')
    parser.add_argument('--threads', '-t', type=int, default=1, help='Mining threads')
    
    args = parser.parse_args()
    
    # Get wallet address
    address = args.address
    if not address:
        address, name = wallet_setup()
    else:
        # Validate address is registered
        from core.wallet_registry import get_registry
        registry = get_registry()
        if not registry.is_registered(address):
            print(f"\n⚠️  Address {address} is not registered!")
            while True:
                name = input("Enter wallet name: ").strip()
                if not name or len(name) < 3:
                    print("❌ Name must be at least 3 characters!")
                    continue
                if registry.name_exists(name):
                    print(f"❌ Name '{name}' is already taken!")
                    continue
                break
            registry.register(address, name, is_miner=True)
            print(f"✅ Registered as: {name}")
    
    # Parse seed nodes
    seeds = []
    if args.seeds:
        for s in args.seeds:
            if ':' in s:
                h, p = s.split(':')
                seeds.append((h, int(p)))
            else:
                seeds.append((s, DEFAULT_PORT))
    
    # Create and start miner
    miner = P2PMiner(
        miner_address=address,
        listen_port=args.port,
        seed_nodes=seeds,
        num_threads=args.threads
    )
    
    try:
        await miner.start()
    except KeyboardInterrupt:
        miner.stop()


def run():
    """Run the P2P miner"""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBye!")


if __name__ == '__main__':
    run()
