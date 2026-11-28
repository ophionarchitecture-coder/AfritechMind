# Stellar TESTNET deployment + contract ID + reliable demo

**Stellar testnet only. No real-money transfers. No production custody.
Testnet tokens are not real money. No secret keys in source/db/frontend.**

## Toolchain

- **Stellar CLI** ≥ 1.x (`stellar`; tested `stellar 30.0.1`).
- **Rust** ≥ 1.84 + `wasm32v1-none` (`rustup target add wasm32v1-none`); `soroban-sdk 29`.
- On Windows, a GNU toolchain avoids MSVC `link.exe`:
  `rustup toolchain install stable-x86_64-pc-windows-gnu` +
  `rustup component add rust-mingw --toolchain stable-x86_64-pc-windows-gnu` +
  `rustup target add wasm32v1-none --toolchain stable-x86_64-pc-windows-gnu`.
  (`stellar contract build`/`cargo test` can't find `link.exe` on a bare MSVC box.)
- Testnet RPC `https://soroban-testnet.stellar.org`; Horizon `https://horizon-testnet.stellar.org`;
  passphrase `Test SDF Network ; September 2015`; friendbot funding.
- **Never put secret keys in source.** Use `stellar keys generate`/`stellar keys fund`
  (secret stays in CLI keystore outside repo). See AGENTS.md `stellar-contracts`.

## Build

```bash
cd stellar-contracts
stellar contract build --package afritrade-escrow   # NOT cargo build --target wasm32v1-none
cargo test -p afritrade-escrow                       # host tests
# wasm -> target/wasm32v1-none/release/afritrade_escrow.wasm
```
(On this Windows box add `RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu`.)

## Deploy + initialize (testnet)

```bash
stellar keys generate afritrade-deployer --network testnet
stellar keys fund afritrade-deployer --network testnet

stellar contract deploy \
  --wasm target/wasm32v1-none/release/afritrade_escrow.wasm \
  --source-account afritrade-deployer --network testnet --alias afritrade-escrow
# -> CONTRACT_ID (C...)

stellar contract invoke --id <CONTRACT_ID> --source-account afritrade-deployer \
  --network testnet -- initialize --admin $(stellar keys address afritrade-deployer)

# Native XLM testnet SAC asset id:
stellar contract id asset --asset native --network testnet
# -> CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC
```

Set backend `AFRITRADE_ESCROW_CONTRACT_ID=<CONTRACT_ID>`.

## Full journey via CLI (note: `i128` args are **strings**; complex types use `--*-file-path`)

```bash
CID=<CONTRACT_ID>; XLM=CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC
BUYER=$(stellar keys address afritrade-buyer); SUPPLIER=$(stellar keys address afritrade-supplier); ARBITER=$(stellar keys address afritrade-arbiter)

printf '[{"description":"Ship goods","amount":"4000000"},{"description":"Deliver to buyer","amount":"6000000"}]' > milestones.json

stellar contract invoke --id $CID --source-account afritrade-buyer --network testnet -- \
  create_order --buyer $BUYER --supplier $SUPPLIER --arbiter $ARBITER --asset $XLM --total_amount 10000000 --milestones-file-path milestones.json
stellar contract invoke --id $CID --source-account afritrade-supplier --network testnet -- accept_order --supplier $SUPPLIER --id 0
stellar contract invoke --id $CID --source-account afritrade-buyer --network testnet -- fund_escrow --buyer $BUYER --id 0 --amount 10000000
stellar contract invoke --id $CID --source-account afritrade-supplier --network testnet -- submit_milestone --supplier $SUPPLIER --id 0 --milestone_id 0 --evidence BOL-12345
stellar contract invoke --id $CID --source-account afritrade-buyer --network testnet -- confirm_milestone --buyer $BUYER --id 0 --milestone_id 0
stellar contract invoke --id $CID --source-account afritrade-supplier --network testnet -- submit_milestone --supplier $SUPPLIER --id 0 --milestone_id 1 --evidence POD-67890
stellar contract invoke --id $CID --source-account afritrade-buyer --network testnet -- confirm_milestone --buyer $BUYER --id 0 --milestone_id 1
stellar contract invoke --id $CID --source-account afritrade-buyer --network testnet -- status --id 0     # "Released"
stellar contract invoke --id $CID --source-account afritrade-buyer --network testnet -- escrowed --id 0  # "0"
```
(`--source-account` takes the **identity name**, not a public key. Amounts are stroops; 1 XLM = 10,000,000.)

## Reliable automated end-to-end demo

```powershell
pwsh afritrade/scripts/testnet_e2e.ps1      # Windows
```
```bash
bash afritrade/scripts/testnet_e2e.sh       # macOS/Linux
```
Builds, deploys a **fresh** contract, creates throwaway funded identities
(keys in CLI keystore, not repo), runs the full journey, asserts
`status == "Released" && escrowed == "0"`, prints `CONTRACT_ID` + explorer link.

## Pre-deployed example (verified on testnet)

- **Contract id:** `CDV3J4QYMSMRWUGZJMYFFKU4J7ZOWBKVMHEEJKV66B7NGFZ3JLUT44GB`
- **Network:** Stellar testnet · **WASM:** `afritrade_escrow` · soroban-sdk 29
- **Deploy tx:** `efd4f8de98ba17779734c9c6a4b164ced0949ab6a6575722b8778709b656d836`
  (https://stellar.expert/explorer/testnet/tx/efd4f8de98ba17779734c9c6a4b164ced0949ab6a6575722b8778709b656d836)
- **Explorer:** https://lab.stellar.org/r/testnet/contract/CDV3J4QYMSMRWUGZJMYFFKU4J7ZOWBKVMHEEJKV66B7NGFZ3JLUT44GB
- **initialize tx:** `93935ff2b1bb81ad2a4a09e2c5f4e661a1683014303d15c05b4a1ff12cbf1b77`; `admin()` reads back deployer.
- **E2E (order 0 on this contract):** create `39e382d9…cb3a0`, accept `60d10dc1…3ea1e`, fund `1db7b447…3db4`, evidence `51eb6b8d…12912b`, confirm×2; final `"Released"`, escrowed `"0"`, 1 XLM contract→supplier.
- This contract is throwaway testnet; **not** production; may be reset. Deploy your own via script.
- No secret key is shared. Public addresses only.
