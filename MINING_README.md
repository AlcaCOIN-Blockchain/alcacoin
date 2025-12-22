# AlcaCOIN Mining Guide

Mine AlcaCOIN cryptocurrency using Proof of Work (PoW) with P2P network.

## 🚀 Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/AlcaCOIN-Blockchain/alcacoin.git
cd alcacoin
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Start Mining
```bash
python run_miner.py
```

That's it! The miner will guide you through wallet setup.

## 📝 First Time Setup

When you run `python run_miner.py` for the first time:

### Step 1: Create Wallet Name
```
Enter wallet name (3-20 chars, letters/numbers/_/- only): MyMiner
```
- Name must be **unique** across the entire network
- Name is registered **on-chain** (stored in blockchain)
- 3-20 characters, alphanumeric + underscore + hyphen only

### Step 2: Set Password
```
Set password (min 8 chars): ********
Confirm password: ********
```

### Step 3: Save Seed Phrase
```
============================================================
⚠️  IMPORTANT: SAVE YOUR SEED PHRASE!
============================================================

  apple banana cherry dog elephant fish grape house ice jump kite lemon

============================================================
```
**CRITICAL**: Write down your 12-word seed phrase and keep it safe!

### Step 4: Mining Starts Automatically
```
[Miner] Starting mining...
[Miner] Block 13502 | Difficulty: 4 | Hashrate: 125.5 KH/s
```

## 🔧 Mining Options

### Basic Mining (Recommended)
```bash
python run_miner.py
```

### With Custom Threads
```bash
python run_miner.py --threads 4
```

### Connect to Specific Node
```bash
python run_miner.py --node 192.168.1.100:9333
```

### All Options
```bash
python run_miner.py --help
```

| Option | Description |
|--------|-------------|
| `--threads N` | Number of mining threads (default: CPU cores) |
| `--node HOST:PORT` | Connect to specific P2P node |
| `--data-dir PATH` | Custom data directory |

## 💰 Mining Rewards

| Era | Block Range | Reward | Total Supply |
|-----|-------------|--------|--------------|
| Era 1 | 0 - 1,049,999 | 10 ALCA | 10,500,000 |
| Era 2 | 1,050,000 - 2,099,999 | 5 ALCA | 5,250,000 |
| Era 3 | 2,100,000 - 3,149,999 | 2.5 ALCA | 2,625,000 |
| Era 4+ | Continues halving... | | |

**Total Supply**: 33,978,310 ALCA (21M × Golden Ratio φ)

## 🔐 Wallet Management

### Wallet File Location
Your wallet is saved at: `miner_wallet.json`

### Import Existing Wallet
If you have a seed phrase from another device:
1. Delete or rename `miner_wallet.json`
2. Run `python run_miner.py`
3. Choose "Import wallet" option
4. Enter your 12-word seed phrase

### Change Wallet Name
- Go to website: `http://localhost:8080/wallet`
- Import your wallet
- Click edit name button
- Pay 5 ALCA fee (burned)

## 🌐 P2P Network

The miner automatically:
- Connects to P2P network
- Syncs blockchain from peers
- Broadcasts mined blocks
- Registers your wallet name on-chain

### Check Network Status
Your miner shows:
```
[P2P] Connected to 3 peers
[Sync] Height: 13502 | Peers: 3
```

## 📊 Mining Statistics

While mining, you'll see:
```
[Miner] Block 13502 | Diff: 4 | Rate: 125.5 KH/s | Shares: 5
```

- **Block**: Current block being mined
- **Diff**: Network difficulty
- **Rate**: Your hashrate (KH/s = thousand hashes/second)
- **Shares**: Valid shares found

## ⚙️ System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4 GB | 8 GB |
| Storage | 5 GB | 20 GB |
| Network | 1 Mbps | 10 Mbps |
| Python | 3.8+ | 3.10+ |

## 🔍 Troubleshooting

### "Name already taken"
Choose a different wallet name - someone else registered it first.

### "Cannot connect to peers"
- Check internet connection
- Firewall may be blocking port 9333
- Try: `python run_miner.py --node <known-node-ip>:9333`

### "Wallet file corrupted"
1. Backup your seed phrase
2. Delete `miner_wallet.json`
3. Re-import using seed phrase

### Low Hashrate
- Close other CPU-intensive programs
- Try adjusting threads: `--threads N`

## 📱 Check Your Balance

### Option 1: Website
Visit `http://localhost:8080/wallet` and import your wallet

### Option 2: Explorer
Visit `http://localhost:8080/accounts` and search your address

## 🔗 Links

- **Discord**: https://discord.gg/Gedunee3
- **GitHub**: https://github.com/AlcaCOIN-Blockchain/alcacoin
- **Website**: https://alcacoin.org

## 📄 License

MIT License - Free to use and modify
