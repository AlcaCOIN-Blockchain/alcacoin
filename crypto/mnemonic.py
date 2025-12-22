"""
BIP39 Mnemonic for AlcaCOIN
Seed phrase generation and recovery
"""
import secrets
import hashlib

# Import full BIP39 wordlist (2048 words)
from crypto.bip39_wordlist import BIP39_WORDLIST

WORDLIST = BIP39_WORDLIST


def generate_mnemonic(strength: int = 256) -> str:
    """
    Generate BIP39 mnemonic phrase
    
    Args:
        strength: Entropy strength in bits (128, 160, 192, 224, 256)
                 256 bits = 24 words (recommended)
    
    Returns:
        Mnemonic phrase as string
    """
    if strength not in [128, 160, 192, 224, 256]:
        raise ValueError("Strength must be 128, 160, 192, 224, or 256")
    
    # Generate entropy
    entropy = secrets.token_bytes(strength // 8)
    
    # Calculate checksum
    checksum_length = strength // 32
    hash_bytes = hashlib.sha256(entropy).digest()
    checksum = hash_bytes[0] >> (8 - checksum_length)
    
    # Combine entropy + checksum
    bits = int.from_bytes(entropy, 'big') << checksum_length | checksum
    
    # Convert to words
    words = []
    num_words = (strength + checksum_length) // 11
    
    for i in range(num_words):
        idx = (bits >> ((num_words - i - 1) * 11)) & 0x7FF
        words.append(WORDLIST[idx])
    
    return ' '.join(words)


def mnemonic_to_seed(mnemonic: str, passphrase: str = '') -> bytes:
    """
    Convert mnemonic to seed using PBKDF2
    
    Args:
        mnemonic: BIP39 mnemonic phrase
        passphrase: Optional passphrase for additional security
    
    Returns:
        64-byte seed
    """
    mnemonic_bytes = mnemonic.encode('utf-8')
    salt = f"mnemonic{passphrase}".encode('utf-8')
    
    # PBKDF2-HMAC-SHA512 with 2048 iterations
    seed = hashlib.pbkdf2_hmac('sha512', mnemonic_bytes, salt, 2048)
    
    return seed


def validate_mnemonic(mnemonic: str) -> bool:
    """
    Validate BIP39 mnemonic phrase
    
    Args:
        mnemonic: Mnemonic phrase to validate
    
    Returns:
        True if valid
    """
    words = mnemonic.strip().split()
    
    # Check word count
    if len(words) not in [12, 15, 18, 21, 24]:
        return False
    
    # Check all words are in wordlist
    for word in words:
        if word not in WORDLIST:
            return False
    
    return True


def mnemonic_to_entropy(mnemonic: str) -> bytes:
    """
    Convert mnemonic back to entropy
    
    Args:
        mnemonic: BIP39 mnemonic phrase
    
    Returns:
        Original entropy bytes
    """
    words = mnemonic.strip().split()
    
    # Convert words to indices
    bits = 0
    for word in words:
        idx = WORDLIST.index(word)
        bits = (bits << 11) | idx
    
    # Extract entropy (remove checksum)
    checksum_length = len(words) // 3
    entropy_length = len(words) * 11 - checksum_length
    
    entropy = (bits >> checksum_length).to_bytes(entropy_length // 8, 'big')
    
    return entropy
