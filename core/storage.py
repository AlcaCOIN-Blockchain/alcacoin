"""
AlcaCOIN Blockchain Storage
Persist blockchain to disk like Bitcoin
"""
import os
import json
import time
from typing import Optional, List, Dict
from dataclasses import asdict


class BlockchainStorage:
    """
    Persistent storage for blockchain data
    Stores blocks in JSON files (like Bitcoin's blk*.dat but simpler)
    """
    
    def __init__(self, data_dir: str = './data'):
        self.data_dir = data_dir
        self.blocks_dir = os.path.join(data_dir, 'blocks')
        self.state_file = os.path.join(data_dir, 'state.json')
        self.peers_file = os.path.join(data_dir, 'peers.json')
        
        # Create directories
        os.makedirs(self.blocks_dir, exist_ok=True)
    
    def save_block(self, block) -> bool:
        """Save block to disk"""
        try:
            height = block.header.height
            filename = os.path.join(self.blocks_dir, f'block_{height:08d}.json')
            
            with open(filename, 'w') as f:
                json.dump(block.to_dict(), f, indent=2)
            
            return True
        except Exception as e:
            print(f"[Storage] Error saving block: {e}")
            return False
    
    def load_block(self, height: int) -> Optional[dict]:
        """Load block from disk"""
        try:
            filename = os.path.join(self.blocks_dir, f'block_{height:08d}.json')
            
            if not os.path.exists(filename):
                return None
            
            with open(filename, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"[Storage] Error loading block {height}: {e}")
            return None
    
    def get_latest_height(self) -> int:
        """Get the latest block height stored"""
        try:
            files = os.listdir(self.blocks_dir)
            block_files = [f for f in files if f.startswith('block_') and f.endswith('.json')]
            
            if not block_files:
                return -1
            
            heights = [int(f.split('_')[1].split('.')[0]) for f in block_files]
            return max(heights)
        except:
            return -1
    
    def save_state(self, state: dict) -> bool:
        """Save blockchain state"""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
            return True
        except Exception as e:
            print(f"[Storage] Error saving state: {e}")
            return False
    
    def load_state(self) -> Optional[dict]:
        """Load blockchain state"""
        try:
            if not os.path.exists(self.state_file):
                return None
            
            with open(self.state_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"[Storage] Error loading state: {e}")
            return None
    
    def save_peers(self, peers: List[tuple]) -> bool:
        """Save known peers"""
        try:
            with open(self.peers_file, 'w') as f:
                json.dump({'peers': [f"{h}:{p}" for h, p in peers]}, f)
            return True
        except:
            return False
    
    def load_peers(self) -> List[tuple]:
        """Load known peers"""
        try:
            if not os.path.exists(self.peers_file):
                return []
            
            with open(self.peers_file, 'r') as f:
                data = json.load(f)
                peers = []
                for p in data.get('peers', []):
                    h, port = p.rsplit(':', 1)
                    peers.append((h, int(port)))
                return peers
        except:
            return []
    
    def load_all_blocks(self) -> List[dict]:
        """Load all blocks from disk"""
        blocks = []
        height = 0
        
        while True:
            block_data = self.load_block(height)
            if block_data is None:
                break
            blocks.append(block_data)
            height += 1
        
        return blocks
