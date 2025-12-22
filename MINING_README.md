# AlcaCOIN Miner

Mine AlcaCOIN cryptocurrency using Proof of Work (PoW) algorithm.

## 🔔 Get Server URL

**Join our Discord to get the mining server URL!**

👉 **Discord:** https://discord.com/invite/Gedunee3

Use `!server` command in Discord to see the current mining server URL.

## Requirements

- Python 3.8+
- pip
- requests library

## Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/AlcaCOIN-Blockchain/alcacoin.git
cd alcacoin
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Get Server URL
Join Discord: https://discord.com/invite/Gedunee3
Type `!server` to get the current mining server URL.

### 4. Start Mining
```bash
python miner/pow_miner.py --server <SERVER_URL_FROM_DISCORD>
```

### 4. Wallet Setup
When you run the miner for the first time, you'll be prompted to:

**Option 1: Create New Wallet**
- Set a password (min 6 characters)
- You'll receive a 12-word seed phrase
- **IMPORTANT**: Write down and save your seed phrase!

**Option 2: Import Existing Wallet**
- Enter your 12-word seed phrase
- Set a password

### 5. Start Mining
After wallet setup, type `start` to begin mining!

## Example Session

```
$ python miner/pow_miner.py --server https://your-server-url-from-discord.trycloudflare.com

🔐 WALLET SETUP
============================================================

Options:
  1. Create new wallet
  2. Import wallet from seed phrase

Choose option (1/2): 1

📝 Creating new wallet...
Set password (min 6 chars): ******
Confirm password: ******

============================================================
⚠️  IMPORTANT: SAVE YOUR SEED PHRASE!
============================================================

  apple banana cherry dog elephant fish grape house ice jump kite lemon

============================================================
Write it down and keep it safe!
============================================================

Have you saved your seed phrase? (yes): yes

✅ Wallet created!
   Address: alca1abc123...

pow-miner> start
[Mining] Block 1 | Difficulty: 1
  Hashrate: 450.00 KH/s | Attempts: 1,234,567
```

## Mining Commands

| Command | Description |
|---------|-------------|
| `python miner/pow_miner.py --server URL` | Connect to server (with wallet setup) |
| `python miner/pow_miner.py --server URL --address ADDR` | Use specific address (skip wallet setup) |
| `python miner/pow_miner.py` | Mine locally (standalone) |
| `python miner/pow_miner.py --help` | Show help |

## Interactive Commands

Once miner is running:
- `start` - Start mining
- `stop` - Stop mining  
- `stats` - Show mining statistics
- `quit` - Exit miner

## Wallet Security

- Your seed phrase is the key to your wallet
- Never share your seed phrase with anyone
- Password protects local wallet file
- Wallet file saved as `miner_wallet.json`

## Mining Info

- **Algorithm**: SHA3-256 Proof of Work
- **Block Time**: ~60 seconds
- **Initial Block Reward**: 10 ALCA
- **Halving Interval**: Every 1,050,000 blocks
- **Total Supply**: 33,978,310 ALCA (21M × Golden Ratio)

## Reward Schedule

| Era | Block Range | Reward per Block | Total Supply Era |
|-----|-------------|------------------|------------------|
| Era 1 | 0 - 1,049,999 | 10 ALCA | 10,500,000 ALCA |
| Era 2 | 1,050,000 - 2,099,999 | 5 ALCA | 5,250,000 ALCA |
| Era 3 | 2,100,000 - 3,149,999 | 2.5 ALCA | 2,625,000 ALCA |
| Era 4 | 3,150,000 - 4,199,999 | 1.25 ALCA | 1,312,500 ALCA |
| Era 5+ | 4,200,000+ | Continues halving | - |

## System Requirements

- **CPU**: Multi-core processor recommended
- **RAM**: 4GB minimum (8GB recommended)
- **Storage**: 10GB+ free space
- **Network**: Stable internet connection

## Support

- Discord: https://discord.com/invite/Gedunee3
- GitHub Issues: [Report Bug](https://github.com/AlcaCOIN-Blockchain/alcacoin/issues)

## License

MIT License
