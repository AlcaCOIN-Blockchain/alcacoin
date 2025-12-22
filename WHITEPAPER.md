# AlcaCOIN ($ALCA) — Technical Whitepaper v2.1

## "Bitcoin-Style Digital Sound Money with Post-Quantum Security"

---

**Author:** Ario Nakamura  
**Version:** 2.1.0  
**Last Updated:** December 2025

---

## Abstract

AlcaCOIN ($ALCA) adalah cryptocurrency yang mengadopsi model Bitcoin dengan peningkatan keamanan post-quantum. Menggunakan **Proof-of-Work (PoW)** murni dengan algoritma SHA3-256, AlcaCOIN menawarkan sistem mining yang familiar bagi komunitas Bitcoin dengan tambahan keamanan kriptografi tahan kuantum menggunakan CRYSTALS-Dilithium untuk tanda tangan digital.

---

## Daftar Isi

1. [Filosofi & Visi](#1-filosofi--visi)
2. [Arsitektur Teknis](#2-arsitektur-teknis)
3. [Konsensus: Proof-of-Work](#3-konsensus-proof-of-work)
4. [Tokenomics](#4-tokenomics)
5. [Keamanan Post-Quantum](#5-keamanan-post-quantum)
6. [Jaringan P2P](#6-jaringan-p2p)
7. [Wallet & Identity](#7-wallet--identity)
8. [Roadmap](#8-roadmap)

---

## 1. Filosofi & Visi

### 1.1 Mengapa AlcaCOIN?

AlcaCOIN dibangun dengan filosofi sederhana:

> *"Ambil yang terbaik dari Bitcoin, tingkatkan keamanannya untuk era kuantum."*

Kami tidak mencoba merevolusi blockchain. Kami menyempurnakan model yang sudah terbukti bekerja selama lebih dari satu dekade.

### 1.2 Prinsip Desain

1. **Kesederhanaan** - Kode yang mudah dipahami dan diaudit
2. **Keamanan** - Kriptografi post-quantum untuk masa depan
3. **Desentralisasi** - Siapapun bisa mining dengan CPU
4. **Transparansi** - Open source, fully auditable

---

## 2. Arsitektur Teknis

### 2.1 Komponen Utama

```
┌─────────────────────────────────────────────────────────────┐
│                    ALCACOIN ARCHITECTURE                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Core      │  │  Consensus  │  │   Crypto    │         │
│  │  Blockchain │  │    PoW      │  │  Dilithium  │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
│         │                │                │                 │
│         └────────────────┼────────────────┘                 │
│                          ▼                                  │
│                 ┌─────────────────┐                         │
│                 │   P2P Network   │                         │
│                 │  (TCP/Bitcoin)  │                         │
│                 └─────────────────┘                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Struktur Block

```python
BlockHeader:
  - version: int           # Versi protokol
  - height: int            # Tinggi block
  - timestamp: int         # Unix timestamp
  - previous_hash: str     # Hash block sebelumnya
  - merkle_root: str       # Root dari merkle tree transaksi
  - difficulty: int        # Target difficulty
  - nonce: int             # Nonce untuk PoW
  - validator: str         # Address miner
  - validator_name: str    # Nama miner (on-chain)
```

### 2.3 Struktur Transaksi

```python
Transaction:
  - tx_hash: str          # Hash transaksi
  - sender: str           # Address pengirim
  - recipient: str        # Address penerima
  - amount: int           # Jumlah (dalam Nakamoto)
  - fee: int              # Biaya transaksi
  - nonce: int            # Nonce akun
  - timestamp: int        # Waktu transaksi
  - signature: bytes      # Tanda tangan Dilithium
  - tx_type: int          # Tipe transaksi (TRANSFER, NAME_CHANGE, dll)
```

---

## 3. Konsensus: Proof-of-Work

### 3.1 Algoritma Mining

AlcaCOIN menggunakan **SHA3-256 Proof-of-Work**, mirip dengan Bitcoin tetapi dengan hash function yang lebih modern:

```
Mining Process:
1. Ambil block header
2. Coba nonce dari 0 sampai 2^64
3. Hitung: hash = SHA3-256(SHA3-256(header + nonce))
4. Jika hash < target, block valid!
5. Jika tidak, increment nonce dan ulangi
```

### 3.2 Target & Difficulty

```
Target = MAX_TARGET / difficulty

MAX_TARGET = 2^252 (membutuhkan ~16 hash pada difficulty 1)

Semakin tinggi difficulty = semakin kecil target = semakin sulit mining
```

### 3.3 Difficulty Adjustment

Difficulty disesuaikan setiap **10 block** untuk mempertahankan waktu block ~60 detik:

```
Adjustment Logic:
- Hitung waktu aktual untuk 10 block terakhir
- Waktu target = 10 × 60 = 600 detik
- Ratio = waktu_target / waktu_aktual
- Batasi perubahan maksimal 4x
- difficulty_baru = difficulty_lama × ratio
```

| Parameter | Nilai |
|-----------|-------|
| Target Block Time | 60 detik |
| Adjustment Interval | 10 blocks |
| Max Difficulty Change | 4x |
| Minimum Difficulty | 1 |

### 3.4 Block Validation

Setiap block harus memenuhi kriteria:

1. **PoW Valid** - Hash < target
2. **Previous Hash** - Menunjuk ke block sebelumnya
3. **Height** - Increment dari block sebelumnya
4. **Timestamp** - Tidak terlalu jauh dari waktu sekarang
5. **Validator Name** - Nama miner unik dan terdaftar on-chain

---

## 4. Tokenomics

### 4.1 Supply

| Parameter | Nilai |
|-----------|-------|
| **Total Supply** | 33,978,310 ALCA |
| **Smallest Unit** | 1 Nakamoto = 0.00000001 ALCA |
| **Formula** | 21,000,000 × φ (Golden Ratio) |

```
Total Supply = 21,000,000 × 1.6180339887
             = 33,978,309.89 ALCA
             ≈ 33,978,310 ALCA
```

### 4.2 Block Reward & Halving

```
┌──────────────────────────────────────────────────────────────┐
│                    HALVING SCHEDULE                          │
├──────────────────────────────────────────────────────────────┤
│  Era │ Block Range        │ Reward    │ Duration │ Mined    │
│  ────┼────────────────────┼───────────┼──────────┼──────────│
│   1  │ 0 - 1,049,999      │ 10 ALCA   │ ~2 years │ 10.5M    │
│   2  │ 1,050,000 - 2.1M   │ 5 ALCA    │ ~2 years │ 5.25M    │
│   3  │ 2.1M - 3.15M       │ 2.5 ALCA  │ ~2 years │ 2.625M   │
│   4  │ 3.15M - 4.2M       │ 1.25 ALCA │ ~2 years │ 1.3125M  │
│   5  │ 4.2M - 5.25M       │ 0.625 ALCA│ ~2 years │ 656K     │
│  ... │ Continues halving  │ ...       │ ...      │ ...      │
└──────────────────────────────────────────────────────────────┘

Halving Interval: 1,050,000 blocks (~2 tahun)
```

### 4.3 Distribusi Awal

```
Mining Rewards:        70% (23,784,817 ALCA) - Ditambang oleh miners
Ecosystem Fund:        15% (5,096,746 ALCA)  - Pengembangan ekosistem
Foundation Reserve:     8% (2,718,265 ALCA)  - Cadangan foundation
Initial Contributors:   5% (1,698,916 ALCA)  - Kontributor awal
Security Fund:          2% (679,566 ALCA)    - Bug bounty & keamanan
```

### 4.4 Fee Structure

```
Minimum Fee: 0.00001 ALCA (1000 Nakamoto)

Fee Distribution:
├── 70% BURNED 🔥 (deflationary)
├── 20% Validator (miner)
└── 10% Ecosystem Fund

Special Fees:
├── Name Change: 5 ALCA (100% burned)
└── Token Creation: TBD
```

---

## 5. Keamanan Post-Quantum

### 5.1 Ancaman Kuantum

Komputer kuantum mengancam kriptografi tradisional:

| Algoritma | Ancaman | Status di Bitcoin | Status di AlcaCOIN |
|-----------|---------|-------------------|---------------------|
| ECDSA | Shor's Algorithm | DIGUNAKAN ❌ | TIDAK DIGUNAKAN ✅ |
| SHA-256 | Grover (50% weaker) | DIGUNAKAN | DIGANTI dengan SHA3 ✅ |

### 5.2 CRYSTALS-Dilithium

AlcaCOIN menggunakan **CRYSTALS-Dilithium** untuk tanda tangan digital:

```
┌─────────────────────────────────────────────────────────────┐
│              CRYSTALS-DILITHIUM SIGNATURE                   │
├─────────────────────────────────────────────────────────────┤
│  Security Basis: Module Learning With Errors (MLWE)         │
│  Security Level: NIST Level 3 (AES-192 equivalent)          │
│  Quantum Resistant: YES ✅                                  │
│                                                             │
│  Key Sizes:                                                 │
│  • Public Key:  1,952 bytes                                │
│  • Secret Key:  4,000 bytes                                │
│  • Signature:   3,293 bytes                                │
└─────────────────────────────────────────────────────────────┘
```

### 5.3 SHA3-256/512

Hash function menggunakan SHA3 (Keccak) yang lebih tahan terhadap serangan:

- **Sponge construction** - Immune to length extension attacks
- **256-bit quantum security** - Lebih kuat dari SHA-256

### 5.4 BIP39 Seed Phrase

Wallet menggunakan standar BIP39 dengan **12 kata** untuk recovery:

```
Entropy: 128 bits
Words: 12 kata dari wordlist 2048 kata
Security: 2^128 kombinasi
```

---

## 6. Jaringan P2P

### 6.1 Arsitektur Network

```
┌─────────────────────────────────────────────────────────────┐
│                    P2P NETWORK                              │
├─────────────────────────────────────────────────────────────┤
│  Protocol: TCP (Bitcoin-style)                              │
│  Default Port: 26260                                        │
│  Max Peers: 50                                              │
│  Ping Interval: 30 seconds                                  │
│  Peer Timeout: 120 seconds                                  │
└─────────────────────────────────────────────────────────────┘
```

### 6.2 Message Types

| Type | Description |
|------|-------------|
| VERSION | Handshake awal |
| VERACK | Konfirmasi handshake |
| GETADDR | Request daftar peer |
| ADDR | Kirim daftar peer |
| PING/PONG | Keep-alive |
| GETBLOCKS | Request blocks |
| INV | Inventory (daftar block/tx) |
| GETDATA | Request data spesifik |
| BLOCK | Kirim block |
| TX | Kirim transaksi |
| NEWBLOCK | Broadcast block baru |
| NEWTX | Broadcast transaksi baru |
| GETREGISTRY | Request wallet registry |
| REGISTRY | Kirim wallet registry |
| NEWWALLET | Broadcast wallet baru |

### 6.3 Longest Chain Rule

AlcaCOIN mengikuti aturan Bitcoin:

1. **Terima block** jika memperpanjang chain
2. **Tolak block** jika tidak valid atau tidak memperpanjang
3. **Reorganisasi** jika ada chain lebih panjang yang valid

---

## 7. Wallet & Identity

### 7.1 Address Format

```
Format: alca1[40 karakter hex]
Contoh: alca1qrlqv8mpfysr58fzky7zd8lx6qnrvqq9nzqzh9x
```

### 7.2 On-Chain Name Registration

**PENTING:** Semua miner WAJIB mendaftar dengan nama unik yang disimpan on-chain.

```
Registration Flow:
1. Miner input nama (3-20 karakter, alphanumeric + _ -)
2. Sistem generate address + seed phrase (12 kata)
3. Nama dicek keunikannya di jaringan
4. Saat mining block pertama, nama disimpan di block header
5. Nama menjadi permanen dan immutable

Block Header:
- validator: str        # Address miner
- validator_name: str   # Nama miner (on-chain, unik)
```

### 7.3 Name Change

Pengguna dapat mengubah nama dengan membayar fee:

```
Name Change Transaction:
- Type: NAME_CHANGE (0x11)
- Fee: 5 ALCA (burned)
- Data: new_name (UTF-8 encoded)

Rules:
- Nama baru harus unik
- Nama lama disimpan di history
- Fee 100% dibakar (deflationary)
```

### 7.4 Wallet Registry

```python
RegisteredWallet:
  - address: str         # Alamat wallet
  - name: str            # Nama (unik, on-chain)
  - created_at: float    # Waktu registrasi
  - is_miner: bool       # Apakah miner
  - block_height: int    # Block dimana nama terdaftar
  - on_chain: bool       # True jika on-chain
  - name_history: list   # Riwayat perubahan nama
```

Keuntungan sistem ini:
- Rich list menampilkan nama, bukan hanya address
- Nama immutable di blockchain
- Mencegah spam mining tanpa identitas
- Lebih user-friendly untuk komunitas

---

## 8. Roadmap

### Phase 1: Foundation (Current) ✅
- ✅ Core blockchain dengan PoW
- ✅ P2P network (Bitcoin-style)
- ✅ Post-quantum signatures (Dilithium)
- ✅ BIP39 wallet dengan seed phrase (12 kata)
- ✅ On-chain wallet name registration
- ✅ Name change with fee (5 ALCA burned)
- ✅ Website dengan explorer & faucet

### Phase 2: Ecosystem
- 🔄 ALC-20 Token Standard
- 🔄 DEX (Decentralized Exchange)
- 🔄 Mobile wallet
- 🔄 Hardware wallet support

### Phase 3: Scaling
- 📋 Layer 2 solutions
- 📋 Cross-chain bridges
- 📋 Smart contracts (AlcaVM)

---

## Kesimpulan

AlcaCOIN adalah cryptocurrency yang mengambil pendekatan pragmatis: mengadopsi model Bitcoin yang sudah terbukti, sambil meningkatkan keamanan untuk era komputasi kuantum. Dengan Proof-of-Work SHA3-256, tanda tangan Dilithium, dan sistem identitas on-chain, AlcaCOIN menawarkan:

1. **Keamanan** - Post-quantum cryptography
2. **Kesederhanaan** - Model Bitcoin yang familiar
3. **Identitas** - Nama on-chain untuk setiap miner
4. **Masa Depan** - Siap menghadapi era kuantum

---

*"The future of money is not in the hands of the few, but in the code of the many."*
— Ario Nakamura

---

**Links:**
- Website: https://alcacoin.network
- GitHub: https://github.com/AlcaCOIN-Blockchain/alcacoin
- Discord: https://discord.gg/alcacoin
