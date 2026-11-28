"""Stellar CLI helpers for integration tests. No secret keys are read/printed."""

from __future__ import annotations

import re
import shutil
import subprocess

STELLAR = shutil.which("stellar") or shutil.which("stellar.exe")
TX_RE = re.compile(r"stellar\.expert/explorer/testnet/tx/([0-9a-fA-F]{64})")
SIGNING_RE = re.compile(r"Signing transaction:\s*([0-9a-fA-F]{64})")
CREATED_RE = re.compile(r'\{"symbol":"created"\},\{"u64":"(\d+)"\}')


def have_stellar() -> bool:
    return STELLAR is not None


def run(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        [STELLAR, *args], capture_output=True, text=True, timeout=180,
        encoding="utf-8", errors="replace",
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    proc.out = out  # type: ignore[attr-defined]
    if check and proc.returncode != 0:
        raise AssertionError(f"stellar CLI failed ({proc.returncode}): {' '.join(args)}\n{out[-1500:]}")
    return proc


def keys_generate(name: str) -> None:
    run(["keys", "generate", name, "--network", "testnet"], check=False)


def keys_fund(name: str) -> None:
    run(["keys", "fund", name, "--network", "testnet"], check=False)


def keys_address(name: str) -> str:
    return run(["keys", "address", name]).stdout.strip().splitlines()[-1].strip()


def native_sac(network: str = "testnet") -> str:
    out = run(["contract", "id", "asset", "--asset", "native", "--network", network], check=True).out
    return out.strip().splitlines()[-1].strip().strip('"')


def tx_hash(proc: subprocess.CompletedProcess) -> str:
    m = TX_RE.search(proc.out) or SIGNING_RE.search(proc.out)
    if not m:
        raise AssertionError(f"could not find testnet tx hash in CLI output:\n{proc.out[-1500:]}")
    return m.group(1)


def invoke(contract_id: str, source_identity: str, fn: str, args: list[str], network: str = "testnet",
           check: bool = False) -> subprocess.CompletedProcess:
    """check=False by default; caller re-reads on-chain. Tolerate transient
    `client error (SendRequest)` when the tx actually emitted `Success`."""
    proc = run(["contract", "invoke", "--id", contract_id, "--source-account", source_identity,
                "--network", network, "--", fn, *args], check=False)
    if check and proc.returncode != 0:
        out = proc.out
        if not ("client error (SendRequest)" in out and "Success" in out):
            raise AssertionError(f"stellar CLI failed ({proc.returncode}): {fn}\n{out[-1500:]}")
    return proc


def create_order_onchain(contract_id: str, source: str, buyer: str, supplier: str, arbiter: str,
                         asset: str, total: str, milestones_file: str, network: str = "testnet") -> tuple[int, str]:
    proc = invoke(contract_id, source, "create_order",
                  ["--buyer", buyer, "--supplier", supplier, "--arbiter", arbiter,
                   "--asset", asset, "--total_amount", total, "--milestones-file-path", milestones_file], network, check=False)
    m = CREATED_RE.search(proc.out)
    if not m:
        raise AssertionError(f"could not find created order id:\n{proc.out[-1500:]}")
    return int(m.group(1)), tx_hash(proc)
