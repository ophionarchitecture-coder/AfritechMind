#requires -Version 5
<#
AfriTrade reliable end-to-end demo on STELLAR TESTNET ONLY.
- No secret keys in source. Throwaway identities are created in Stellar CLI's
  own keystore (outside this repo) and funded via testnet friendbot.
- Deploys a FRESH afritrade-escrow contract and runs the full buyer->supplier journey.
- Testnet tokens are not real money. No production custody.
Usage:  pwsh afritrade/scripts/testnet_e2e.ps1
#>
$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))
$Contracts = Join-Path $Repo 'stellar-contracts'
Set-Location $Contracts

# Build contract (use GNU toolchain on Windows to avoid MSVC linker requirement).
$Toolchain = if ($env:OS -eq 'Windows_NT') { 'stable-x86_64-pc-windows-gnu' } else { 'stable' }
$env:RUSTUP_TOOLCHAIN = $Toolchain
Write-Output "== build contract =="
stellar contract build --package afritrade-escrow | Out-Null
$WASM = Join-Path $Contracts 'target/wasm32v1-none/release/afritrade_escrow.wasm'
if (-not (Test-Path $WASM)) { throw "WASM not found: $WASM" }

# Throwaway identities (secrets live in CLI keystore, NOT repo/db/frontend).
$Stamp = [DateTimeOffset]::Now.ToUnixTimeSeconds()
$Deployer = "afritrade-deployer-$Stamp"; $Buyer = "afritrade-buyer-$Stamp"
$Supplier = "afritrade-supplier-$Stamp"; $Arbiter = "afritrade-arbiter-$Stamp"
foreach ($n in @($Deployer, $Buyer, $Supplier, $Arbiter)) {
    stellar keys generate $n --network testnet 2>$null | Out-Null
    stellar keys fund $n --network testnet 2>$null | Out-Null
}
$DeployerPK = stellar keys address $Deployer
$BuyerPK = stellar keys address $Buyer
$SupplierPK = stellar keys address $Supplier
$ArbiterPK = stellar keys address $Arbiter
$XLM = stellar contract id asset --asset native --network testnet 2>$null | Select-Object -Last 1

Write-Output "== deploy fresh contract =="
$CID = stellar contract deploy --wasm $WASM --source-account $Deployer --network testnet 2>$null | Select-Object -Last 1
if (-not $CID) { throw "deploy failed" }
Write-Output "CONTRACT_ID=$CID"

Write-Output "== initialize =="
stellar contract invoke --id $CID --source-account $Deployer --network testnet -- initialize --admin $DeployerPK 2>$null | Out-Null

# 1 XLM total; 0.4 + 0.6 milestones (stroops).
$MsFile = Join-Path $env:TEMP "afritrade_ms_$Stamp.json"
'[{"description":"Ship goods","amount":"4000000"},{"description":"Deliver to buyer","amount":"6000000"}]' | Set-Content -NoNewline $MsFile

function Invoke-Contract($src, [string[]]$a) { stellar contract invoke --id $CID --source-account $src --network testnet -- @a 2>$null }

# NOTE: native PowerShell splatting of complex args is brittle; invoke directly:
Write-Output "== 1. create_order (buyer) =="
stellar contract invoke --id $CID --source-account $Buyer --network testnet -- create_order --buyer $BuyerPK --supplier $SupplierPK --arbiter $ArbiterPK --asset $XLM --total_amount 10000000 --milestones-file-path $MsFile 2>$null
Write-Output "== 2. accept_order (supplier) =="
stellar contract invoke --id $CID --source-account $Supplier --network testnet -- accept_order --supplier $SupplierPK --id 0 2>$null | Out-Null
Write-Output "== 3. fund_escrow 1 XLM (buyer) =="
stellar contract invoke --id $CID --source-account $Buyer --network testnet -- fund_escrow --buyer $BuyerPK --id 0 --amount 10000000 2>$null | Out-Null
Write-Output "== 4. milestone 0 evidence + confirm =="
stellar contract invoke --id $CID --source-account $Supplier --network testnet -- submit_milestone --supplier $SupplierPK --id 0 --milestone_id 0 --evidence BOL-12345 2>$null | Out-Null
stellar contract invoke --id $CID --source-account $Buyer --network testnet -- confirm_milestone --buyer $BuyerPK --id 0 --milestone_id 0 2>$null | Out-Null
Write-Output "== 5. milestone 1 evidence + confirm =="
stellar contract invoke --id $CID --source-account $Supplier --network testnet -- submit_milestone --supplier $SupplierPK --id 0 --milestone_id 1 --evidence POD-67890 2>$null | Out-Null
stellar contract invoke --id $CID --source-account $Buyer --network testnet -- confirm_milestone --buyer $BuyerPK --id 0 --milestone_id 1 2>$null | Out-Null

Write-Output "== final status =="
$Status = stellar contract invoke --id $CID --source-account $Buyer --network testnet -- status --id 0 2>$null | Select-Object -Last 1
$Escrowed = stellar contract invoke --id $CID --source-account $Buyer --network testnet -- escrowed --id 0 2>$null | Select-Object -Last 1
Write-Output "status=$Status escrowed=$Escrowed"
if ($Status -ne '"Released"' -or $Escrowed -ne '"0"') { throw "E2E did not reach Released/escrowed=0" }
Write-Output "AfriTrade testnet E2E OK. CONTRACT_ID=$CID. https://lab.stellar.org/r/testnet/contract/$CID"
