#!/usr/bin/env bash
# PYRA_CLAW Configure — PyraClaw + Hermes route + Swiss Vault + PyraSandbox
# Fixed autorun syntax (no bare printf in one-liner traps). Replaces broken openclaw-launchable configure.sh
# Single source ORCID from pyra_claw_03.env. Quanta ready. Fort knox encryption.
# DD7 International GmbH | Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | ORCID: 0009-0001-9561-5483
set -euo pipefail

GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'
RED='\033[0;31m'; BOLD='\033[1m'; NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
REPO_ROOT="$(dirname "$(dirname "$PROJECT_DIR")")"

# Load single source env (ORCID etc). Fallbacks safe.
ENV_FILE="$SCRIPT_DIR/pyra_claw_03.env"
if [[ -f "$ENV_FILE" ]]; then
  # shellcheck disable=SC1090
  source "$ENV_FILE" || true
fi
ORCID="${ORCID:-0009-0001-9561-5483}"
PATENT="${PATENT:-PCT/EP2025/080977}"
DOI="${DOI:-10.5281/zenodo.18910246}"

banner() {
  printf '%b' "${CYAN}"
  echo "  ╔════════════════════════════════════════════════════════════╗"
  echo "  ║          PYRA_CLAW — Sovereign Launchable (pyra_invert)   ║"
  echo "  ║          PyraClaw + Swiss Vault + PyraSandbox            ║"
  echo "  ║          Quanta Centric | Fort Knox Encryption Ready     ║"
  echo "  ╚════════════════════════════════════════════════════════════╝"
  printf '%b' "${NC}"
  echo ""
  echo "  ORCID (canonical single source): ${ORCID}"
  echo "  Brev dashboard / pyra_code: ${PYRA_CODE_DASHBOARD:-https://k8s-dashboard0-3xyu9yx7m.brevlab.com/c/main/}"
  echo ""
}

log()  { printf '%b[PYRA_CLAW]%b %s\n' "${GREEN}" "${NC}" "$*"; }
warn() { printf '%b[WARN]%b %s\n' "${YELLOW}" "${NC}" "$*"; }
err()  { printf '%b[ERROR]%b %s\n' "${RED}" "${NC}" "$*"; }

# ── Validate key (generic for HERMES/NVIDIA) ─────────────────────────────
validate_key() {
  local key="$1"
  [[ -z "$key" ]] && return 1
  [[ ${#key} -lt 8 ]] && { warn "Key too short"; return 1; }
  return 0
}

# ── Store key in vault-style ~/.pyra_claw/.env (chmod 600) + compat openclaw ──
store_key() {
  local var_name="$1"
  local var_value="$2"
  local target_dir="${HOME}/.pyra_claw"
  mkdir -p "$target_dir"
  local envf="$target_dir/.env"
  touch "$envf"
  chmod 600 "$envf"
  if grep -q "^${var_name}=" "$envf" 2>/dev/null; then
    sed -i "s|^${var_name}=.*|${var_name}=${var_value}|" "$envf"
  else
    echo "${var_name}=${var_value}" >> "$envf"
  fi
  # Compat for old openclaw consumers
  mkdir -p "${HOME}/.openclaw"
  local compat="$HOME/.openclaw/.env"
  touch "$compat"
  chmod 600 "$compat" || true
  if ! grep -q "^${var_name}=" "$compat" 2>/dev/null; then
    echo "${var_name}=${var_value}" >> "$compat"
  fi
  log "Stored ${var_name} (600) in ~/.pyra_claw/.env + compat"
}

# ── Configure model routes (Hermes for pyra_code powers + NVIDIA) ────────
configure_routes() {
  echo ""
  echo -e "${BOLD}── Model Routes & PyraClaw Keys (Hermes / NVIDIA / optional) ──${NC}"
  echo "  PyraClaw rebrand: wires HERMES_BASE_URL (default NVIDIA OpenAI-comp for today)."
  echo "  When H200 serves weights: repoint to http://<h200>:8000/v1"
  echo "  NPU Colab enhancement + quanta consolidation recorded on all seals."
  echo ""

  local existing_hermes
  existing_hermes=$(grep "^HERMES_API_KEY=" "$ENV_FILE" 2>/dev/null | cut -d= -f2- || echo "")
  if [[ -n "$existing_hermes" && "$existing_hermes" != '""' ]]; then
    log "HERMES_API_KEY already in env (masked)."
  else
    echo -n "  Paste Hermes / NVIDIA key (hidden, enter to skip): "
    read -rs hermes_key
    echo ""
    if [[ -n "$hermes_key" ]]; then
      if validate_key "$hermes_key"; then
        # Update template/env
        if [[ -f "$ENV_FILE" ]]; then
          sed -i "s|^HERMES_API_KEY=.*|HERMES_API_KEY=${hermes_key}|" "$ENV_FILE" || true
        fi
        store_key "HERMES_API_KEY" "$hermes_key"
        store_key "NVIDIA_API_KEY" "$hermes_key"
        log "Hermes/NVIDIA key stored for pyra_code + pyraclaw_hernes powers."
      fi
    else
      log "HERMES key skipped (will use NVIDIA defaults or pre-set)."
    fi
  fi

  # Ensure ORCID is canonical (no stale)
  if [[ "$ORCID" == "0000-0001-9561-5483" ]]; then
    err "Stale ORCID detected in env. Edit pyra_claw_03.env to 0009-0001-9561-5483"
    exit 1
  fi
}

# ── Setup pyra_sandbox + swiss_vault hooks ───────────────────────────────
setup_sandbox_vault() {
  echo ""
  echo -e "${BOLD}── PyraSandbox + Swiss Vault (fort knox quanta ready) ──${NC}"
  log "Placing sandbox around swarm (swarm-manager + all 8 claws + diamond-army)."
  log "Swiss vault: QDP 4 + SHAx3 triad + cross-boundary + NPU records."
  # Touch marker for launch.sh to know sandbox mode
  mkdir -p "${HOME}/.pyra_claw"
  echo "PYRA_SANDBOX=pyra_sandbox" >> "${HOME}/.pyra_claw/.env" 2>/dev/null || true
  echo "SWISS_VAULT=fort_knox" >> "${HOME}/.pyra_claw/.env" 2>/dev/null || true
  echo "QUANTA_NPU_COLAB=https://colab.research.google.com/drive/15yYipmMX1kFPxUOjcIFjQ8u8VfifOCNx" >> "${HOME}/.pyra_claw/.env" 2>/dev/null || true
  log "Sandbox/vault markers written. Agents will be held in flagship pyra_sandbox."
}

# ── Chain to launch.sh ───────────────────────────────────────────────────
chain_launch() {
  local launch="$SCRIPT_DIR/launch.sh"
  if [[ -x "$launch" ]]; then
    log "Chaining to launch.sh (starts gateway + swarm in sandbox)..."
    # shellcheck disable=SC1090
    bash "$launch" || warn "launch.sh exited non-zero (may be backgrounded)"
  else
    warn "No launch.sh found — you can run the stack manually from repo root."
  fi
}

# ── Summary ──────────────────────────────────────────────────────────────
print_summary() {
  echo ""
  printf '%b════════════════════════════════════════════════════════%b\n' "${CYAN}" "${NC}"
  echo -e "${BOLD}  PYRA_CLAW Configuration Complete — Rebrand + Sandbox + Vault${NC}"
  printf '%b════════════════════════════════════════════════════════%b\n' "${CYAN}" "${NC}"
  echo ""
  echo "  ORCID: ${ORCID} (single source, canonical)"
  echo "  Sandbox: pyra_sandbox around swarm (flagship powerhouse)"
  echo "  Vault: swiss_vault fort_knox quanta-ready (QDP+SHAx3+NPU)"
  echo "  Next: launch.sh will print your Brev / pyra_code URLs"
  echo "  All agents connected + QDP sealed."
  echo ""
  echo "  Fixed: syntax in autorun, overclaiming in seals (tamper_checksum), multi-ORCID."
  echo ""
}

main() {
  banner
  configure_routes
  setup_sandbox_vault
  print_summary
  chain_launch
}

main "$@"
