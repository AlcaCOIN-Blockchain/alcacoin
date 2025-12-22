# AlcaCOIN ($ALCA) - Mining Repository

```
     █████╗ ██╗      ██████╗ █████╗  ██████╗ ██████╗ ██╗███╗   ██╗
    ██╔══██╗██║     ██╔════╝██╔══██╗██╔════╝██╔═══██╗██║████╗  ██║
    ███████║██║     ██║     ███████║██║     ██║   ██║██║██╔██╗ ██║
    ██╔══██║██║     ██║     ██╔══██║██║     ██║   ██║██║██║╚██╗██║
    ██║  ██║███████╗╚██████╗██║  ██║╚██████╗╚██████╔╝██║██║ ╚████║
    ╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝
```

**"The Future of Digital Sound Money"**

Created by Ario Nakamura | 2026

## 🚀 Quick Start Mining

```bash
# Clone repository
git clone https://github.com/AlcaCOIN-Blockchain/alcacoin.git
cd alcacoin

# Install dependencies
pip install -r requirements.txt

# Start mining (connect to server)
python miner/pow_miner.py --server http://SERVER_URL
```

## ⛏️ Mining Guide

See [MINING_README.md](MINING_README.md) for complete mining documentation.

### Quick Commands

```bash
# Mine with wallet setup (recommended)
python miner/pow_miner.py --server http://localhost:8080

# Mine with existing address
python miner/pow_miner.py --server http://localhost:8080 --address alca1your_address

# Mine locally (standalone mode)
python miner/pow_miner.py
```

### Interactive Commands

Once miner is running:
- `start` - Start mining
- `stop` - Stop mining
- `stats` - Show statistics
- `quit` - Exit

## 💰 Mining Rewards

| Era | Block Range | Reward |
|-----|-------------|--------|
| Era 1 | 0 - 1,049,999 | 10 ALCA |
| Era 2 | 1,050,000 - 2,099,999 | 5 ALCA |
| Era 3 | 2,100,000 - 3,149,999 | 2.5 ALCA |
| Era 4+ | Continues halving | ... |

## 🔐 Security Features

- **Post-Quantum Signatures**: CRYSTALS-Dilithium
- **Key Exchange**: CRYSTALS-Kyber
- **Hash Function**: SHA3-256/512
- **Wallet**: BIP39 seed phrases (12 words)

## 📊 Tokenomics

- **Total Supply**: 33,978,310 ALCA
- **Block Time**: ~60 seconds
- **Halving**: Every 1,050,000 blocks (~2 years)
- **Algorithm**: SHA3-256 Proof of Work

## 🌐 Links

- Website: https://alcacoin.network
- Discord: https://discord.gg/Gedunee3
- GitHub: https://github.com/AlcaCOIN-Blockchain/alcacoin

## 📁 Project Structure

```
alcacoin/
├── miner/
│   └── pow_miner.py      # PoW Miner (main mining script)
├── core/
│   ├── blockchain.py     # Blockchain logic
│   ├── block.py          # Block structure
│   └── transaction.py    # Transaction handling
├── consensus/
│   └── pow.py            # Proof of Work consensus
├── crypto/
│   ├── dilithium.py      # Post-quantum signatures
│   ├── kyber.py          # Post-quantum encryption
│   └── hash.py           # SHA3 hashing
├── wallet/
│   └── wallet.py         # Wallet implementation
├── config.py             # Network configuration
├── requirements.txt      # Python dependencies
├── MINING_README.md      # Mining documentation
└── README.md             # This file
```

## License

MIT License - AlcaCOIN Foundation 2026

---

*"The future of money is not in the hands of the few, but in the code of the many."*
— Ario Nakamura
