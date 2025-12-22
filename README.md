# AlcaCOIN ($ALCA)

```
     █████╗ ██╗      ██████╗ █████╗  ██████╗ ██████╗ ██╗███╗   ██╗
    ██╔══██╗██║     ██╔════╝██╔══██╗██╔════╝██╔═══██╗██║████╗  ██║
    ███████║██║     ██║     ███████║██║     ██║   ██║██║██╔██╗ ██║
    ██╔══██║██║     ██║     ██╔══██║██║     ██║   ██║██║██║╚██╗██║
    ██║  ██║███████╗╚██████╗██║  ██║╚██████╗╚██████╔╝██║██║ ╚████║
    ╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝
```

**Bitcoin-Style Cryptocurrency with Post-Quantum Security**

Created by Ario Nakamura | 2026

---

## 🌟 Overview

AlcaCOIN adalah cryptocurrency yang mengadopsi model Bitcoin dengan keamanan post-quantum:

- **Proof-of-Work** - SHA3-256 mining (seperti Bitcoin)
- **Post-Quantum** - CRYSTALS-Dilithium signatures
- **P2P Network** - Decentralized, Bitcoin-style
- **Identity System** - Miner wajib punya username

## 📊 Specifications

| Parameter | Value |
|-----------|-------|
| Total Supply | 33,978,310 ALCA |
| Block Time | ~60 seconds |
| Initial Reward | 10 ALCA |
| Halving | Every 1,050,000 blocks (~2 years) |
| Algorithm | SHA3-256 Proof-of-Work |
| Signatures | CRYSTALS-Dilithium (post-quantum) |
| Smallest Unit | 1 Nakamoto = 0.00000001 ALCA |

## 🚀 Quick Start

### Prerequisites
```bash
pip install -r requirements.txt
```

### Start Mining
```bash
python run_miner.py
```

Saat pertama kali mining, sistem akan:
1. Meminta **Username** (3-20 karakter, alphanumeric + _ -)
2. Generate **address** dan **seed phrase** (12 kata)
3. Otomatis connect ke P2P network
4. Simpan seed phrase dengan aman!

### Run Full Node
```bash
python run_node.py --port 26260
```

### Start Website
```bash
cd website
python app.py
```

## ⛏️ Mining Guide

### Halving Schedule

| Era | Block Range | Reward | Duration |
|-----|-------------|--------|----------|
| 1 | 0 - 1,049,999 | 10 ALCA | ~2 years |
| 2 | 1,050,000 - 2,099,999 | 5 ALCA | ~2 years |
| 3 | 2,100,000 - 3,149,999 | 2.5 ALCA | ~2 years |
| 4+ | Continues halving... | ... | ... |

### Difficulty Adjustment
- Adjusted every **10 blocks**
- Target: **60 seconds** per block
- Max change: **4x** per adjustment

## 🔐 Security Features

### Post-Quantum Cryptography
- **Signatures**: CRYSTALS-Dilithium (NIST standard)
- **Hash**: SHA3-256/512 (Keccak)
- **Wallet**: BIP39 seed phrases (12 words)

### Wallet Registration
Semua miner **WAJIB** mendaftar dengan username:
- Block dari miner tanpa username = **DITOLAK**
- Username tampil di rich list dan block explorer
- Nama disimpan on-chain (immutable)
- Mencegah spam mining

### Name Change
- Fee: **5 ALCA** (100% burned)
- Nama baru harus unik
- Riwayat nama disimpan

## 📁 Project Structure

```
alcacoin/
├── core/               # Blockchain core
│   ├── blockchain.py   # Main blockchain logic
│   ├── block.py        # Block structure
│   ├── transaction.py  # Transaction handling
│   └── wallet_registry.py  # Wallet registration
├── consensus/
│   └── pow.py          # Proof-of-Work
├── crypto/
│   ├── dilithium.py    # Post-quantum signatures
│   ├── hash.py         # SHA3 hashing
│   └── mnemonic.py     # BIP39 seed phrases
├── network/
│   └── p2p_node.py     # P2P networking
├── miner/
│   └── p2p_miner.py    # Mining implementation
├── website/            # Web interface
├── run_miner.py        # Start mining
├── run_node.py         # Start full node
├── config.py           # Network config
├── WHITEPAPER.md       # Technical whitepaper
└── README.md           # This file
```

## 💰 Tokenomics

### Distribution
```
Mining Rewards:     70% (23,784,817 ALCA)
Ecosystem Fund:     15% (5,096,746 ALCA)
Foundation:          8% (2,718,265 ALCA)
Contributors:        5% (1,698,916 ALCA)
Security Fund:       2% (679,566 ALCA)
```

### Fee Structure
```
Minimum Fee: 0.00001 ALCA

Distribution:
├── 70% BURNED 🔥
├── 20% Miner
└── 10% Ecosystem

Special Fees:
├── Name Change: 5 ALCA (100% burned)
└── Token Creation: TBD
```

## 🌐 Network

### P2P Protocol
- **Port**: 26260 (default)
- **Protocol**: TCP (Bitcoin-style)
- **Max Peers**: 50
- **Consensus**: Longest chain rule

### Message Types
- VERSION/VERACK - Handshake
- GETBLOCKS/BLOCK - Block sync
- NEWTX/NEWBLOCK - Broadcasting
- PING/PONG - Keep-alive

## 📖 Documentation

- [WHITEPAPER.md](WHITEPAPER.md) - Technical whitepaper
- [MINING_README.md](MINING_README.md) - Mining guide
- [P2P_GUIDE.md](P2P_GUIDE.md) - P2P network guide
- [MINER_WALLET_GUIDE.md](MINER_WALLET_GUIDE.md) - Wallet setup

## 🔗 Links

- **Website**: https://alcacoin.network
- **Discord**: https://discord.gg/alcacoin
- **GitHub**: https://github.com/AlcaCOIN-Blockchain/alcacoin

## License

MIT License - AlcaCOIN Foundation 2026

---

*"The future of money is not in the hands of the few, but in the code of the many."*
— Ario Nakamura
