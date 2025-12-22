"""
AlcaCOIN Wallet Implementation
Post-Quantum Secure Wallet
"""
import json
import os
import secrets
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto.dilithium import (
    DilithiumKeyPair, generate_keypair, sign, verify,
    get_address_from_public_key, SECRET_KEY_SIZE, PUBLIC_KEY_SIZE
)
from crypto.kyber import KyberKeyPair, generate_keypair as kyber_keygen
from crypto.hash import sha3_256, sha3_512
from core.transaction import Transaction, TransactionType

@dataclass
class WalletAccount:
    """Single account in wallet"""
    name: str
    address: str
    public_key: bytes
    secret_key: bytes  # Encrypted in storage
    kyber_public: bytes
    kyber_secret: bytes
    created_at: int
    
    # Cached state (updated from blockchain)
    balance: int = 0
    nonce: int = 0
    stake: int = 0

@dataclass
class Wallet:
    """
    AlcaCOIN Wallet
    
    Manages multiple accounts with post-quantum keys
    """
    name: str
    accounts: Dict[str, WalletAccount] = field(default_factory=dict)
    default_account: Optional[str] = None
    created_at: int = field(default_factory=lambda: int(datetime.now().timestamp()))
    
    # Encryption key derived from password
    _encryption_key: Optional[bytes] = field(default=None, repr=False)
    
    def create_account(self, name: str, password: str) -> WalletAccount:
        """
        Create a new account with post-quantum keys
        
        Args:
            name: Account name
            password: Password for key encryption
        
        Returns:
            New WalletAccount
        """
        # Generate Dilithium keypair for signatures
        dilithium_keys = generate_keypair()
        
        # Generate Kyber keypair for encryption
        kyber_keys = kyber_keygen()
        
        # Derive address from public key
        address = get_address_from_public_key(dilithium_keys.public_key)
        
        # Encrypt secret keys
        encryption_key = self._derive_key(password)
        encrypted_dilithium = self._encrypt_key(dilithium_keys.secret_key, encryption_key)
        encrypted_kyber = self._encrypt_key(kyber_keys.secret_key, encryption_key)
        
        account = WalletAccount(
            name=name,
            address=address,
            public_key=dilithium_keys.public_key,
            secret_key=encrypted_dilithium,
            kyber_public=kyber_keys.public_key,
            kyber_secret=encrypted_kyber,
            created_at=int(datetime.now().timestamp())
        )
        
        self.accounts[address] = account
        
        if self.default_account is None:
            self.default_account = address
        
        return account

    def _derive_key(self, password: str) -> bytes:
        """Derive encryption key from password"""
        # Use SHA3-256 with salt (simplified - use Argon2 in production)
        salt = b"AlcaCOIN_Wallet_Salt_2026"
        return bytes.fromhex(sha3_256(password.encode() + salt))
    
    def _encrypt_key(self, key: bytes, encryption_key: bytes) -> bytes:
        """Encrypt a key (simplified XOR - use AES-GCM in production)"""
        # Extend encryption key to match length
        extended = (encryption_key * (len(key) // len(encryption_key) + 1))[:len(key)]
        return bytes(a ^ b for a, b in zip(key, extended))
    
    def _decrypt_key(self, encrypted: bytes, encryption_key: bytes) -> bytes:
        """Decrypt a key"""
        # XOR is symmetric
        return self._encrypt_key(encrypted, encryption_key)
    
    def get_account(self, address: str) -> Optional[WalletAccount]:
        """Get account by address"""
        return self.accounts.get(address)
    
    def get_default_account(self) -> Optional[WalletAccount]:
        """Get default account"""
        if self.default_account:
            return self.accounts.get(self.default_account)
        return None
    
    def list_accounts(self) -> List[Dict[str, Any]]:
        """List all accounts"""
        return [
            {
                'name': acc.name,
                'address': acc.address,
                'balance': acc.balance,
                'nonce': acc.nonce,
                'stake': acc.stake,
                'is_default': acc.address == self.default_account
            }
            for acc in self.accounts.values()
        ]
    
    def create_transaction(
        self,
        from_address: str,
        to_address: str,
        amount: int,
        password: str,
        fee: int = 1000,
        data: bytes = b""
    ) -> Transaction:
        """
        Create and sign a transaction
        
        Args:
            from_address: Sender address
            to_address: Recipient address
            amount: Amount in Nakamoto
            password: Password to decrypt secret key
            fee: Transaction fee in Nakamoto
            data: Optional transaction data
        
        Returns:
            Signed Transaction
        """
        account = self.get_account(from_address)
        if not account:
            raise ValueError(f"Account not found: {from_address}")
        
        # Decrypt secret key
        encryption_key = self._derive_key(password)
        secret_key = self._decrypt_key(account.secret_key, encryption_key)
        
        # Create transaction
        tx = Transaction(
            version=1,
            tx_type=TransactionType.TRANSFER,
            nonce=account.nonce,
            sender=from_address,
            sender_pubkey=account.public_key,
            recipient=to_address,
            amount=amount,
            fee=fee,
            data=data
        )
        
        # Sign transaction
        tx.sign_transaction(secret_key)
        
        return tx
    
    def sign_message(self, address: str, message: bytes, password: str) -> bytes:
        """Sign arbitrary message"""
        account = self.get_account(address)
        if not account:
            raise ValueError(f"Account not found: {address}")
        
        encryption_key = self._derive_key(password)
        secret_key = self._decrypt_key(account.secret_key, encryption_key)
        
        signature = sign(message, secret_key)
        return signature.signature
    
    def verify_message(self, address: str, message: bytes, signature: bytes) -> bool:
        """Verify message signature"""
        account = self.get_account(address)
        if not account:
            return False
        
        from crypto.dilithium import DilithiumSignature
        sig = DilithiumSignature(signature)
        return verify(message, sig, account.public_key)

    def export_account(self, address: str, password: str) -> Dict[str, str]:
        """Export account (for backup)"""
        account = self.get_account(address)
        if not account:
            raise ValueError(f"Account not found: {address}")
        
        encryption_key = self._derive_key(password)
        secret_key = self._decrypt_key(account.secret_key, encryption_key)
        kyber_secret = self._decrypt_key(account.kyber_secret, encryption_key)
        
        return {
            'name': account.name,
            'address': account.address,
            'public_key': account.public_key.hex(),
            'secret_key': secret_key.hex(),
            'kyber_public': account.kyber_public.hex(),
            'kyber_secret': kyber_secret.hex()
        }
    
    def import_account(
        self,
        name: str,
        secret_key_hex: str,
        password: str,
        kyber_secret_hex: Optional[str] = None
    ) -> WalletAccount:
        """Import account from secret key"""
        secret_key = bytes.fromhex(secret_key_hex)
        
        # Regenerate public key from secret (simplified)
        # In production, extract from secret key structure
        public_key = secrets.token_bytes(PUBLIC_KEY_SIZE)
        
        address = get_address_from_public_key(public_key)
        
        # Generate new Kyber keys if not provided
        if kyber_secret_hex:
            kyber_secret = bytes.fromhex(kyber_secret_hex)
            kyber_public = secrets.token_bytes(1184)
        else:
            kyber_keys = kyber_keygen()
            kyber_public = kyber_keys.public_key
            kyber_secret = kyber_keys.secret_key
        
        # Encrypt keys
        encryption_key = self._derive_key(password)
        encrypted_dilithium = self._encrypt_key(secret_key, encryption_key)
        encrypted_kyber = self._encrypt_key(kyber_secret, encryption_key)
        
        account = WalletAccount(
            name=name,
            address=address,
            public_key=public_key,
            secret_key=encrypted_dilithium,
            kyber_public=kyber_public,
            kyber_secret=encrypted_kyber,
            created_at=int(datetime.now().timestamp())
        )
        
        self.accounts[address] = account
        return account
    
    def save(self, filepath: str, password: str):
        """Save wallet to encrypted file"""
        data = {
            'name': self.name,
            'default_account': self.default_account,
            'created_at': self.created_at,
            'accounts': {
                addr: {
                    'name': acc.name,
                    'address': acc.address,
                    'public_key': acc.public_key.hex(),
                    'secret_key': acc.secret_key.hex(),
                    'kyber_public': acc.kyber_public.hex(),
                    'kyber_secret': acc.kyber_secret.hex(),
                    'created_at': acc.created_at
                }
                for addr, acc in self.accounts.items()
            }
        }
        
        # Encrypt entire wallet data
        json_data = json.dumps(data).encode()
        encryption_key = self._derive_key(password)
        encrypted = self._encrypt_key(json_data, encryption_key)
        
        with open(filepath, 'wb') as f:
            f.write(encrypted)
    
    @classmethod
    def load(cls, filepath: str, password: str) -> 'Wallet':
        """Load wallet from encrypted file"""
        with open(filepath, 'rb') as f:
            encrypted = f.read()
        
        # Decrypt
        temp_wallet = cls(name="temp")
        encryption_key = temp_wallet._derive_key(password)
        decrypted = temp_wallet._decrypt_key(encrypted, encryption_key)
        
        data = json.loads(decrypted.decode())
        
        wallet = cls(
            name=data['name'],
            default_account=data.get('default_account'),
            created_at=data.get('created_at', 0)
        )
        
        for addr, acc_data in data['accounts'].items():
            wallet.accounts[addr] = WalletAccount(
                name=acc_data['name'],
                address=acc_data['address'],
                public_key=bytes.fromhex(acc_data['public_key']),
                secret_key=bytes.fromhex(acc_data['secret_key']),
                kyber_public=bytes.fromhex(acc_data['kyber_public']),
                kyber_secret=bytes.fromhex(acc_data['kyber_secret']),
                created_at=acc_data.get('created_at', 0)
            )
        
        return wallet
    
    def __repr__(self) -> str:
        return f"Wallet(name={self.name}, accounts={len(self.accounts)})"
