#!/usr/bin/env python3
"""
AlcaCOIN Full Node
Run a complete P2P node like Bitcoin Core
"""
import asyncio
import argparse
import os
import sys
import json
import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.blockchain import Blockchain
from core.storage import BlockchainStorage
from network.p2p_node import P2PNode, SeedNode, DEFAULT_PORT


# Default seed nodes (update with real IPs for mainnet)
DEFAULT_SEEDS = [
    # ("seed1.alcacoin.io", 26260),
    # ("seed2.alcacoin.io", 26260),
]


class AlcaCoinNode:
    """
    Complete AlcaCOIN Node
    Like Bitcoin Core - runs P2P, syncs blockchain, serves data
    """
    
    def __init__(
        self,
        port: int = DEFAULT_PORT,
        rpc_port: int = 8332,
        data_dir: str = './data',
        seed_nodes: list = None,
        is_seed: bool = False
    ):
        self.port = port
        self.rpc_port = rpc_port
        self.data_dir = data_dir
        self.is_seed = is_seed
        
        # Storage
        self.storage = BlockchainStorage(data_dir)
        
        # Blockchain
        self.blockchain = Blockchain()
        self._load_blockchain()
        
        # P2P Node
        seeds = seed_nodes or DEFAULT_SEEDS
        if is_seed:
            self.p2p = SeedNode(port=port)
        else:
            self.p2p = P2PNode(port=port, seed_nodes=seeds, data_dir=data_dir)
        
        self.p2p.blockchain = self.blockchain
        self.p2p.on_new_block = self._on_new_block
        
        # RPC Server (for website/explorer)
        from network.rpc_server import RPCServer
        self.rpc = RPCServer(self, port=rpc_port)
        
        self.running = False
    
    def _load_blockchain(self):
        """Load blockchain from disk with PoW validation and balance rebuild"""
        print("[Node] Loading blockchain from disk...")
        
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
                    print(f"[Node] Block {height} failed PoW validation, stopping load")
                    break
                
                # Add to indices
                self.blockchain.chain.append(block)
                self.blockchain.block_index[block.block_hash] = block
                self.blockchain.height_index[block.header.height] = block
                self.blockchain.state.height = block.header.height
                
                # Rebuild miner balance from block rewards
                block_reward = self.blockchain.get_block_reward(block.header.height)
                validator = self.blockchain.get_account(block.header.validator)
                validator.balance += block_reward
                self.blockchain.state.circulating_supply += block_reward
                
                loaded += 1
                height += 1
            except Exception as e:
                print(f"[Node] Error loading block {height}: {e}")
                break
        
        if loaded > 0:
            print(f"[Node] Loaded {loaded} blocks from disk (PoW validated, balances rebuilt)")
        
        # Load state
        state = self.storage.load_state()
        if state:
            self.blockchain.state.difficulty = state.get('difficulty', 1)
        
        print(f"[Node] Blockchain at height {self.blockchain.state.height}")
    
    def _save_state(self):
        """Save current state"""
        self.storage.save_state({
            'height': self.blockchain.state.height,
            'difficulty': self.blockchain.state.difficulty,
            'timestamp': int(asyncio.get_event_loop().time())
        })
    
    def _on_new_block(self, block):
        """Called when new block received"""
        # Save to disk
        self.storage.save_block(block)
        self._save_state()
        print(f"[Node] Saved block {block.header.height} to disk")
    
    async def start(self):
        """Start the node"""
        self.running = True
        
        node_type = "SEED NODE" if self.is_seed else "FULL NODE"
        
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
║                            {node_type:^20}                               ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
        """)
        
        print(f"  Port:      {self.port}")
        print(f"  RPC Port:  {self.rpc_port}")
        print(f"  Data Dir:  {self.data_dir}")
        print(f"  Height:    {self.blockchain.state.height}")
        print(f"  Difficulty: {self.blockchain.state.difficulty}")
        print()
        
        # Start RPC server
        await self.rpc.start()
        
        # Start P2P
        await self.p2p.start()
    
    async def stop(self):
        """Stop the node"""
        print("[Node] Shutting down...")
        self.running = False
        self._save_state()
        await self.p2p.stop()
        print("[Node] Goodbye!")


async def main():
    parser = argparse.ArgumentParser(
        description='AlcaCOIN Full Node',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_node.py                     Run full node on default port
  python run_node.py --seed              Run as seed node
  python run_node.py -p 26261            Run on custom port
  python run_node.py -c seed1.example.com:26260  Connect to seed
        """
    )
    
    parser.add_argument('--port', '-p', type=int, default=DEFAULT_PORT,
                       help='P2P listen port (default: 26260)')
    parser.add_argument('--rpc', '-r', type=int, default=8332,
                       help='RPC port for API (default: 8332)')
    parser.add_argument('--data', '-d', default='./data',
                       help='Data directory (default: ./data)')
    parser.add_argument('--seed', '-s', action='store_true',
                       help='Run as seed node')
    parser.add_argument('--connect', '-c', nargs='*', default=[],
                       help='Seed nodes to connect to')
    
    args = parser.parse_args()
    
    # Parse seed nodes
    seeds = []
    for s in args.connect:
        if ':' in s:
            h, p = s.rsplit(':', 1)
            seeds.append((h, int(p)))
        else:
            seeds.append((s, DEFAULT_PORT))
    
    # Create and run node
    node = AlcaCoinNode(
        port=args.port,
        rpc_port=args.rpc,
        data_dir=args.data,
        seed_nodes=seeds,
        is_seed=args.seed
    )
    
    # Handle shutdown
    loop = asyncio.get_event_loop()
    
    def shutdown():
        asyncio.create_task(node.stop())
    
    try:
        await node.start()
    except KeyboardInterrupt:
        await node.stop()


if __name__ == '__main__':
    asyncio.run(main())
