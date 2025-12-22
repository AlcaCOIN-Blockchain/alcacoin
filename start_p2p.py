#!/usr/bin/env python3
"""
AlcaCOIN P2P Network Starter
Easy way to start nodes and miners
"""
import argparse
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def start_seed_node(port: int = 26260):
    """Start a seed node"""
    from network.p2p_node import run_seed_node
    from core.blockchain import Blockchain
    
    blockchain = Blockchain()
    run_seed_node(port=port, blockchain=blockchain)


def start_node(port: int = 26260, seeds: list = None):
    """Start a regular node"""
    from network.p2p_node import run_node
    from core.blockchain import Blockchain
    
    blockchain = Blockchain()
    run_node(port=port, seeds=seeds or [], blockchain=blockchain)


def start_miner(address: str = None, port: int = 26261, seeds: list = None):
    """Start a P2P miner"""
    from miner.p2p_miner import P2PMiner, wallet_setup
    
    if not address:
        address = wallet_setup()
    
    seed_nodes = []
    if seeds:
        for s in seeds:
            if ':' in s:
                h, p = s.split(':')
                seed_nodes.append((h, int(p)))
            else:
                seed_nodes.append((s, 26260))
    
    miner = P2PMiner(
        miner_address=address,
        listen_port=port,
        seed_nodes=seed_nodes
    )
    
    try:
        asyncio.run(miner.start())
    except KeyboardInterrupt:
        miner.stop()


def main():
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
║                         P2P NETWORK LAUNCHER                                  ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    parser = argparse.ArgumentParser(
        description='AlcaCOIN P2P Network',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python start_p2p.py seed                    Start seed node on port 26260
  python start_p2p.py node -c localhost:26260 Start node, connect to seed
  python start_p2p.py mine -c localhost:26260 Start miner, connect to seed
  
For local testing:
  Terminal 1: python start_p2p.py seed
  Terminal 2: python start_p2p.py mine -c localhost:26260
        """
    )
    
    parser.add_argument('mode', choices=['seed', 'node', 'mine'],
                       help='Mode: seed (bootstrap node), node (full node), mine (miner)')
    parser.add_argument('--port', '-p', type=int, default=26260,
                       help='Listen port (default: 26260)')
    parser.add_argument('--connect', '-c', nargs='*', default=[],
                       help='Seed nodes to connect to (host:port)')
    parser.add_argument('--address', '-a', help='Miner wallet address')
    
    args = parser.parse_args()
    
    if args.mode == 'seed':
        print(f"Starting SEED NODE on port {args.port}...")
        start_seed_node(args.port)
    
    elif args.mode == 'node':
        print(f"Starting NODE on port {args.port}...")
        if args.connect:
            print(f"Connecting to: {args.connect}")
        start_node(args.port, args.connect)
    
    elif args.mode == 'mine':
        port = args.port if args.port != 26260 else 26261
        print(f"Starting MINER on port {port}...")
        if args.connect:
            print(f"Connecting to: {args.connect}")
        start_miner(args.address, port, args.connect)


if __name__ == '__main__':
    main()
