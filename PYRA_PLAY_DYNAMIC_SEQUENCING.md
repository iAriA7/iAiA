# PyraPlay — Dynamic Sequencing + Playable Phi Variables

**Prepared for**: 8x H200 GPU + 180-core CPU cluster  
**Extracted Phi**: lib/phi.py (single source: PHI_TARGET=0.77, KAPPA, C_CRIT/OPT, I_G, KYBER512_PERF, H200_8X_180CORE, pyramid scaling)  
**Dynamic "Play"**: Tunable Phi sessions + Phi/I_G-driven re-sequencing of tasks.  
**Kyber-512 (evidence Carril 2024, Dang 2023, Wang 2024 + QS7001)**: μs-scale enclave session_key = Kyber_encapsulate(pk) before Dilithium. Low power, ideal for SwissVault/RSFS secure channels.

## Quick Start (H200 prep)
```bash
PYTHONPATH=. python3 scripts/pyra_play_dynamic_sequencing.py --h200 --play 3 --iaia
# produces evidence/pyra_play_dynamic/ (phi_plays, dynamic seqs, kyber512 sessions, h200 scale)
```

## Integration
- **pyraclaw**: PyraHelix_03 now uses central Phi for every turn (kyber_session in payload, dynamic phi_C/gate).
- **iAiA**: SovereignControlPlane.play_phi_sequence + kyber_enclave_session + dynamic_dispatch. PolicyTuner.play_phi_dynamic.
- **SwissVault / PQC**: Kyber before Dilithium for sessions (per "SwissVault/RSFS 10/10 Fit").
- **Sequencing rule**: High Phi/ig → prioritize Kyber + aggressive helix/iAiA. Low → conservative + extra verifies.

## Evidence
- `evidence/pyra_play_dynamic/` + tar.gz
- Phi variables, H200 180-core resource scale (Phi**n pyramid), Kyber perf numbers, live sequenced plays.

RSFS 10/10 sealed with low-latency Kyber-512 PQC channel + deterministic Phi/I_G attestation on 8xH200 180-core.

**Run it. Play the Phi. Sequence dynamically. Deploy on the hardware.**
