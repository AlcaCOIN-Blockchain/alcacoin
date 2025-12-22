"""
AlcaCOIN Blockchain Core
Main blockchain management and state
"""
import time
import json
import sys
import os
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from .block import Block, BlockHeader
from .transaction import Transaction, TransactionPool
from crypto.hash import sha3_512
from config import NetworkConfig

@dataclass
class ChainState:
    """Current blockchain state"""
    height: int = 0
    total_supply: int = 0
    circulating_supply: int = 0
    total_burned: int = 0
    total_transactions: int = 0
    difficulty: int = 1
    last_block_time: int = 0

@dataclass
class AccountState:
    """Account state in the blockchain"""
    address: str
    balance: int = 0
    nonce: int = 0
    stake: int = 0
    is_validator: bool = False
    contract_code: Optional[bytes] = None
    storage: Dict[str, Any] = field(default_factory=dict)

class Blockchain:
    """
    AlcaCOIN Blockchain
    
    Manages the chain of blocks, state, and consensus
    """
    
    def __init__(self, config: NetworkConfig = NetworkConfig()):
        self.config = config
        self.chain: List[Block] = []
        self.state = ChainState()
        self.accounts: Dict[str, AccountState] = {}
        self.tx_pool = TransactionPool()
        
        # Block index for fast lookup
        self.block_index: Dict[str, Block] = {}  # hash -> block
        self.height_index: Dict[int, Block] = {}  # height -> block
        
        # Initialize with genesis
        self._initialize_genesis()
    
    def _initialize_genesis(self):
        """Initialize blockchain with genesis block"""
        from genesis import create_genesis_block
        
        genesis = create_genesis_block()
        self._add_block_to_chain(genesis)
        
        # Initialize genesis accounts
        self._initialize_genesis_accounts()

    def _initialize_genesis_accounts(self):
        """Initialize accounts from genesis distribution"""
        # Foundation account
        self.accounts["alca1foundation0000000000000000000000"] = AccountState(
            address="alca1foundation0000000000000000000000",
            balance=5_096_746 * 10**8,  # 15% ecosystem
            nonce=0
        )
        
        # Initial contributors (5%)
        self.accounts["alca1contributors000000000000000000000"] = AccountState(
            address="alca1contributors000000000000000000000",
            balance=1_698_916 * 10**8,
            nonce=0
        )
        
        # Security fund (2%)
        self.accounts["alca1security00000000000000000000000000"] = AccountState(
            address="alca1security00000000000000000000000000",
            balance=679_566 * 10**8,
            nonce=0
        )
        
        # Update state
        initial_supply = (5_096_746 + 1_698_916 + 679_566 + 2_718_265) * 10**8
        self.state.circulating_supply = initial_supply
    
    def _add_block_to_chain(self, block: Block):
        """Add block to chain and update indices"""
        self.chain.append(block)
        self.block_index[block.block_hash] = block
        self.height_index[block.header.height] = block
        
        # Update state
        self.state.height = block.header.height
        self.state.last_block_time = block.header.timestamp
        self.state.total_transactions += len(block.transactions)
    
    def get_block_by_hash(self, block_hash: str) -> Optional[Block]:
        """Get block by hash"""
        return self.block_index.get(block_hash)
    
    def get_block_by_height(self, height: int) -> Optional[Block]:
        """Get block by height"""
        return self.height_index.get(height)
    
    def get_latest_block(self) -> Optional[Block]:
        """Get the latest block"""
        if not self.chain:
            return None
        return self.chain[-1]
    
    def get_account(self, address: str) -> AccountState:
        """Get account state, create if doesn't exist"""
        if address not in self.accounts:
            self.accounts[address] = AccountState(address=address)
        return self.accounts[address]
    
    def get_balance(self, address: str) -> int:
        """Get account balance"""
        return self.get_account(address).balance
    
    def get_block_reward(self, height: int) -> int:
        """Calculate block reward for given height"""
        # Halving every 1,050,000 blocks
        halvings = height // self.config.HALVING_INTERVAL
        
        if halvings >= 64:  # After 64 halvings, reward is essentially 0
            return 0
        
        reward = self.config.INITIAL_BLOCK_REWARD
        for _ in range(halvings):
            reward //= 2
        
        return reward
    
    def calculate_difficulty(self) -> int:
        """
        Calculate next block difficulty (Bitcoin-style)
        
        Adjusts every 10 blocks to maintain ~60 second block time
        Uses ratio-based adjustment with max 4x change limit
        """
        # Don't adjust for first 10 blocks
        if len(self.chain) < 10:
            return max(self.state.difficulty, 1)
        
        # Only adjust every 10 blocks
        if self.state.height % 10 != 0:
            return self.state.difficulty
        
        # Get last 10 blocks for calculation
        recent_blocks = self.chain[-10:]
        
        # Calculate actual time taken for last 10 blocks
        actual_time = recent_blocks[-1].header.timestamp - recent_blocks[0].header.timestamp
        
        # Expected time: 10 blocks * 60 seconds = 600 seconds
        expected_time = 10 * self.config.BLOCK_TIME
        
        # Prevent division by zero
        if actual_time <= 0:
            actual_time = 1
        
        # Calculate adjustment ratio
        # If actual_time < expected_time: blocks too fast, increase difficulty
        # If actual_time > expected_time: blocks too slow, decrease difficulty
        ratio = expected_time / actual_time
        
        # Limit change to max 4x in either direction (like Bitcoin)
        max_change = 4.0
        if ratio > max_change:
            ratio = max_change
        elif ratio < 1.0 / max_change:
            ratio = 1.0 / max_change
        
        # Calculate new difficulty
        current_difficulty = self.state.difficulty
        new_difficulty = int(current_difficulty * ratio)
        
        # Minimum difficulty is 1
        if new_difficulty < 1:
            new_difficulty = 1
        
        # Maximum difficulty cap (prevent overflow)
        if new_difficulty > 2**32:
            new_difficulty = 2**32
        
        return new_difficulty

    def add_transaction(self, tx: Transaction) -> tuple[bool, str]:
        """Add transaction to mempool"""
        # Validate transaction
        is_valid, error = tx.is_valid()
        if not is_valid:
            return False, error
        
        # Check sender balance
        sender = self.get_account(tx.sender)
        if sender.balance < tx.amount + tx.fee:
            return False, "Insufficient balance"
        
        # Check nonce
        if tx.nonce != sender.nonce:
            return False, f"Invalid nonce: expected {sender.nonce}, got {tx.nonce}"
        
        # Add to pool
        return self.tx_pool.add(tx)
    
    def create_block(
        self,
        validator: str,
        temporal_proof: str = "",
        useful_work_proof: str = "",
        space_time_proof: str = ""
    ) -> Optional[Block]:
        """
        Create a new block with pending transactions
        
        Args:
            validator: Validator address creating the block
            temporal_proof: PoH proof hash
            useful_work_proof: PoUW proof hash
            space_time_proof: PoST proof hash
        
        Returns:
            New block or None if creation fails
        """
        latest = self.get_latest_block()
        if not latest:
            return None
        
        # Get pending transactions
        pending_txs = self.tx_pool.get_pending(limit=1000)
        
        # Create coinbase transaction (block reward)
        block_reward = self.get_block_reward(latest.header.height + 1)
        
        # Calculate total fees
        total_fees = sum(tx.fee for tx in pending_txs)
        
        # Fee distribution
        validator_fee = int(total_fees * self.config.FEE_VALIDATOR_RATE)
        burned_fee = int(total_fees * self.config.FEE_BURN_RATE)
        
        # Create block header
        header = BlockHeader(
            version=1,
            height=latest.header.height + 1,
            timestamp=int(time.time()),
            previous_hash=latest.block_hash,
            temporal_proof=temporal_proof,
            useful_work_proof=useful_work_proof,
            space_time_proof=space_time_proof,
            validator=validator,
            difficulty=self.calculate_difficulty(),
            shard_id=0,
            epoch=latest.header.height // 10
        )
        
        # Create block
        block = Block(header=header, transactions=pending_txs)
        
        return block
    
    def add_block(self, block: Block) -> tuple[bool, str]:
        """
        Add a new block to the chain (Bitcoin-style)
        
        Args:
            block: Block to add
        
        Returns:
            Tuple of (success, error_message)
        """
        latest = self.get_latest_block()
        
        # Check if this extends our chain
        if block.header.height != latest.header.height + 1:
            # Check if it's a competing chain (reorg needed)
            if block.header.height > latest.header.height + 1:
                return False, f"Missing blocks before height {block.header.height}"
            return False, f"Block height {block.header.height} doesn't extend chain at {latest.header.height}"
        
        # Verify previous hash
        if block.header.previous_hash != latest.block_hash:
            return False, "Previous hash mismatch"
        
        # Validate block
        is_valid, error = block.is_valid(latest)
        if not is_valid:
            return False, error
        
        # Validate validator name (on-chain registration)
        if block.header.validator_name:
            from core.wallet_registry import get_registry
            registry = get_registry()
            
            # Check name format
            name = block.header.validator_name
            if len(name) < 3 or len(name) > 20:
                return False, f"Invalid validator name length: {len(name)}"
            
            if not name.replace('_', '').replace('-', '').isalnum():
                return False, "Invalid validator name format"
            
            # Check if name is already taken on-chain by different address
            if registry.is_name_taken_on_chain(name):
                existing = None
                for w in registry.get_all():
                    if w.name.lower() == name.lower() and w.on_chain:
                        existing = w
                        break
                
                if existing and existing.address != block.header.validator:
                    return False, f"Name '{name}' already registered on-chain by {existing.address[:20]}..."
        
        # Process transactions
        for tx in block.transactions:
            success, error = self._process_transaction(tx)
            if not success:
                return False, f"Failed to process transaction: {error}"
        
        # Add block reward to validator
        block_reward = self.get_block_reward(block.header.height)
        validator = self.get_account(block.header.validator)
        validator.balance += block_reward
        
        # Register validator name on-chain if provided
        if block.header.validator_name:
            from core.wallet_registry import get_registry
            registry = get_registry()
            registry.register_from_block(
                block.header.validator,
                block.header.validator_name,
                block.header.height
            )
        
        # Update circulating supply
        self.state.circulating_supply += block_reward
        
        # Process fee burning
        total_fees = sum(tx.fee for tx in block.transactions)
        burned = int(total_fees * self.config.FEE_BURN_RATE)
        self.state.total_burned += burned
        
        # Add block to chain
        self._add_block_to_chain(block)
        
        # Remove processed transactions from pool
        for tx in block.transactions:
            self.tx_pool.remove(tx.tx_hash)
        
        # Update difficulty
        self.state.difficulty = self.calculate_difficulty()
        
        return True, ""
    
    def can_accept_block(self, block: Block) -> tuple[bool, str]:
        """Check if block can be accepted (for P2P validation)"""
        # Check height
        if block.header.height <= self.state.height:
            return False, "Block height too low"
        
        # Check PoW
        from consensus.pow import ProofOfWork
        target = ProofOfWork.calculate_target(block.header.difficulty)
        hash_int = int(block.block_hash[:64], 16)
        
        if hash_int >= target:
            return False, "Invalid proof of work"
        
        return True, ""
    
    def _process_transaction(self, tx: Transaction) -> tuple[bool, str]:
        """Process a transaction and update state"""
        from .transaction import TransactionType, NAME_CHANGE_FEE
        
        sender = self.get_account(tx.sender)
        
        # Handle NAME_CHANGE transaction
        if tx.tx_type == TransactionType.NAME_CHANGE:
            return self._process_name_change(tx)
        
        # Regular transfer
        recipient = self.get_account(tx.recipient)
        
        # Check balance
        total_cost = tx.amount + tx.fee
        if sender.balance < total_cost:
            return False, "Insufficient balance"
        
        # Transfer
        sender.balance -= total_cost
        recipient.balance += tx.amount
        sender.nonce += 1
        
        return True, ""
    
    def _process_name_change(self, tx: Transaction) -> tuple[bool, str]:
        """Process a NAME_CHANGE transaction"""
        from .transaction import NAME_CHANGE_FEE
        from .wallet_registry import get_registry
        
        sender = self.get_account(tx.sender)
        
        # Decode new name from tx.data
        try:
            new_name = tx.data.decode('utf-8')
        except:
            return False, "Invalid name data"
        
        # Validate name format
        if len(new_name) < 3 or len(new_name) > 20:
            return False, "Name must be 3-20 characters"
        
        if not new_name.replace('_', '').replace('-', '').isalnum():
            return False, "Invalid name format"
        
        # Check fee (must be at least NAME_CHANGE_FEE)
        if tx.fee < NAME_CHANGE_FEE:
            return False, f"Name change requires {NAME_CHANGE_FEE / 10**8} ALCA fee"
        
        # Check balance
        if sender.balance < tx.fee:
            return False, "Insufficient balance for name change fee"
        
        # Check if wallet is registered
        registry = get_registry()
        if not registry.is_registered(tx.sender):
            return False, "Wallet not registered"
        
        # Check if new name is available
        if not registry.is_name_available(new_name, exclude_address=tx.sender):
            return False, f"Name '{new_name}' is already taken"
        
        # Process the name change
        success, error = registry.change_name_on_chain(
            tx.sender, 
            new_name, 
            self.state.height + 1
        )
        
        if not success:
            return False, error
        
        # Deduct fee (fee is burned for name changes)
        sender.balance -= tx.fee
        self.state.total_burned += tx.fee
        sender.nonce += 1
        
        return True, ""

    def get_chain_info(self) -> Dict[str, Any]:
        """Get blockchain information"""
        return {
            'chain_id': self.config.CHAIN_ID,
            'network_name': self.config.NETWORK_NAME,
            'height': self.state.height,
            'total_supply': self.config.TOTAL_SUPPLY,
            'circulating_supply': self.state.circulating_supply,
            'total_burned': self.state.total_burned,
            'total_transactions': self.state.total_transactions,
            'difficulty': self.state.difficulty,
            'last_block_time': self.state.last_block_time,
            'pending_transactions': self.tx_pool.size(),
            'latest_block_hash': self.get_latest_block().block_hash if self.chain else None
        }
    
    def export_chain(self, filepath: str):
        """Export blockchain to JSON file"""
        data = {
            'chain': [block.to_dict() for block in self.chain],
            'state': {
                'height': self.state.height,
                'total_supply': self.state.total_supply,
                'circulating_supply': self.state.circulating_supply,
                'total_burned': self.state.total_burned,
                'difficulty': self.state.difficulty
            },
            'accounts': {
                addr: {
                    'balance': acc.balance,
                    'nonce': acc.nonce,
                    'stake': acc.stake
                }
                for addr, acc in self.accounts.items()
            }
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def import_chain(self, filepath: str):
        """Import blockchain from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # Clear current chain
        self.chain.clear()
        self.block_index.clear()
        self.height_index.clear()
        self.accounts.clear()
        
        # Import blocks
        for block_data in data['chain']:
            block = Block.from_dict(block_data)
            self._add_block_to_chain(block)
        
        # Import state
        self.state.height = data['state']['height']
        self.state.circulating_supply = data['state']['circulating_supply']
        self.state.total_burned = data['state']['total_burned']
        self.state.difficulty = data['state']['difficulty']
        
        # Import accounts
        for addr, acc_data in data['accounts'].items():
            self.accounts[addr] = AccountState(
                address=addr,
                balance=acc_data['balance'],
                nonce=acc_data['nonce'],
                stake=acc_data.get('stake', 0)
            )
    
    def verify_chain(self) -> tuple[bool, str]:
        """Verify entire blockchain integrity"""
        if not self.chain:
            return False, "Empty chain"
        
        # Verify genesis
        from genesis import GENESIS_HASH
        if self.chain[0].block_hash != GENESIS_HASH:
            return False, "Invalid genesis block"
        
        # Verify each block
        for i in range(1, len(self.chain)):
            previous = self.chain[i - 1]
            current = self.chain[i]
            
            is_valid, error = current.is_valid(previous)
            if not is_valid:
                return False, f"Invalid block at height {i}: {error}"
        
        return True, ""
    
    def __repr__(self) -> str:
        return f"Blockchain(height={self.state.height}, blocks={len(self.chain)})"
