#!/usr/bin/env bash
# AfriTrade reliable end-to-end demo on STELLAR TESTNET ONLY.
# No secret keys in source. Throwaway identities are created in Stellar CLI's
# keystore (outside this repo) and funded via testnet friendbot.
# Testnet tokens are not real money. No production custody.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CONTRACTS="$REPO/stellar-contracts"
cd "$CONTRACTS"

echo "== build contract =="
stellar contract build --package afritrade-escrow >/dev/null
WASM="$CONTRACTS/target/wasm32v1-none/release/afritrade_escrow.wasm"
[ -f "$WASM" ] || { echo "WASM not found: $WASM"; exit 1; }

STAMP="$(date +%s)"
DEPLOYER="afritrade-deployer-$STAMP"; BUYER="afritrade-buyer-$STAMP"
SUPPLIER="afritrade-supplier-$STAMP"; ARBITER="afritrade-arbiter-$STAMP"
for n in "$DEPLOYER" "$BUYER" "$SUPPLIER" "$ARBITER"; do
  stellar keys generate "$n" --network testnet >/dev/null 2>&1 || true
  stellar keys fund "$n" --network testnet >/dev/null 2>&1 || true
done
DEPLOYER_PK="$(stellar keys address "$DEPLOYER")"
BUYER_PK="$(stellar keys address "$BUYER")"
SUPPLIER_PK="$(stellar keys address "$SUPPLIER")"
ARBITER_PK="$(stellar keys address "$ARBITER")"
XLM="$(stellar contract id asset --asset native --network testnet 2>/dev/null | tail -n1)"

echo "== deploy fresh contract =="
CID="$(stellar contract deploy --wasm "$WASM" --source-account "$DEPLOYER" --network testnet 2>/dev/null | tail -n1)"
echo "CONTRACT_ID=$CID"

echo "== initialize =="
stellar contract invoke --id "$CID" --source-account "$DEPLOYER" --network testnet -- initialize --admin "$DEPLOYER_PK" >/dev/null 2>&1

MS="$(mktemp)"
printf '[{"description":"Ship goods","amount":"4000000"},{"description":"Deliver to buyer","amount":"6000000"}]' > "$MS"

inv() { stellar contract invoke --id "$CID" --source-account "$1" --network testnet -- "${@:2}"; }

echo "== 1. create_order (buyer) =="
inv "$BUYER" create_order --buyer "$BUYER_PK" --supplier "$SUPPLIER_PK" --arbiter "$ARBITER_PK" --asset "$XLM" --total_amount 10000000 --milestones-file-path "$MS" 2>/dev/null
echo "== 2. accept_order (supplier) =="
inv "$SUPPLIER" accept_order --supplier "$SUPPLIER_PK" --id 0 >/dev/null 2>&1
echo "== 3. fund_escrow 1 XLM (buyer) =="
inv "$BUYER" fund_escrow --buyer "$BUYER_PK" --id 0 --amount 10000000 >/dev/null 2>&1
echo "== 4. milestone 0 evidence + confirm =="
inv "$SUPPLIER" submit_milestone --supplier "$SUPPLIER_PK" --id 0 --milestone_id 0 --evidence BOL-12345 >/dev/null 2>&1
inv "$BUYER" confirm_milestone --buyer "$BUYER_PK" --id 0 --milestone_id 0 >/dev/null 2>&1
echo "== 5. milestone 1 evidence + confirm =="
inv "$SUPPLIER" submit_milestone --supplier "$SUPPLIER_PK" --id 0 --milestone_id 1 --evidence POD-67890 >/dev/null 2>&1
inv "$BUYER" confirm_milestone --buyer "$BUYER_PK" --id 0 --milestone_id 1 >/dev/null 2>&1

echo "== final status =="
STATUS="$(inv "$BUYER" status --id 0 2>/dev/null | tail -n1)"
ESCROWED="$(inv "$BUYER" escrowed --id 0 2>/dev/null | tail -n1)"
echo "status=$STATUS escrowed=$ESCROWED"
[ "$STATUS" = '"Released"' ] && [ "$ESCROWED" = '"0"' ] || { echo "E2E did not reach Released/escrowed=0"; exit 1; }
echo "AfriTrade testnet E2E OK. CONTRACT_ID=$CID. https://lab.stellar.org/r/testnet/contract/$CID"
