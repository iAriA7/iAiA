#!/usr/bin/env bash
# ============================================================================
# PyraClaw Multi-Repo Mirror — GitHub (x2) + GitLab (x2)
# Pushes the sovereign branch to all 4 remotes for redundancy.
#
# Repos:
#   1. github.com/byronic-azure/pyraclaw     (primary)
#   2. github.com/tritathadore/pyraclaw      (mirror)
#   3. gitlab.com/byronic-azure/pyraclaw     (gitlab primary)
#   4. gitlab.com/dd7-international/pyraclaw (gitlab DD7)
#
# Usage:
#   bash scripts/repo-mirror.sh              # Push to all 4
#   bash scripts/repo-mirror.sh --setup      # Add remotes
#
# Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246
# ============================================================================

set -euo pipefail

BRANCH="${PYRACLAW_BRANCH:-claude/add-nvidia-api-Vqu2W}"

REMOTES=(
    "github-primary|https://github.com/byronic-azure/pyraclaw.git"
    "github-mirror|https://github.com/tritathadore/pyraclaw.git"
    "gitlab-primary|https://gitlab.com/byronic-azure/pyraclaw.git"
    "gitlab-dd7|https://gitlab.com/dd7-international/pyraclaw.git"
)

setup_remotes() {
    echo "=== Setting up 4 remotes ==="
    for entry in "${REMOTES[@]}"; do
        IFS='|' read -r name url <<< "$entry"
        if git remote get-url "$name" &>/dev/null; then
            echo "  ✓ ${name} already exists"
        else
            git remote add "$name" "$url" 2>/dev/null && echo "  + Added ${name}: ${url}" || echo "  ✗ Failed: ${name}"
        fi
    done
    echo
    git remote -v
}

push_all() {
    echo "=== Pushing ${BRANCH} to all 4 repos ==="
    local success=0 fail=0

    for entry in "${REMOTES[@]}"; do
        IFS='|' read -r name url <<< "$entry"
        echo -n "  ${name}... "

        # Retry with exponential backoff (4 attempts)
        local pushed=false
        for attempt in 1 2 3 4; do
            if git push -u "$name" "$BRANCH" 2>/dev/null; then
                echo "✓"
                pushed=true
                ((success++))
                break
            fi
            delay=$((2 ** attempt))
            echo -n "(retry ${attempt}, ${delay}s)... "
            sleep "$delay"
        done

        if ! $pushed; then
            echo "✗ (failed after 4 attempts)"
            ((fail++))
        fi
    done

    echo
    echo "=== Mirror results: ${success} pushed, ${fail} failed ==="
}

case "${1:---push}" in
    --setup)
        setup_remotes
        ;;
    *)
        push_all
        ;;
esac
