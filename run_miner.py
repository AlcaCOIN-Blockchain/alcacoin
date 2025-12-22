#!/usr/bin/env python3
"""
AlcaCOIN Miner
Simple Bitcoin-style miner with P2P
"""
import asyncio
import argparse
import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.blockchain import Blockchain
from core.block import Block, BlockHeader
from core.storage import BlockchainStorage
from consensus.pow import ProofOfWork
from crypto.hash import sha3_256, sha3_512
from crypto.dilithium import generate_keypair, get_address_from_public_key
from crypto.mnemonic import generate_mnemonic, mnemonic_to_seed, validate_mnemonic
from network.p2p_node import P2PNode, DEFAULT_PORT


WALLET_FILE = 'miner_wallet.json'

# Default seeds (update for mainnet)
DEFAULT_SEEDS = []


def get_or_create_wallet() -> tuple:
    """Get existing wallet or create new one with BIP39 seed phrase"""
    from core.wallet_registry import get_registry
    registry = get_registry()
    
    # Check existing wallet
    if os.path.exists(WALLET_FILE):
        try:
            with open(WALLET_FILE, 'r') as f:
                data = json.load(f)
                addr = data.get('address')
                seed = data.get('seed_phrase')
                name = data.get('name')
                if addr and seed and name:
                    # Make sure it's registered
                    if not registry.is_registered(addr):
                        registry.register(addr, name, is_miner=True)
                    print(f"[Wallet] Loaded: {name} ({addr})")
                    return addr, seed, name
        except:
            pass
    
    # Create new wallet - MUST have name first!
    print("\n" + "="*70)
    print("🔐 CREATE NEW MINER WALLET")
    print("="*70)
    print("\n⚠️  You must create a wallet with a username before mining!")
    print("   This name will be displayed on the rich list.\n")
    
    # Get wallet name
    while True:
        name = input("Enter wallet name (e.g., 'MyMiner', 'CryptoKing'): ").strip()
        
        if not name:
            print("❌ Name cannot be empty!")
            continue
        
        if len(name) < 3:
            print("❌ Name must be at least 3 characters!")
            continue
        
        if len(name) > 20:
            print("❌ Name must be 20 characters or less!")
            continue
        
        if not name.replace('_', '').replace('-', '').isalnum():
            print("❌ Name can only contain letters, numbers, _ and -")
            continue
        
        if registry.name_exists(name):
            print(f"❌ Name '{name}' is already taken! Choose another.")
            continue
        
        break
    
    # Generate wallet
    seed_phrase = generate_mnemonic(256)  # 24 words
    seed_bytes = mnemonic_to_seed(seed_phrase)
    
    keypair = generate_keypair(seed_bytes[:32])
    address = get_address_from_public_key(keypair.public_key)
    
    # Register wallet
    registry.register(address, name, is_miner=True)
    
    # Save wallet file
    with open(WALLET_FILE, 'w') as f:
        json.dump({
            'name': name,
            'address': address,
            'seed_phrase': seed_phrase,
            'created': time.time(),
            'broadcast_pending': True  # Flag to broadcast when P2P connects
        }, f, indent=2)
    
    print(f"\n✅ Wallet Created!")
    print(f"   Name:    {name}")
    print(f"   Address: {address}")
    print(f"\n🔑 SEED PHRASE (SAVE THIS!):")
    print("="*70)
    words = seed_phrase.split()
    for i in range(0, 24, 4):
        print(f"  {i+1:2d}. {words[i]:12s}  {i+2:2d}. {words[i+1]:12s}  {i+3:2d}. {words[i+2]:12s}  {i+4:2d}. {words[i+3]:12s}")
    print("="*70)
    print("\n⚠️  IMPORTANT:")
    print("   - Write down these 24 words on paper")
    print("   - Keep them safe and private")
    print("   - You can import this wallet to website/apps using these words")
    print("   - Saved to: miner_wallet.json")
    print("="*70 + "\n")
    
    input("Press ENTER to continue mining...")
    
    return address, seed_phrase, name


class Miner:
    """
    Bitcoin-style PoW Miner with P2P
    """
    
    def __init__(
        self,
        address: str,
        name: str = "",
        port: int = 26261,
        seeds: list = None,
        data_dir: str = './data'
    ):
        self.address = address
        self.name = name  # Miner display name for on-chain registration
        self.port = port
        self.data_dir = data_dir
        
        # Storage & Blockchain
        self.storage = BlockchainStorage(data_dir)
        self.blockchain = Blockchain()
        self._load_blockchain()
        
        # P2P
        self.p2p = P2PNode(port=port, seed_nodes=seeds or [], data_dir=data_dir)
        self.p2p.blockchain = self.blockchain
        self.p2p.on_new_block = self._on_peer_block
        
        # Mining state
        self.running = False
        self.mining = False
        self.current_height = 0
        self.restart_mining = False
        
        # Stats
        self.blocks_mined = 0
        self.total_rewards = 0
        self.start_time = 0
        self.hashrate = 0
    
    def _load_blockchain(self):
        """Load blockchain from disk with PoW validation and balance rebuild"""
        from core.block import Block
        from consensus.pow import ProofOfWork
        
        # Load blocks starting from height 1 (genesis is already in memory)
        height = 1
        loaded = 0
        
        while True:
            block_data = self.storage.load_block(height)
            if block_data is None:
                break
            
            try:
                block = Block.from_dict(block_data)
                
                # Validate PoW before accepting
                target = ProofOfWork.calculate_target(block.header.difficulty)
                hash_int = int(block.block_hash[:64], 16)
                
                if hash_int >= target:
                    print(f"[Miner] Block {height} failed PoW validation, stopping load")
                    break
                
                self.blockchain.chain.append(block)
                self.blockchain.block_index[block.block_hash] = block
                self.blockchain.height_index[block.header.height] = block
                self.blockchain.state.height = block.header.height
                
                # Rebuild miner balance from block rewards
                block_reward = self.blockchain.get_block_reward(block.header.height)
                validator = self.blockchain.get_account(block.header.validator)
                validator.balance += block_reward
                
                loaded += 1
                height += 1
            except Exception as e:
                print(f"[Miner] Error loading block {height}: {e}")
                break
        
        if loaded > 0:
            print(f"[Miner] Loaded {loaded} blocks from disk (PoW validated)")
        
        # Load state
        state = self.storage.load_state()
        if state:
            self.blockchain.state.difficulty = state.get('difficulty', 1)
    
    def _save_block(self, block):
        """Save block to disk"""
        self.storage.save_block(block)
        self.storage.save_state({
            'height': self.blockchain.state.height,
            'difficulty': self.blockchain.state.difficulty
        })
    
    def _on_peer_block(self, block):
        """Called when block received from peer"""
        self._save_block(block)
        
        # Restart mining if we were mining same height
        if self.current_height == block.header.height:
            print(f"\n[Miner] Block {block.header.height} found by peer, restarting...")
            self.restart_mining = True
    
    async def start(self):
        """Start miner"""
        self.running = True
        self.start_time = time.time()
        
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
║                              ⛏️  MINER                                        ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
        """)
        
        print(f"  Address:    {self.address}")
        print(f"  P2P Port:   {self.port}")
        print(f"  Height:     {self.blockchain.state.height}")
        print(f"  Difficulty: {self.blockchain.state.difficulty}")
        print()
        
        # Start P2P in background
        asyncio.create_task(self._run_p2p())
        
        # Wait for P2P to start and connect
        await asyncio.sleep(2)
        
        # Broadcast wallet registration if pending
        await self._broadcast_wallet_if_pending()
        
        # Start mining
        await self._mine_loop()
    
    async def _broadcast_wallet_if_pending(self):
        """Broadcast wallet registration to network if not yet broadcasted"""
        try:
            if os.path.exists(WALLET_FILE):
                with open(WALLET_FILE, 'r') as f:
                    data = json.load(f)
                
                if data.get('broadcast_pending'):
                    name = data.get('name')
                    address = data.get('address')
                    
                    if name and address and self.p2p.get_peer_count() > 0:
                        await self.p2p.broadcast_wallet_registration(address, name, is_miner=True)
                        
                        # Mark as broadcasted
                        data['broadcast_pending'] = False
                        with open(WALLET_FILE, 'w') as f:
                            json.dump(data, f, indent=2)
                        
                        print(f"[Wallet] Registration broadcasted to network: {name}")
        except Exception as e:
            print(f"[Wallet] Error broadcasting registration: {e}")
    
    async def _run_p2p(self):
        """Run P2P node"""
        try:
            self.p2p.server = await asyncio.start_server(
                self.p2p._handle_connection,
                self.p2p.host,
                self.p2p.port
            )
            self.p2p.running = True
            
            print(f"[P2P] Listening on port {self.port}")
            
            await self.p2p._connect_to_seeds()
            asyncio.create_task(self.p2p._peer_maintenance())
            asyncio.create_task(self.p2p._ping_peers())
            
        except Exception as e:
            print(f"[P2P] Error: {e}")
    
    async def _mine_loop(self):
        """Main mining loop"""
        print("[Miner] Starting mining...")
        print("  Press Ctrl+C to stop\n")
        
        while self.running:
            try:
                block = await self._mine_block()
                
                if block:
                    # Add to blockchain
                    success, error = self.blockchain.add_block(block)
                    
                    if success:
                        reward = self.blockchain.get_block_reward(block.header.height)
                        self.blocks_mined += 1
                        self.total_rewards += reward
                        
                        # Save to disk
                        self._save_block(block)
                        
                        # Print success
                        self._print_block_found(block, reward)
                        
                        # Broadcast to network
                        await self.p2p.broadcast_block(block)
                    else:
                        print(f"[Miner] Block rejected: {error}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Miner] Error: {e}")
                await asyncio.sleep(1)
    
    async def _mine_block(self):
        """Mine single block - Bitcoin style with transactions"""
        latest = self.blockchain.get_latest_block()
        if not latest:
            return None
        
        height = latest.header.height + 1
        self.current_height = height
        difficulty = self.blockchain.state.difficulty
        
        peers = self.p2p.get_peer_count()
        mempool_size = len(self.p2p.mempool)
        print(f"\n[Mining] Block {height} | Diff: {difficulty} | Peers: {peers} | Mempool: {mempool_size}")
        
        # Get transactions from mempool (like Bitcoin)
        pending_txs = list(self.p2p.mempool.values())[:100]  # Max 100 TX per block
        
        # Prepare block
        prev_hash = latest.block_hash
        timestamp = int(time.time())
        
        # Calculate merkle root from transactions
        if pending_txs:
            tx_hashes = [tx.get('tx_hash', '') for tx in pending_txs]
            merkle = sha3_512(''.join(tx_hashes))
        else:
            merkle = sha3_512("")
        
        target = ProofOfWork.calculate_target(difficulty)
        
        # Mine
        self.restart_mining = False
        nonce = 0
        start = time.time()
        last_report = start
        
        while nonce < 2**32 and not self.restart_mining:
            header = BlockHeader(
                version=1,
                height=height,
                timestamp=timestamp,
                previous_hash=prev_hash,
                merkle_root=merkle,
                difficulty=difficulty,
                nonce=nonce,
                validator=self.address,
                validator_name=self.name  # On-chain name registration
            )
            
            block_hash = header.compute_hash()
            hash_int = int(block_hash[:64], 16)
            
            if hash_int < target:
                # Found!
                block = Block(header=header, transactions=[])
                block.block_hash = block_hash
                
                # Remove mined TXs from mempool
                for tx in pending_txs:
                    tx_hash = tx.get('tx_hash')
                    if tx_hash and tx_hash in self.p2p.mempool:
                        del self.p2p.mempool[tx_hash]
                
                return block
            
            nonce += 1
            
            # Progress
            if time.time() - last_report >= 1.0:
                elapsed = time.time() - start
                self.hashrate = nonce / elapsed if elapsed > 0 else 0
                print(f"\r  {self._fmt_hashrate(self.hashrate)} | Nonce: {nonce:,}", end="", flush=True)
                last_report = time.time()
                await asyncio.sleep(0)  # Yield to other tasks
        
        print()
        return None
    
    def _print_block_found(self, block, reward):
        """Print block found"""
        print(f"\n{'='*60}")
        print(f"⛏️  BLOCK FOUND!")
        print(f"{'='*60}")
        print(f"  Height:  {block.header.height}")
        print(f"  Hash:    {block.block_hash[:32]}...")
        print(f"  Nonce:   {block.header.nonce:,}")
        print(f"  Reward:  {reward / 10**8} ALCA")
        print(f"  Peers:   {self.p2p.get_peer_count()}")
        print(f"{'='*60}")
        print(f"  Total: {self.blocks_mined} blocks | {self.total_rewards / 10**8} ALCA")
        print(f"{'='*60}\n")
    
    def _fmt_hashrate(self, h):
        """Format hashrate"""
        if h >= 1e9: return f"{h/1e9:.2f} GH/s"
        if h >= 1e6: return f"{h/1e6:.2f} MH/s"
        if h >= 1e3: return f"{h/1e3:.2f} KH/s"
        return f"{h:.2f} H/s"
    
    def stop(self):
        """Stop miner"""
        print("\n[Miner] Stopping...")
        self.running = False
        
        uptime = time.time() - self.start_time
        print(f"\n{'='*60}")
        print(f"Session Complete")
        print(f"{'='*60}")
        print(f"  Blocks: {self.blocks_mined}")
        print(f"  Rewards: {self.total_rewards / 10**8} ALCA")
        print(f"  Uptime: {int(uptime//3600)}h {int((uptime%3600)//60)}m")
        print(f"{'='*60}\n")


async def main():
    parser = argparse.ArgumentParser(description='AlcaCOIN Miner')
    parser.add_argument('--address', '-a', help='Wallet address')
    parser.add_argument('--seed', '-s', help='Import from seed phrase (24 words in quotes)')
    parser.add_argument('--port', '-p', type=int, default=26261, help='P2P port')
    parser.add_argument('--connect', '-c', nargs='*', default=[], help='Seed nodes')
    parser.add_argument('--data', '-d', default='./data', help='Data directory')
    
    args = parser.parse_args()
    
    # Get wallet
    if args.seed:
        # Import from seed phrase - still need name!
        if not validate_mnemonic(args.seed):
            print("[Error] Invalid seed phrase")
            return
        
        from core.wallet_registry import get_registry
        registry = get_registry()
        
        seed_bytes = mnemonic_to_seed(args.seed)
        keypair = generate_keypair(seed_bytes[:32])
        address = get_address_from_public_key(keypair.public_key)
        
        # Check if already registered
        if not registry.is_registered(address):
            print(f"\n[Wallet] Address: {address}")
            print("⚠️  This wallet is not registered. You need a name to mine.")
            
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
        else:
            name = registry.get_name(address)
        
        print(f"[Wallet] Imported: {name} ({address})")
        
    elif args.address:
        # Using existing address - must be registered
        from core.wallet_registry import get_registry
        registry = get_registry()
        
        address = args.address
        if not registry.is_registered(address):
            print(f"\n⚠️  Address {address} is not registered!")
            print("   You must register with a name before mining.")
            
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
        else:
            name = registry.get_name(address)
            print(f"[Wallet] Using: {name} ({address})")
    else:
        address, seed_phrase, name = get_or_create_wallet()
    
    # Parse seeds
    seeds = []
    for s in args.connect:
        if ':' in s:
            h, p = s.rsplit(':', 1)
            seeds.append((h, int(p)))
        else:
            seeds.append((s, 26260))
    
    # Create miner
    miner = Miner(
        address=address,
        name=name,
        port=args.port,
        seeds=seeds,
        data_dir=args.data
    )
    
    try:
        await miner.start()
    except KeyboardInterrupt:
        miner.stop()


if __name__ == '__main__':
    asyncio.run(main())
