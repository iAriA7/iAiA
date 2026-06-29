"""ERC-7007 Verifier Service for PyraClaw.

Off-chain integrity checker for capsule mints. Pure compute — no state,
no upstream API costs.

Endpoints:
  GET  /health              — liveness + RPC/contract config state
  POST /verify-aigc         — sha256(aigcData) == proof? (the ERC-7007 verify check)
  POST /verify-capsule      — recompute all 4 QDP layers + optional proof cross-check
  GET  /token/{token_id}    — query on-chain proofOf+ownerOf+tokenURI (when configured)

Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | ORCID: 0009-0001-9561-5483
"""
import hashlib
import os
import sys
import time
from pathlib import Path
from typing import Any, Optional, Dict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SERVICE_NAME = "erc7007-verifier"
SERVICE_VERSION = "1.0.0"
PORT = int(os.environ.get("PORT", "8010"))
START_TIME = time.time()

PATENT = "PCT/EP2025/080977"
ORCID = "0009-0001-9561-5483"

RPC_URL = os.environ.get("SEPOLIA_RPC_URL") or os.environ.get("ETH_MAINNET_RPC_URL")
CONTRACT_ADDR = os.environ.get("PYRACLAW_NFT_ADDRESS")

MAX_BODY_BYTES = int(os.environ.get("VERIFIER_MAX_BODY_KIB", "256")) * 1024

app = FastAPI(title="PyraClaw ERC-7007 Verifier", version=SERVICE_VERSION,
              description=__doc__)

try:
    from services._shared import harden
    harden(app, service_name=SERVICE_NAME)
except ImportError:
    pass


class VerifyAigcRequest(BaseModel):
    aigc_data_hex: str = Field(..., max_length=MAX_BODY_BYTES * 2)
    proof_hex: str = Field(..., max_length=128)


class VerifyAigcResponse(BaseModel):
    ok: bool
    expected: str
    computed: str
    message: str


class VerifyCapsuleRequest(BaseModel):
    payload_canonical_json_hex: str = Field(..., max_length=MAX_BODY_BYTES * 2)
    qdp_seal: Dict[str, Any] = Field(...)
    expected_proof_hex: Optional[str] = Field(None, max_length=128)


class VerifyCapsuleResponse(BaseModel):
    ok: bool
    qdp_match: Dict[str, bool]
    computed: Dict[str, str]
    on_chain_check: Optional[Dict[str, Any]] = None
    message: str


def _hex_to_bytes(s: str, what: str) -> bytes:
    if s.startswith("0x") or s.startswith("0X"):
        s = s[2:]
    try:
        return bytes.fromhex(s)
    except ValueError as e:
        raise HTTPException(400, f"{what}: invalid hex ({e})")


@app.get("/health")
def health():
    return {
        "status": "operational",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime_s": round(time.time() - START_TIME, 1),
        "rpc_configured": bool(RPC_URL),
        "contract_configured": bool(CONTRACT_ADDR),
        "max_body_bytes": MAX_BODY_BYTES,
        "patent": PATENT,
        "orcid": ORCID,
    }


@app.post("/verify-aigc", response_model=VerifyAigcResponse)
def verify_aigc(req: VerifyAigcRequest):
    aigc = _hex_to_bytes(req.aigc_data_hex, "aigc_data_hex")
    proof = _hex_to_bytes(req.proof_hex, "proof_hex")
    if len(proof) != 32:
        raise HTTPException(400, f"proof must be 32 bytes, got {len(proof)}")
    computed = hashlib.sha256(aigc).hexdigest()
    expected = proof.hex()
    ok = computed == expected
    return VerifyAigcResponse(
        ok=ok, expected=expected, computed=computed,
        message="match" if ok else "MISMATCH - aigcData has been tampered",
    )


@app.post("/verify-capsule", response_model=VerifyCapsuleResponse)
def verify_capsule(req: VerifyCapsuleRequest):
    payload = _hex_to_bytes(req.payload_canonical_json_hex, "payload_canonical_json_hex")
    computed = {
        "sha256":   hashlib.sha256(payload).hexdigest(),
        "sha512":   hashlib.sha512(payload).hexdigest(),
        "sha3_256": hashlib.sha3_256(payload).hexdigest(),
        "sha3_512": hashlib.sha3_512(payload).hexdigest(),
    }
    declared = req.qdp_seal.get("payload_digest", {}) or req.qdp_seal
    qdp_match = {k: declared.get(k) == v for k, v in computed.items() if k in declared}
    all_match = bool(qdp_match) and all(qdp_match.values())

    on_chain = None
    if req.expected_proof_hex:
        proof = _hex_to_bytes(req.expected_proof_hex, "expected_proof_hex")
        if len(proof) != 32:
            raise HTTPException(400, "expected_proof_hex must be 32 bytes")
        proof_match = computed["sha256"] == proof.hex()
        on_chain = {
            "checked": True,
            "proof_match": proof_match,
            "expected": proof.hex(),
            "computed": computed["sha256"],
        }
        all_match = all_match and proof_match

    if not qdp_match:
        msg = "no QDP digests declared - only structural check performed"
    elif all_match:
        msg = "all QDP layers match"
    else:
        msg = "MISMATCH - capsule has been tampered"

    return VerifyCapsuleResponse(
        ok=all_match, qdp_match=qdp_match, computed=computed,
        on_chain_check=on_chain, message=msg,
    )


@app.get("/token/{token_id}")
def get_token(token_id: int):
    if not (RPC_URL and CONTRACT_ADDR):
        raise HTTPException(503,
            "On-chain lookup not configured. Set SEPOLIA_RPC_URL (or "
            "ETH_MAINNET_RPC_URL) and PYRACLAW_NFT_ADDRESS in .env.")
    try:
        from web3 import Web3
    except ImportError:
        raise HTTPException(503, "web3.py not installed. pip install web3")

    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    if not w3.is_connected():
        raise HTTPException(502, "RPC unreachable")

    abi = [
        {"inputs":[{"name":"","type":"uint256"}],"name":"proofOf",
         "outputs":[{"name":"","type":"bytes32"}],"stateMutability":"view","type":"function"},
        {"inputs":[{"name":"tokenId","type":"uint256"}],"name":"tokenURI",
         "outputs":[{"name":"","type":"string"}],"stateMutability":"view","type":"function"},
        {"inputs":[{"name":"tokenId","type":"uint256"}],"name":"ownerOf",
         "outputs":[{"name":"","type":"address"}],"stateMutability":"view","type":"function"},
    ]
    nft = w3.eth.contract(address=Web3.to_checksum_address(CONTRACT_ADDR), abi=abi)
    try:
        proof = nft.functions.proofOf(token_id).call()
        owner = nft.functions.ownerOf(token_id).call()
        try:
            uri = nft.functions.tokenURI(token_id).call()
        except Exception:
            uri = ""
    except Exception as e:
        raise HTTPException(502, f"on-chain call failed: {e!r}")

    return {
        "token_id": token_id,
        "owner": owner,
        "proof": "0x" + proof.hex(),
        "token_uri": uri,
        "contract": CONTRACT_ADDR,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
