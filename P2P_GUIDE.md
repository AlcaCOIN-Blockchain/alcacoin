# AlcaCOIN P2P Network Guide

## Overview

AlcaCOIN menggunakan jaringan P2P (Peer-to-Peer) seperti Bitcoin. Tidak ada server pusat - semua node saling terhubung dan sync blockchain secara otomatis.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      P2P NETWORK                            │
│                                                             │
│  [Seed Node] ←──→ [Node A] ←──→ [Node B]                   │
│       ↑              ↑              ↑                       │
│       └──────────────┼──────────────┘                       │
│                      │                                      │
│         [Miner 1] ←──┴──→ [Miner 2]                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Start Seed Node (Bootstrap)

Seed node adalah node pertama yang membantu node lain menemukan peers.

```bash
python start_p2p.py seed
```

### 2. Start Miner

Di terminal lain, jalankan miner yang connect ke seed node:

```bash
python start_p2p.py mine -c localhost:26260
```

### 3. Start More Miners

Tambah miner lain untuk test network:

```bash
# Terminal 3
python start_p2p.py mine -c localhost:26260 -p 26262

# Terminal 4  
python start_p2p.py mine -c localhost:26260 -p 26263
```

## Commands

### Seed Node
```bash
python start_p2p.py seed [-p PORT]
```
- Default port: 26260
- Seed node membantu node baru menemukan peers

### Full Node
```bash
python start_p2p.py node [-p PORT] [-c SEED:PORT]
```
- Sync dan relay blocks/transactions
- Tidak mining

### Miner
```bash
python start_p2p.py mine [-p PORT] [-c SEED:PORT] [-a ADDRESS]
```
- Mining + full node
- Broadcast blocks ke network

## How It Works

1. **Node Discovery**: Node baru connect ke seed node, lalu dapat list peers lain
2. **Blockchain Sync**: Node baru download blockchain dari peers
3. **Mining**: Miner cari nonce yang valid, broadcast block ke network
4. **Block Propagation**: Block baru di-relay ke semua peers
5. **Consensus**: Semua node verify dan accept block yang valid

## Network Protocol

- **Port**: 26260 (default)
- **Protocol**: TCP
- **Message Format**: MAGIC(4) + TYPE(1) + LENGTH(4) + PAYLOAD

### Message Types
- VERSION/VERACK: Handshake
- PING/PONG: Keep-alive
- GETADDR/ADDR: Peer discovery
- GETBLOCKS/INV/GETDATA/BLOCK: Blockchain sync
- NEWBLOCK/NEWTX: Broadcast new data

## For Production

1. **Run Seed Nodes**: Deploy 2-3 seed nodes di VPS berbeda
2. **Update DEFAULT_SEEDS**: Edit `miner/p2p_miner.py` dengan IP seed nodes
3. **Open Firewall**: Port 26260 TCP
4. **Website**: Connect website ke salah satu node untuk read blockchain data

## Troubleshooting

**No peers found?**
- Pastikan seed node running
- Check firewall/port
- Gunakan `-c` untuk specify seed node

**Blocks not syncing?**
- Wait beberapa detik untuk handshake
- Check log untuk errors

**Mining but no rewards?**
- Block mungkin sudah ditemukan peer lain
- Normal di network dengan banyak miners
