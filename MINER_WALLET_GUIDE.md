# AlcaCOIN Miner Wallet Guide

## 🔐 Seed Phrase Wallet System

Miner wallet sekarang menggunakan **BIP39 seed phrase** (24 kata) yang kompatibel dengan:
- ✅ Website wallet
- ✅ Hot wallet
- ✅ Cold wallet
- ✅ Hardware wallet
- ✅ Aplikasi mobile

## 📝 Cara Menggunakan

### 1. Membuat Wallet Baru (Otomatis)

```bash
python run_miner.py -c localhost:26260
```

Saat pertama kali dijalankan, miner akan:
1. Generate seed phrase 24 kata
2. Tampilkan seed phrase di layar
3. Simpan ke `miner_wallet.json`
4. **PENTING:** Tulis seed phrase di kertas!

Output:
```
══════════════════════════════════════════════════════════════════
🔐 CREATING NEW MINER WALLET
══════════════════════════════════════════════════════════════════

✅ Wallet Created!
   Address: alca1xyz...

🔑 SEED PHRASE (SAVE THIS!):
══════════════════════════════════════════════════════════════════
   1. abandon       2. ability       3. able          4. about
   5. above         6. absent        7. absorb        8. abstract
   ...
  21. artist       22. artwork      23. ask          24. aspect
══════════════════════════════════════════════════════════════════

⚠️  IMPORTANT:
   - Write down these 24 words on paper
   - Keep them safe and private
   - You can import this wallet to website/apps using these words
   - Saved to: miner_wallet.json
══════════════════════════════════════════════════════════════════

Press ENTER to continue mining...
```

### 2. Import Wallet dari Seed Phrase

```bash
python run_miner.py -s "abandon ability able about above absent absorb abstract absurd abuse access accident account accuse achieve acid acoustic acquire across act action actor actress actual" -c localhost:26260
```

### 3. Import ke Website

1. Buka website: http://localhost:8080/wallet
2. Klik "Import Wallet"
3. Paste 24 kata seed phrase
4. Set password
5. Done! Balance mining akan muncul

## 🔒 Keamanan

### ✅ DO:
- Tulis seed phrase di kertas
- Simpan di tempat aman (safe, bank vault)
- Backup di beberapa tempat
- Jangan share dengan siapapun

### ❌ DON'T:
- Jangan simpan di cloud (Google Drive, Dropbox)
- Jangan screenshot
- Jangan kirim via email/chat
- Jangan share dengan siapapun

## 📁 File Wallet

`miner_wallet.json` berisi:
```json
{
  "address": "alca1xyz...",
  "seed_phrase": "abandon ability able...",
  "created": 1703123456.789
}
```

**PENTING:** Backup file ini atau seed phrase-nya!

## 🔄 Recovery

Jika kehilangan `miner_wallet.json`:
1. Gunakan seed phrase untuk import ulang
2. Jalankan: `python run_miner.py -s "your 24 words here"`
3. Wallet akan ter-recover dengan address yang sama

## 💡 Tips

1. **Backup Seed Phrase:** Tulis di kertas, simpan di safe
2. **Multiple Locations:** Backup di 2-3 tempat berbeda
3. **Test Recovery:** Coba import seed phrase di website untuk memastikan bekerja
4. **Never Share:** Siapapun dengan seed phrase = full access ke wallet

## 🌐 Kompatibilitas

Seed phrase ini menggunakan standard BIP39 yang sama dengan:
- Bitcoin
- Ethereum
- Binance Smart Chain
- Dan hampir semua cryptocurrency modern

Artinya tools/apps yang support BIP39 bisa digunakan untuk manage AlcaCOIN wallet!

## ❓ FAQ

**Q: Apakah seed phrase bisa diubah?**
A: Tidak. Seed phrase = wallet identity. Jika ingin ganti, buat wallet baru.

**Q: Kehilangan seed phrase, apa yang terjadi?**
A: Wallet tidak bisa di-recover. ALCA di dalamnya hilang selamanya.

**Q: Apakah aman menyimpan di miner_wallet.json?**
A: File ini tidak terenkripsi. Lebih aman tulis seed phrase di kertas dan hapus file setelah backup.

**Q: Bisa import ke Metamask/Trust Wallet?**
A: Belum, karena AlcaCOIN blockchain berbeda. Tapi bisa import ke website AlcaCOIN.

## 🚀 Next Steps

1. Jalankan miner: `python run_miner.py -c localhost:26260`
2. Backup seed phrase
3. Import ke website untuk lihat balance
4. Start mining!
