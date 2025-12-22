"""
AlcaCOIN Genesis Block
The beginning of the AlcaCOIN blockchain - January 1, 2026
"""
import time
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.block import Block, BlockHeader
from core.transaction import Transaction, TransactionType
from crypto.hash import sha3_512

# Genesis timestamp: January 1, 2026 00:00:00 UTC
GENESIS_TIMESTAMP = 1735689600

# Ario Nakamura's hidden message (hex encoded)
GENESIS_MESSAGE_HEX = (
    "54686520667574757265206f66206d6f6e6579206973206e6f7420696e207468"
    "652068616e6473206f662074686520666577202c2062757420696e2074686520"
    "636f6465206f6620746865206d616e792e202d204172696f204e616b616d7572"
    "612032303236"
)

# Decoded: "The future of money is not in the hands of the few, but in the code of the many. - Ario Nakamura 2026"

SECONDARY_MESSAGE_HEX = (
    "414c43413a205768657265204269746f696e20656e64732c2077652062656769"
    "6e2e205175616e74756d2d736166652c20696e7374616e742c20666f72657665"
    "722e"
)

# Decoded: "ALCA: Where Bitcoin ends, we begin. Quantum-safe, instant, forever."

def decode_genesis_message(hex_message: str) -> str:
    """Decode hex message to string"""
    return bytes.fromhex(hex_message).decode('utf-8')

def create_genesis_block() -> Block:
    """
    Create the AlcaCOIN Genesis Block
    
    Returns:
        Genesis Block with Ario Nakamura's message
    """
    # Genesis coinbase data contains the hidden message
    coinbase_data = bytes.fromhex(GENESIS_MESSAGE_HEX + SECONDARY_MESSAGE_HEX)
    
    # Genesis block header
    header = BlockHeader(
        version=1,
        height=0,
        timestamp=GENESIS_TIMESTAMP,
        previous_hash="0" * 128,  # No previous block
        merkle_root="",
        state_root=sha3_512("AlcaCOIN Genesis State"),
        temporal_proof=sha3_512("Genesis Temporal Proof - Ario Nakamura 2026"),
        useful_work_proof=sha3_512("Genesis Useful Work - For Humanity"),
        space_time_proof=sha3_512("Genesis Space Time - Eternal"),
        validator="alca1genesis000000000000000000000000000",
        validator_signature="",
        shard_id=0,
        epoch=0,
        difficulty=1,
        nonce=2140000000  # Tribute to Bitcoin's 21M cap
    )

    # Genesis coinbase transaction (block reward to genesis address)
    # Initial distribution addresses
    genesis_tx = Transaction(
        version=1,
        tx_type=TransactionType.TRANSFER,
        nonce=0,
        sender="alca1genesis000000000000000000000000000",
        sender_pubkey=b'\x00' * 1952,  # Placeholder for genesis
        recipient="alca1foundation0000000000000000000000",
        amount=10 * 10**8,  # 10 ALCA initial block reward
        fee=0,  # No fee for genesis
        fuel_limit=0,
        data=coinbase_data,
        timestamp=GENESIS_TIMESTAMP
    )
    genesis_tx.tx_hash = sha3_512(
        f"Genesis TX - AlcaCOIN - {GENESIS_TIMESTAMP}".encode()
    )
    
    # Create genesis block
    genesis_block = Block(
        header=header,
        transactions=[genesis_tx]
    )
    
    # Compute final hashes
    genesis_block.header.merkle_root = sha3_512(genesis_tx.tx_hash)
    genesis_block.block_hash = genesis_block.header.compute_hash()
    
    return genesis_block

def get_genesis_hash() -> str:
    """Get the genesis block hash"""
    genesis = create_genesis_block()
    return genesis.block_hash

def print_genesis_info():
    """Print genesis block information"""
    genesis = create_genesis_block()
    
    print("=" * 70)
    print("                    AlcaCOIN GENESIS BLOCK")
    print("=" * 70)
    print(f"\nBlock Height: {genesis.header.height}")
    print(f"Timestamp: {genesis.header.timestamp} (2026-01-01 00:00:00 UTC)")
    print(f"Nonce: {genesis.header.nonce}")
    print(f"Difficulty: {genesis.header.difficulty}")
    print(f"\nBlock Hash:")
    print(f"  {genesis.block_hash}")
    print(f"\nMerkle Root:")
    print(f"  {genesis.header.merkle_root}")
    print(f"\nState Root:")
    print(f"  {genesis.header.state_root}")
    print("\n" + "-" * 70)
    print("HIDDEN MESSAGES FROM ARIO NAKAMURA:")
    print("-" * 70)
    print(f"\nPrimary Message (Hex):")
    print(f"  {GENESIS_MESSAGE_HEX[:64]}...")
    print(f"\nDecoded:")
    print(f'  "{decode_genesis_message(GENESIS_MESSAGE_HEX)}"')
    print(f"\nSecondary Message (Hex):")
    print(f"  {SECONDARY_MESSAGE_HEX[:64]}...")
    print(f"\nDecoded:")
    print(f'  "{decode_genesis_message(SECONDARY_MESSAGE_HEX)}"')
    print("\n" + "=" * 70)
    print("                    THE FUTURE BEGINS HERE")
    print("=" * 70)

# Genesis block constants
GENESIS_BLOCK = create_genesis_block()
GENESIS_HASH = GENESIS_BLOCK.block_hash

if __name__ == "__main__":
    print_genesis_info()
