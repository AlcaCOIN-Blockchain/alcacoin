"""
AlcaCOIN Wallet Registry
Stores registered wallets with names for display on website
"""
import os
import json
import time
from typing import Optional, Dict, List
from dataclasses import dataclass, asdict


@dataclass
class RegisteredWallet:
    """Registered wallet info"""
    address: str
    name: str
    created_at: float
    is_miner: bool = False
    block_height: int = 0  # Block where name was registered (0 = off-chain/legacy)
    on_chain: bool = False  # True if registered on blockchain
    name_history: List[Dict] = None  # History of name changes
    
    def __post_init__(self):
        if self.name_history is None:
            self.name_history = []


class WalletRegistry:
    """
    Central registry for wallets with names
    Used by website to display wallet names in rich list
    """
    
    def __init__(self, data_dir: str = './data'):
        self.data_dir = data_dir
        self.registry_file = os.path.join(data_dir, 'wallets.json')
        self.wallets: Dict[str, RegisteredWallet] = {}
        
        os.makedirs(data_dir, exist_ok=True)
        self._load()
    
    def _load(self):
        """Load registry from disk"""
        if os.path.exists(self.registry_file):
            try:
                with open(self.registry_file, 'r') as f:
                    data = json.load(f)
                    for addr, info in data.get('wallets', {}).items():
                        self.wallets[addr] = RegisteredWallet(
                            address=addr,
                            name=info.get('name', 'Unknown'),
                            created_at=info.get('created_at', 0),
                            is_miner=info.get('is_miner', False),
                            block_height=info.get('block_height', 0),
                            on_chain=info.get('on_chain', False),
                            name_history=info.get('name_history', [])
                        )
            except Exception as e:
                print(f"[Registry] Error loading: {e}")
    
    def _save(self):
        """Save registry to disk"""
        try:
            data = {
                'wallets': {
                    addr: asdict(wallet)
                    for addr, wallet in self.wallets.items()
                }
            }
            with open(self.registry_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"[Registry] Error saving: {e}")
    
    def register(self, address: str, name: str, is_miner: bool = False, 
                 block_height: int = 0, on_chain: bool = False) -> bool:
        """Register a new wallet"""
        if not address or not name:
            return False
        
        # Validate name format
        if len(name) < 3 or len(name) > 20:
            return False
        
        if not name.replace('_', '').replace('-', '').isalnum():
            return False
        
        # Check if name already taken
        for wallet in self.wallets.values():
            if wallet.name.lower() == name.lower() and wallet.address != address:
                # On-chain registration takes priority
                if on_chain and not wallet.on_chain:
                    # New on-chain registration overrides off-chain
                    pass
                elif wallet.on_chain and not on_chain:
                    # Can't override on-chain with off-chain
                    return False
                else:
                    return False
        
        self.wallets[address] = RegisteredWallet(
            address=address,
            name=name,
            created_at=time.time(),
            is_miner=is_miner,
            block_height=block_height,
            on_chain=on_chain
        )
        self._save()
        return True
    
    def register_from_block(self, address: str, name: str, block_height: int) -> bool:
        """
        Register wallet name from blockchain block.
        On-chain registration is authoritative and cannot be overridden.
        """
        if not address or not name:
            return False
        
        # Check if already registered on-chain at earlier block
        existing = self.wallets.get(address)
        if existing and existing.on_chain and existing.block_height < block_height:
            return True  # Already registered at earlier block
        
        # Check name conflict with on-chain registrations
        for wallet in self.wallets.values():
            if wallet.name.lower() == name.lower() and wallet.address != address:
                if wallet.on_chain and wallet.block_height <= block_height:
                    # Name already taken on-chain at earlier/same block
                    return False
        
        self.wallets[address] = RegisteredWallet(
            address=address,
            name=name,
            created_at=time.time(),
            is_miner=True,
            block_height=block_height,
            on_chain=True
        )
        self._save()
        return True
    
    def is_name_available(self, name: str, exclude_address: str = None) -> bool:
        """Check if name is available for registration"""
        for wallet in self.wallets.values():
            if wallet.name.lower() == name.lower():
                if exclude_address and wallet.address == exclude_address:
                    continue
                return False
        return True
    
    def is_name_taken_on_chain(self, name: str) -> bool:
        """Check if name is taken by on-chain registration"""
        for wallet in self.wallets.values():
            if wallet.name.lower() == name.lower() and wallet.on_chain:
                return True
        return False
    
    def is_registered(self, address: str) -> bool:
        """Check if wallet is registered"""
        return address in self.wallets
    
    def get_name(self, address: str) -> Optional[str]:
        """Get wallet name by address"""
        wallet = self.wallets.get(address)
        return wallet.name if wallet else None
    
    def get_wallet(self, address: str) -> Optional[RegisteredWallet]:
        """Get wallet info"""
        return self.wallets.get(address)
    
    def get_all(self) -> List[RegisteredWallet]:
        """Get all registered wallets"""
        return list(self.wallets.values())
    
    def name_exists(self, name: str) -> bool:
        """Check if name is already taken"""
        for wallet in self.wallets.values():
            if wallet.name.lower() == name.lower():
                return True
        return False
    
    def update_name(self, address: str, new_name: str) -> bool:
        """Update wallet name (off-chain only, for legacy support)"""
        if address not in self.wallets:
            return False
        
        if self.name_exists(new_name):
            return False
        
        self.wallets[address].name = new_name
        self._save()
        return True
    
    def change_name_on_chain(self, address: str, new_name: str, block_height: int) -> tuple:
        """
        Change wallet name on-chain (via NAME_CHANGE transaction).
        
        Args:
            address: Wallet address
            new_name: New name to set
            block_height: Block height where change was processed
        
        Returns:
            Tuple of (success, error_message)
        """
        if address not in self.wallets:
            return False, "Wallet not registered"
        
        wallet = self.wallets[address]
        
        # Validate new name format
        if len(new_name) < 3 or len(new_name) > 20:
            return False, "Name must be 3-20 characters"
        
        if not new_name.replace('_', '').replace('-', '').isalnum():
            return False, "Name can only contain letters, numbers, _ and -"
        
        # Check if new name is taken
        for w in self.wallets.values():
            if w.name.lower() == new_name.lower() and w.address != address:
                return False, f"Name '{new_name}' is already taken"
        
        # Save old name to history
        old_name = wallet.name
        wallet.name_history.append({
            'name': old_name,
            'changed_at': time.time(),
            'block_height': block_height
        })
        
        # Update name
        wallet.name = new_name
        wallet.block_height = block_height  # Update to latest block
        
        self._save()
        return True, ""
    
    def get_name_history(self, address: str) -> List[Dict]:
        """Get name change history for a wallet"""
        wallet = self.wallets.get(address)
        if wallet:
            return wallet.name_history
        return []


# Registry instances per data_dir
_registries: Dict[str, 'WalletRegistry'] = {}

def get_registry(data_dir: str = './data') -> WalletRegistry:
    """Get registry instance for specific data directory"""
    global _registries
    
    # Normalize path
    data_dir = os.path.abspath(data_dir)
    
    if data_dir not in _registries:
        _registries[data_dir] = WalletRegistry(data_dir)
    
    return _registries[data_dir]


def clear_registry_cache():
    """Clear all cached registry instances (for testing)"""
    global _registries
    _registries = {}
