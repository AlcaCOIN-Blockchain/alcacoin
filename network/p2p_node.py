"""
AlcaCOIN P2P Node - Bitcoin-style decentralized network
Real P2P implementation using TCP sockets
"""
import asyncio
import json
import time
import hashlib
import os
import sys
import struct
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from enum import IntEnum
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crypto.hash import sha3_256


# ============================================
# CONSTANTS
# ============================================
PROTOCOL_VERSION = 1
NETWORK_MAGIC = b'ALCA'  # Network identifier
DEFAULT_PORT = 26260
MAX_PEERS = 50
PING_INTERVAL = 30  # seconds
PEER_TIMEOUT = 120  # seconds


class MessageType(IntEnum):
    """P2P Message Types"""
    # Handshake
    VERSION = 1
    VERACK = 2
    
    # Peer discovery
    GETADDR = 10
    ADDR = 11
    
    # Ping/Pong
    PING = 20
    PONG = 21
    
    # Blockchain sync
    GETBLOCKS = 30
    INV = 31
    GETDATA = 32
    BLOCK = 33
    TX = 34
    
    # Mining
    NEWBLOCK = 40
    NEWTX = 41
    
    # Wallet Registry Sync
    GETREGISTRY = 50      # Request wallet registry
    REGISTRY = 51         # Send wallet registry data
    NEWWALLET = 52        # Broadcast new wallet registration


@dataclass
class Peer:
    """Connected peer information"""
    host: str
    port: int
    reader: Optional[asyncio.StreamReader] = None
    writer: Optional[asyncio.StreamWriter] = None
    version: int = 0
    height: int = 0
    last_seen: float = 0
    is_outbound: bool = True
    handshake_complete: bool = False
    # Rate limiting
    messages_received: int = 0
    last_message_time: float = 0
    banned_until: float = 0
    
    @property
    def address(self) -> str:
        return f"{self.host}:{self.port}"
    
    @property
    def id(self) -> str:
        return sha3_256(self.address)[:16]
    
    def is_banned(self) -> bool:
        return time.time() < self.banned_until
    
    def check_rate_limit(self, max_per_second: int = 500) -> bool:
        """Check if peer is sending too many messages"""
        now = time.time()
        if now - self.last_message_time > 1.0:
            self.messages_received = 0
            self.last_message_time = now
        
        self.messages_received += 1
        return self.messages_received <= max_per_second


@dataclass
class NetworkMessage:
    """P2P Network Message"""
    msg_type: MessageType
    payload: bytes
    
    def serialize(self) -> bytes:
        """Serialize message for network transmission"""
        # Format: MAGIC(4) + TYPE(1) + LENGTH(4) + PAYLOAD
        header = NETWORK_MAGIC + struct.pack('>BI', self.msg_type, len(self.payload))
        return header + self.payload
    
    @classmethod
    def deserialize(cls, data: bytes) -> Optional['NetworkMessage']:
        """Deserialize message from network"""
        if len(data) < 9:
            return None
        
        magic = data[:4]
        if magic != NETWORK_MAGIC:
            return None
        
        msg_type = data[4]
        payload_len = struct.unpack('>I', data[5:9])[0]
        
        if len(data) < 9 + payload_len:
            return None
        
        payload = data[9:9 + payload_len]
        
        return cls(msg_type=MessageType(msg_type), payload=payload)



class P2PNode:
    """
    AlcaCOIN P2P Node
    
    Bitcoin-style decentralized node that:
    - Connects to other nodes
    - Syncs blockchain
    - Broadcasts transactions and blocks
    - Discovers new peers
    """
    
    def __init__(
        self,
        host: str = '0.0.0.0',
        port: int = DEFAULT_PORT,
        data_dir: str = './data',
        seed_nodes: List[Tuple[str, int]] = None
    ):
        self.host = host
        self.port = port
        self.data_dir = data_dir
        self.node_id = sha3_256(f"{host}:{port}:{time.time()}")[:16]
        
        # Peer management
        self.peers: Dict[str, Peer] = {}
        self.known_addresses: Set[Tuple[str, int]] = set()
        self.banned_addresses: Set[str] = set()
        
        # Seed nodes (bootstrap)
        self.seed_nodes = seed_nodes or []
        
        # Blockchain data (will be injected)
        self.blockchain = None
        self.mempool: Dict[str, dict] = {}
        
        # Orphan blocks (blocks waiting for parent)
        self.orphan_blocks: Dict[str, dict] = {}  # parent_hash -> block
        
        # Server
        self.server = None
        self.running = False
        
        # Callbacks
        self.on_new_block = None
        self.on_new_tx = None
        self.on_peer_connected = None
        self.on_peer_disconnected = None
        
        # Stats
        self.stats = {
            'blocks_received': 0,
            'blocks_sent': 0,
            'txs_received': 0,
            'txs_sent': 0,
            'bytes_received': 0,
            'bytes_sent': 0
        }
        
        # Ensure data directory exists
        os.makedirs(data_dir, exist_ok=True)
        self._load_known_peers()
    
    def _load_known_peers(self):
        """Load known peers from file"""
        peers_file = os.path.join(self.data_dir, 'peers.json')
        if os.path.exists(peers_file):
            try:
                with open(peers_file, 'r') as f:
                    data = json.load(f)
                    for addr in data.get('peers', []):
                        host, port = addr.split(':')
                        self.known_addresses.add((host, int(port)))
            except:
                pass
    
    def _save_known_peers(self):
        """Save known peers to file"""
        peers_file = os.path.join(self.data_dir, 'peers.json')
        try:
            peers = [f"{h}:{p}" for h, p in self.known_addresses]
            with open(peers_file, 'w') as f:
                json.dump({'peers': peers}, f)
        except:
            pass
    
    async def start(self):
        """Start the P2P node"""
        self.running = True
        
        print(f"\n{'='*60}")
        print(f"🌐 AlcaCOIN P2P Node Starting")
        print(f"{'='*60}")
        print(f"  Node ID: {self.node_id}")
        print(f"  Listen:  {self.host}:{self.port}")
        print(f"{'='*60}\n")
        
        # Start server
        self.server = await asyncio.start_server(
            self._handle_connection,
            self.host,
            self.port
        )
        
        print(f"[P2P] Server listening on {self.host}:{self.port}")
        
        # Connect to seed nodes
        asyncio.create_task(self._connect_to_seeds())
        
        # Start background tasks
        asyncio.create_task(self._peer_maintenance())
        asyncio.create_task(self._ping_peers())
        
        # Keep running
        async with self.server:
            await self.server.serve_forever()
    
    async def stop(self):
        """Stop the P2P node"""
        print("[P2P] Stopping node...")
        self.running = False
        
        # Disconnect all peers
        for peer in list(self.peers.values()):
            await self._disconnect_peer(peer)
        
        # Stop server
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        self._save_known_peers()
        print("[P2P] Node stopped")
    
    async def _connect_to_seeds(self):
        """Connect to seed nodes"""
        await asyncio.sleep(1)  # Wait for server to start
        
        for host, port in self.seed_nodes:
            if len(self.peers) >= MAX_PEERS:
                break
            await self._connect_to_peer(host, port)
        
        # Also connect to known peers
        for host, port in list(self.known_addresses)[:10]:
            if len(self.peers) >= MAX_PEERS:
                break
            if f"{host}:{port}" not in self.peers:
                await self._connect_to_peer(host, port)
    
    async def _connect_to_peer(self, host: str, port: int) -> bool:
        """Connect to a peer"""
        address = f"{host}:{port}"
        
        if address in self.peers:
            return True
        
        if address in self.banned_addresses:
            return False
        
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=10
            )
            
            peer = Peer(
                host=host,
                port=port,
                reader=reader,
                writer=writer,
                is_outbound=True,
                last_seen=time.time()
            )
            
            self.peers[address] = peer
            self.known_addresses.add((host, port))
            
            # Send version message
            await self._send_version(peer)
            
            # Start handling messages from this peer
            asyncio.create_task(self._handle_peer(peer))
            
            print(f"[P2P] Connected to {address}")
            
            if self.on_peer_connected:
                self.on_peer_connected(peer)
            
            return True
            
        except Exception as e:
            print(f"[P2P] Failed to connect to {address}: {e}")
            return False
    
    async def _handle_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle incoming connection"""
        addr = writer.get_extra_info('peername')
        host, port = addr[0], addr[1]
        address = f"{host}:{port}"
        
        if len(self.peers) >= MAX_PEERS:
            writer.close()
            await writer.wait_closed()
            return
        
        peer = Peer(
            host=host,
            port=port,
            reader=reader,
            writer=writer,
            is_outbound=False,
            last_seen=time.time()
        )
        
        self.peers[address] = peer
        print(f"[P2P] Incoming connection from {address}")
        
        if self.on_peer_connected:
            self.on_peer_connected(peer)
        
        await self._handle_peer(peer)
    
    async def _handle_peer(self, peer: Peer):
        """Handle messages from a peer"""
        buffer = b''
        
        try:
            while self.running and peer.address in self.peers:
                data = await asyncio.wait_for(
                    peer.reader.read(4096),
                    timeout=PEER_TIMEOUT
                )
                
                if not data:
                    break
                
                buffer += data
                self.stats['bytes_received'] += len(data)
                
                # Process complete messages
                while len(buffer) >= 9:
                    # Check magic
                    if buffer[:4] != NETWORK_MAGIC:
                        buffer = buffer[1:]  # Skip invalid byte
                        continue
                    
                    # Get payload length
                    payload_len = struct.unpack('>I', buffer[5:9])[0]
                    
                    if len(buffer) < 9 + payload_len:
                        break  # Wait for more data
                    
                    # Extract message
                    msg_data = buffer[:9 + payload_len]
                    buffer = buffer[9 + payload_len:]
                    
                    msg = NetworkMessage.deserialize(msg_data)
                    if msg:
                        peer.last_seen = time.time()
                        await self._handle_message(peer, msg)
        
        except asyncio.TimeoutError:
            print(f"[P2P] Peer {peer.address} timed out")
        except Exception as e:
            print(f"[P2P] Error with peer {peer.address}: {e}")
        
        await self._disconnect_peer(peer)
    
    async def _disconnect_peer(self, peer: Peer):
        """Disconnect from a peer"""
        address = peer.address
        
        if address in self.peers:
            del self.peers[address]
        
        try:
            if peer.writer:
                peer.writer.close()
                await peer.writer.wait_closed()
        except:
            pass
        
        print(f"[P2P] Disconnected from {address}")
        
        if self.on_peer_disconnected:
            self.on_peer_disconnected(peer)

    
    async def _handle_message(self, peer: Peer, msg: NetworkMessage):
        """Handle incoming message with rate limiting"""
        # Check if peer is banned
        if peer.is_banned():
            return
        
        # Rate limiting (500 msg/sec to allow fast block sync)
        if not peer.check_rate_limit(500):
            print(f"[P2P] Rate limit exceeded for {peer.address}, banning for 60s")
            peer.banned_until = time.time() + 60
            return
        
        handlers = {
            MessageType.VERSION: self._handle_version,
            MessageType.VERACK: self._handle_verack,
            MessageType.GETADDR: self._handle_getaddr,
            MessageType.ADDR: self._handle_addr,
            MessageType.PING: self._handle_ping,
            MessageType.PONG: self._handle_pong,
            MessageType.GETBLOCKS: self._handle_getblocks,
            MessageType.INV: self._handle_inv,
            MessageType.GETDATA: self._handle_getdata,
            MessageType.BLOCK: self._handle_block,
            MessageType.TX: self._handle_tx,
            MessageType.NEWBLOCK: self._handle_newblock,
            MessageType.NEWTX: self._handle_newtx,
            MessageType.GETREGISTRY: self._handle_getregistry,
            MessageType.REGISTRY: self._handle_registry,
            MessageType.NEWWALLET: self._handle_newwallet,
        }
        
        handler = handlers.get(msg.msg_type)
        if handler:
            await handler(peer, msg.payload)
    
    async def _send_message(self, peer: Peer, msg_type: MessageType, payload: bytes = b''):
        """Send message to peer"""
        if not peer.writer:
            return
        
        msg = NetworkMessage(msg_type=msg_type, payload=payload)
        data = msg.serialize()
        
        try:
            peer.writer.write(data)
            await peer.writer.drain()
            self.stats['bytes_sent'] += len(data)
        except Exception as e:
            print(f"[P2P] Failed to send to {peer.address}: {e}")
            await self._disconnect_peer(peer)
    
    async def _broadcast(self, msg_type: MessageType, payload: bytes, exclude: Peer = None):
        """Broadcast message to all peers"""
        for peer in list(self.peers.values()):
            if peer != exclude and peer.handshake_complete:
                await self._send_message(peer, msg_type, payload)
    
    # ============================================
    # MESSAGE HANDLERS
    # ============================================
    
    async def _send_version(self, peer: Peer):
        """Send version message"""
        height = self.blockchain.state.height if self.blockchain else 0
        
        payload = json.dumps({
            'version': PROTOCOL_VERSION,
            'node_id': self.node_id,
            'height': height,
            'timestamp': int(time.time()),
            'listen_port': self.port
        }).encode()
        
        await self._send_message(peer, MessageType.VERSION, payload)
    
    async def _handle_version(self, peer: Peer, payload: bytes):
        """Handle version message"""
        try:
            data = json.loads(payload.decode())
            peer.version = data.get('version', 0)
            peer.height = data.get('height', 0)
            
            # Send verack
            await self._send_message(peer, MessageType.VERACK)
            
            # If we initiated, send our version too
            if peer.is_outbound:
                pass  # Already sent
            else:
                await self._send_version(peer)
            
        except Exception as e:
            print(f"[P2P] Invalid version from {peer.address}: {e}")
    
    async def _handle_verack(self, peer: Peer, payload: bytes):
        """Handle version acknowledgment"""
        peer.handshake_complete = True
        print(f"[P2P] Handshake complete with {peer.address} (height: {peer.height})")
        
        # Request addresses
        await self._send_message(peer, MessageType.GETADDR)
        
        # Request wallet registry sync
        await self._send_message(peer, MessageType.GETREGISTRY)
        
        # Bitcoin-style: Sync blockchain if peer has more blocks
        if self.blockchain:
            our_height = self.blockchain.state.height
            if peer.height > our_height:
                print(f"[P2P] Peer has more blocks ({peer.height} > {our_height}), syncing...")
                await self._request_blocks(peer)
            elif peer.height < our_height:
                # We have more blocks, send inventory so peer can request
                print(f"[P2P] We have more blocks ({our_height} > {peer.height}), sending inv...")
                await self._send_block_inv(peer, peer.height + 1, our_height)
    
    async def _send_block_inv(self, peer: Peer, start: int, end: int):
        """Send inventory of blocks we have"""
        if not self.blockchain:
            return
        
        inv = []
        for h in range(start, min(end + 1, start + 500)):
            block = self.blockchain.get_block_by_height(h)
            if block:
                inv.append({'type': 'block', 'hash': block.block_hash, 'height': h})
        
        if inv:
            payload = json.dumps({'inventory': inv}).encode()
            await self._send_message(peer, MessageType.INV, payload)
    
    async def _handle_getaddr(self, peer: Peer, payload: bytes):
        """Handle address request"""
        # Send known addresses
        addresses = []
        for p in list(self.peers.values())[:20]:
            if p.handshake_complete and p != peer:
                addresses.append({'host': p.host, 'port': p.port})
        
        payload = json.dumps({'addresses': addresses}).encode()
        await self._send_message(peer, MessageType.ADDR, payload)
    
    async def _handle_addr(self, peer: Peer, payload: bytes):
        """Handle address list"""
        try:
            data = json.loads(payload.decode())
            for addr in data.get('addresses', []):
                host = addr.get('host')
                port = addr.get('port')
                if host and port:
                    self.known_addresses.add((host, port))
        except:
            pass
    
    async def _handle_ping(self, peer: Peer, payload: bytes):
        """Handle ping"""
        await self._send_message(peer, MessageType.PONG, payload)
    
    async def _handle_pong(self, peer: Peer, payload: bytes):
        """Handle pong"""
        peer.last_seen = time.time()
    
    async def _handle_getblocks(self, peer: Peer, payload: bytes):
        """Handle block request"""
        if not self.blockchain:
            return
        
        try:
            data = json.loads(payload.decode())
            start_height = data.get('start', 0)
            count = min(data.get('count', 100), 500)
            
            # Send inventory of blocks we have
            inv = []
            for h in range(start_height, min(start_height + count, self.blockchain.state.height + 1)):
                block = self.blockchain.get_block_by_height(h)
                if block:
                    inv.append({'type': 'block', 'hash': block.block_hash})
            
            payload = json.dumps({'inventory': inv}).encode()
            await self._send_message(peer, MessageType.INV, payload)
            
        except Exception as e:
            print(f"[P2P] Error handling getblocks: {e}")
    
    async def _handle_inv(self, peer: Peer, payload: bytes):
        """Handle inventory message - Bitcoin style"""
        try:
            data = json.loads(payload.decode())
            
            # Request data we don't have
            needed = []
            for item in data.get('inventory', []):
                item_type = item.get('type')
                item_hash = item.get('hash')
                
                if item_type == 'block':
                    # Check if we need this block
                    if self.blockchain:
                        existing = self.blockchain.get_block_by_hash(item_hash)
                        if not existing:
                            needed.append(item)
                elif item_type == 'tx':
                    if item_hash not in self.mempool:
                        needed.append(item)
            
            if needed:
                print(f"[P2P] Requesting {len(needed)} items from {peer.address}")
                payload = json.dumps({'items': needed}).encode()
                await self._send_message(peer, MessageType.GETDATA, payload)
                
        except Exception as e:
            print(f"[P2P] Error handling inv: {e}")
    
    async def _handle_getdata(self, peer: Peer, payload: bytes):
        """Handle data request"""
        if not self.blockchain:
            return
        
        try:
            data = json.loads(payload.decode())
            
            for item in data.get('items', []):
                item_type = item.get('type')
                item_hash = item.get('hash')
                
                if item_type == 'block':
                    block = self.blockchain.get_block_by_hash(item_hash)
                    if block:
                        block_data = json.dumps(block.to_dict()).encode()
                        await self._send_message(peer, MessageType.BLOCK, block_data)
                        self.stats['blocks_sent'] += 1
                
                elif item_type == 'tx':
                    if item_hash in self.mempool:
                        tx_data = json.dumps(self.mempool[item_hash]).encode()
                        await self._send_message(peer, MessageType.TX, tx_data)
                        self.stats['txs_sent'] += 1
                        
        except Exception as e:
            print(f"[P2P] Error handling getdata: {e}")
    
    async def _handle_block(self, peer: Peer, payload: bytes):
        """Handle received block - Bitcoin-style longest chain rule with on-chain name validation"""
        if not self.blockchain:
            return
        
        try:
            from core.block import Block
            from core.wallet_registry import get_registry
            
            data = json.loads(payload.decode())
            block = Block.from_dict(data)
            
            peer_addr = peer.address if peer else "internal"
            
            # Bitcoin-style validation
            # 1. Check if we already have this block
            existing = self.blockchain.get_block_by_hash(block.block_hash)
            if existing:
                return  # Already have it
            
            # 2. Get validator info
            registry = get_registry(self.data_dir)
            validator_address = block.header.validator
            validator_name = block.header.validator_name  # On-chain name from block
            
            # 3. Validate on-chain name if provided
            if validator_name:
                # Check name format
                if len(validator_name) < 3 or len(validator_name) > 20:
                    print(f"[P2P] Rejected block - invalid name length: {len(validator_name)}")
                    return
                
                if not validator_name.replace('_', '').replace('-', '').isalnum():
                    print(f"[P2P] Rejected block - invalid name format: {validator_name}")
                    return
                
                # Check if name is already taken on-chain by different address
                if registry.is_name_taken_on_chain(validator_name):
                    for w in registry.get_all():
                        if w.name.lower() == validator_name.lower() and w.on_chain:
                            if w.address != validator_address:
                                print(f"[P2P] Rejected block - name '{validator_name}' already on-chain")
                                return
                            break
            else:
                # No on-chain name - check if registered off-chain (legacy support)
                if not registry.is_registered(validator_address):
                    print(f"[P2P] Rejected block - miner {validator_address[:20]}... not registered!")
                    return
                validator_name = registry.get_name(validator_address)
            
            # 4. Verify block hash meets difficulty target
            from consensus.pow import ProofOfWork
            target = ProofOfWork.calculate_target(block.header.difficulty)
            hash_int = int(block.block_hash[:64], 16)
            
            if hash_int >= target:
                print(f"[P2P] Rejected block - invalid PoW from {peer_addr}")
                return
            
            # 5. Check previous block exists (or is genesis)
            if block.header.height > 0:
                prev_block = self.blockchain.get_block_by_hash(block.header.previous_hash)
                if not prev_block:
                    # Store as orphan and request parent
                    print(f"[P2P] Orphan block {block.header.height}, storing and requesting parent")
                    self.orphan_blocks[block.header.previous_hash] = data
                    if peer:
                        await self._request_blocks(peer)
                    return
            
            # 6. Longest chain rule - accept if extends our chain or is longer
            if block.header.height > self.blockchain.state.height:
                success, error = self.blockchain.add_block(block)
                
                if success:
                    self.stats['blocks_received'] += 1
                    print(f"[P2P] Accepted block {block.header.height} from {peer_addr} (miner: {validator_name})")
                    
                    if self.on_new_block:
                        self.on_new_block(block)
                    
                    # Check if any orphan blocks can now be processed
                    await self._process_orphans(block.block_hash)
                else:
                    print(f"[P2P] Rejected block: {error}")
            else:
                print(f"[P2P] Block {block.header.height} not longer than our chain ({self.blockchain.state.height})")
                
        except Exception as e:
            print(f"[P2P] Error handling block: {e}")
    
    async def _process_orphans(self, parent_hash: str):
        """Process orphan blocks that were waiting for this parent"""
        if parent_hash in self.orphan_blocks:
            orphan_data = self.orphan_blocks.pop(parent_hash)
            print(f"[P2P] Processing orphan block...")
            
            # Re-process the orphan block
            payload = json.dumps(orphan_data).encode()
            # Create a dummy peer for internal processing
            await self._handle_block(None, payload)
    
    async def _handle_tx(self, peer: Peer, payload: bytes):
        """Handle received transaction - validate and relay (Bitcoin-style)"""
        try:
            data = json.loads(payload.decode())
            tx_hash = data.get('tx_hash')
            
            if not tx_hash:
                return
            
            # Check if we already have this TX
            if tx_hash in self.mempool:
                return  # Already have it
            
            # Basic validation
            sender = data.get('sender')
            recipient = data.get('recipient')
            amount = data.get('amount', 0)
            
            peer_addr = peer.address if peer else "internal"
            
            if not sender or not recipient:
                print(f"[P2P] Invalid TX (missing fields) from {peer_addr}")
                return
            
            if not sender.startswith('alca1') or not recipient.startswith('alca1'):
                print(f"[P2P] Invalid TX (bad address) from {peer_addr}")
                return
            
            if amount <= 0:
                print(f"[P2P] Invalid TX (bad amount) from {peer_addr}")
                return
            
            # Verify signature if present
            signature = data.get('signature')
            if signature:
                # In production, verify signature here
                pass
            
            # Add to mempool
            self.mempool[tx_hash] = data
            self.stats['txs_received'] += 1
            
            print(f"[P2P] New TX {tx_hash[:16]}... ({amount/10**8:.4f} ALCA)")
            
            if self.on_new_tx:
                self.on_new_tx(data)
            
            # Relay to other peers (Bitcoin-style propagation)
            if peer:
                await self._broadcast(MessageType.NEWTX, payload, exclude=peer)
                    
        except Exception as e:
            print(f"[P2P] Error handling tx: {e}")
    
    async def _handle_newblock(self, peer: Peer, payload: bytes):
        """Handle new block announcement"""
        await self._handle_block(peer, payload)
        
        # Relay to other peers
        await self._broadcast(MessageType.NEWBLOCK, payload, exclude=peer)
    
    async def _handle_newtx(self, peer: Peer, payload: bytes):
        """Handle new transaction announcement"""
        await self._handle_tx(peer, payload)
        
        # Relay to other peers
        await self._broadcast(MessageType.NEWTX, payload, exclude=peer)

    
    # ============================================
    # PUBLIC API
    # ============================================
    
    async def _request_blocks(self, peer: Peer):
        """Request blocks from peer - Bitcoin style"""
        if not self.blockchain or not peer:
            return
        
        start = self.blockchain.state.height + 1
        print(f"[P2P] Requesting blocks from height {start} from {peer.address}")
        payload = json.dumps({'start': start, 'count': 500}).encode()
        await self._send_message(peer, MessageType.GETBLOCKS, payload)
    
    async def broadcast_block(self, block):
        """Broadcast new block to network"""
        block_data = json.dumps(block.to_dict()).encode()
        await self._broadcast(MessageType.NEWBLOCK, block_data)
        self.stats['blocks_sent'] += 1
        print(f"[P2P] Broadcasted block {block.header.height}")
    
    async def broadcast_tx(self, tx: dict):
        """Broadcast new transaction to network"""
        tx_hash = tx.get('tx_hash')
        if tx_hash:
            self.mempool[tx_hash] = tx
        
        tx_data = json.dumps(tx).encode()
        await self._broadcast(MessageType.NEWTX, tx_data)
        self.stats['txs_sent'] += 1
    
    def get_peer_count(self) -> int:
        """Get number of connected peers"""
        return len([p for p in self.peers.values() if p.handshake_complete])
    
    def get_peers(self) -> List[dict]:
        """Get list of connected peers"""
        return [
            {
                'address': p.address,
                'height': p.height,
                'version': p.version,
                'last_seen': p.last_seen,
                'outbound': p.is_outbound
            }
            for p in self.peers.values()
            if p.handshake_complete
        ]
    
    def get_stats(self) -> dict:
        """Get node statistics"""
        return {
            'node_id': self.node_id,
            'peers': self.get_peer_count(),
            'known_addresses': len(self.known_addresses),
            **self.stats
        }
    
    # ============================================
    # BACKGROUND TASKS
    # ============================================
    
    async def _peer_maintenance(self):
        """Maintain peer connections"""
        while self.running:
            await asyncio.sleep(30)
            
            # Remove stale peers
            now = time.time()
            for peer in list(self.peers.values()):
                if now - peer.last_seen > PEER_TIMEOUT:
                    await self._disconnect_peer(peer)
            
            # Connect to more peers if needed
            if len(self.peers) < MAX_PEERS // 2:
                for host, port in list(self.known_addresses)[:5]:
                    if f"{host}:{port}" not in self.peers:
                        await self._connect_to_peer(host, port)
                        if len(self.peers) >= MAX_PEERS // 2:
                            break
            
            # Cleanup old orphan blocks (keep max 100, remove oldest)
            if len(self.orphan_blocks) > 100:
                # Remove half of orphan blocks
                keys_to_remove = list(self.orphan_blocks.keys())[:50]
                for key in keys_to_remove:
                    del self.orphan_blocks[key]
                print(f"[P2P] Cleaned up {len(keys_to_remove)} old orphan blocks")
            
            self._save_known_peers()
    
    async def _ping_peers(self):
        """Ping peers periodically"""
        while self.running:
            await asyncio.sleep(PING_INTERVAL)
            
            nonce = str(time.time()).encode()
            for peer in list(self.peers.values()):
                if peer.handshake_complete:
                    await self._send_message(peer, MessageType.PING, nonce)
    
    # ============================================
    # WALLET REGISTRY SYNC
    # ============================================
    
    async def _handle_getregistry(self, peer: Peer, payload: bytes):
        """Handle request for wallet registry - send our registry data"""
        try:
            from core.wallet_registry import get_registry
            registry = get_registry(self.data_dir)
            
            # Send all registered wallets
            wallets = []
            for wallet in registry.get_all():
                wallets.append({
                    'address': wallet.address,
                    'name': wallet.name,
                    'created_at': wallet.created_at,
                    'is_miner': wallet.is_miner
                })
            
            payload = json.dumps({'wallets': wallets}).encode()
            await self._send_message(peer, MessageType.REGISTRY, payload)
            print(f"[P2P] Sent {len(wallets)} wallet registrations to {peer.address}")
            
        except Exception as e:
            print(f"[P2P] Error handling getregistry: {e}")
    
    async def _handle_registry(self, peer: Peer, payload: bytes):
        """Handle received wallet registry - merge with ours using first-come-first-served"""
        try:
            from core.wallet_registry import get_registry, RegisteredWallet
            registry = get_registry(self.data_dir)
            
            data = json.loads(payload.decode())
            wallets = data.get('wallets', [])
            
            added = 0
            conflicts = 0
            
            for w in wallets:
                address = w.get('address')
                name = w.get('name')
                created_at = w.get('created_at', 0)
                is_miner = w.get('is_miner', False)
                
                if not address or not name:
                    continue
                
                # Check if address already registered
                if registry.is_registered(address):
                    continue  # Already have this address
                
                # Check if name already taken - first-come-first-served by timestamp
                if registry.name_exists(name):
                    # Check who registered first
                    existing = None
                    for wallet in registry.get_all():
                        if wallet.name.lower() == name.lower():
                            existing = wallet
                            break
                    
                    if existing and existing.created_at <= created_at:
                        # Our registration is older, keep ours
                        conflicts += 1
                        continue
                    elif existing:
                        # Their registration is older, but we can't remove ours
                        # In production, this would need consensus mechanism
                        conflicts += 1
                        continue
                
                # Register the wallet
                registry.wallets[address] = RegisteredWallet(
                    address=address,
                    name=name,
                    created_at=created_at,
                    is_miner=is_miner
                )
                added += 1
            
            if added > 0:
                registry._save()
                print(f"[P2P] Merged {added} wallet registrations from {peer.address}")
            
            if conflicts > 0:
                print(f"[P2P] {conflicts} name conflicts resolved (first-come-first-served)")
                
        except Exception as e:
            print(f"[P2P] Error handling registry: {e}")
    
    async def _handle_newwallet(self, peer: Peer, payload: bytes):
        """Handle new wallet registration broadcast"""
        try:
            from core.wallet_registry import get_registry, RegisteredWallet
            registry = get_registry(self.data_dir)
            
            data = json.loads(payload.decode())
            address = data.get('address')
            name = data.get('name')
            created_at = data.get('created_at', time.time())
            is_miner = data.get('is_miner', False)
            
            if not address or not name:
                return
            
            # Check if we already have this
            if registry.is_registered(address):
                return
            
            # Check name conflict - first-come-first-served
            if registry.name_exists(name):
                existing = None
                for wallet in registry.get_all():
                    if wallet.name.lower() == name.lower():
                        existing = wallet
                        break
                
                if existing and existing.created_at <= created_at:
                    print(f"[P2P] Rejected wallet '{name}' - name already taken (first-come-first-served)")
                    return
            
            # Register
            registry.wallets[address] = RegisteredWallet(
                address=address,
                name=name,
                created_at=created_at,
                is_miner=is_miner
            )
            registry._save()
            
            print(f"[P2P] New wallet registered: {name} ({address[:20]}...)")
            
            # Relay to other peers
            await self._broadcast(MessageType.NEWWALLET, payload, exclude=peer)
            
        except Exception as e:
            print(f"[P2P] Error handling newwallet: {e}")
    
    async def broadcast_wallet_registration(self, address: str, name: str, is_miner: bool = False):
        """Broadcast new wallet registration to network"""
        payload = json.dumps({
            'address': address,
            'name': name,
            'created_at': time.time(),
            'is_miner': is_miner
        }).encode()
        
        await self._broadcast(MessageType.NEWWALLET, payload)
        print(f"[P2P] Broadcasted wallet registration: {name}")
    
    async def request_registry_sync(self):
        """Request wallet registry from peers"""
        for peer in list(self.peers.values()):
            if peer.handshake_complete:
                await self._send_message(peer, MessageType.GETREGISTRY)
                print(f"[P2P] Requested wallet registry from {peer.address}")
                break  # Only need from one peer


# ============================================
# SEED NODE
# ============================================

class SeedNode(P2PNode):
    """
    Seed Node - Bootstrap node for the network
    Always running, helps new nodes discover peers
    """
    
    def __init__(self, host: str = '0.0.0.0', port: int = DEFAULT_PORT):
        super().__init__(host=host, port=port, seed_nodes=[])
        self.is_seed = True
    
    async def start(self):
        """Start seed node"""
        print(f"\n{'='*60}")
        print(f"🌱 AlcaCOIN SEED NODE")
        print(f"{'='*60}")
        print(f"  Node ID: {self.node_id}")
        print(f"  Listen:  {self.host}:{self.port}")
        print(f"  This is a bootstrap node for the network")
        print(f"{'='*60}\n")
        
        await super().start()


# ============================================
# HELPER FUNCTIONS
# ============================================

def run_node(
    host: str = '0.0.0.0',
    port: int = DEFAULT_PORT,
    seeds: List[str] = None,
    blockchain = None
):
    """Run a P2P node"""
    seed_nodes = []
    if seeds:
        for s in seeds:
            if ':' in s:
                h, p = s.split(':')
                seed_nodes.append((h, int(p)))
            else:
                seed_nodes.append((s, DEFAULT_PORT))
    
    node = P2PNode(host=host, port=port, seed_nodes=seed_nodes)
    node.blockchain = blockchain
    
    asyncio.run(node.start())


def run_seed_node(host: str = '0.0.0.0', port: int = DEFAULT_PORT, blockchain = None):
    """Run a seed node"""
    node = SeedNode(host=host, port=port)
    node.blockchain = blockchain
    asyncio.run(node.start())


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='AlcaCOIN P2P Node')
    parser.add_argument('--host', default='0.0.0.0', help='Listen host')
    parser.add_argument('--port', '-p', type=int, default=DEFAULT_PORT, help='Listen port')
    parser.add_argument('--seed', action='store_true', help='Run as seed node')
    parser.add_argument('--connect', '-c', nargs='*', help='Seed nodes to connect to')
    
    args = parser.parse_args()
    
    # Import blockchain
    from core.blockchain import Blockchain
    blockchain = Blockchain()
    
    if args.seed:
        run_seed_node(args.host, args.port, blockchain)
    else:
        seeds = args.connect or []
        run_node(args.host, args.port, seeds, blockchain)
