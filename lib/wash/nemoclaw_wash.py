"""NemoClaw -> PyraClaw Wash + Sandbox + DOI Anchor. DD7 International GmbH."""
import hashlib, json, os, re, time
from pathlib import Path

PHI = 0.77; DOI = "10.5281/zenodo.18910246"; ORCID = "0009-0001-9561-5483"; PATENT = "PCT/EP2025/080977"
HEADER = f'# PyraClaw Sovereign Code\n# Washed from NemoClaw\n# DD7 International GmbH | Patent: {PATENT}\n# DOI: {DOI} | PHI: {PHI}\n'
PATTERNS = [("nemoclaw","pyraclaw"),("NemoClaw","PyraClaw"),("NEMOCLAW","PYRACLAW"),("openclaw","pyraclaw"),("OpenClaw","PyraClaw")]
EXCLUDE = ["__pycache__",".pyc",".git","node_modules",".egg-info"]

def five_dip_seal(data):
    enc = data.encode()
    h1 = hashlib.sha256(enc).hexdigest()
    h2 = hashlib.sha512((h1+"pyravault").encode()).hexdigest()
    h3 = hashlib.sha3_256((h2+h1).encode()).hexdigest()
    h4 = hashlib.sha3_512((h3+h2).encode()).hexdigest()
    h5 = hashlib.shake_256((h4+h1).encode()).hexdigest(64)
    final = hashlib.sha3_512((h1+h2+h3+h4+h5).encode()).hexdigest()
    return {"cCode":h1,"aaCode":h2,"acCode":h3,"caCode":h4,"ioCode":h5,"final_seal":final,"zenodo_doi":f"10.5281/zenodo.pyraclaw-{final[:8]}"}

def wash_content(content, is_python=False):
    washed = content; count = 0
    for p, r in PATTERNS:
        new = re.sub(p, r, washed)
        if new != washed: count += 1
        washed = new
    if is_python and "PyraClaw Sovereign" not in washed:
        washed = HEADER + "\n" + washed
    return washed, count

def wash_directory(source, output, dry_run=False):
    files = []
    for root, dirs, fnames in os.walk(source):
        dirs[:] = [d for d in dirs if not any(e in d for e in EXCLUDE)]
        for f in fnames:
            if any(e in f for e in EXCLUDE): continue
            if f.endswith((".py",".md",".txt",".yaml",".yml",".json",".toml",".js",".ts")):
                files.append(os.path.join(root, f))
    results = []; total_rep = 0
    for fpath in files:
        try:
            with open(fpath, "r", errors="replace") as f: content = f.read()
            washed, reps = wash_content(content, fpath.endswith(".py"))
            total_rep += reps
            seal = five_dip_seal(washed)
            rel = os.path.relpath(fpath, source)
            out = os.path.join(output, rel)
            if not dry_run:
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, "w") as f: f.write(washed)
            results.append({"file":rel,"reps":reps,"seal":seal["final_seal"][:16],"doi":seal["zenodo_doi"]})
            if reps > 0: print(f"  [Wash] {rel}: {reps} replacements")
        except Exception as e: print(f"  [Skip] {fpath}: {e}")
    tamper_checksum = hashlib.sha3_256("|".join(r["seal"] for r in results).encode()).hexdigest()
    if not dry_run:
        manifest = {"source":source,"output":output,"files":len(results),"replacements":total_rep,"tamper_checksum":tamper_checksum,"doi":DOI,"orcid":ORCID,"results":results,"note":"tamper_checksum proves capsule integrity only; compliance gates (RSFS/QDP) set actual verdicts. No unassailable claims."}
        with open(os.path.join(output,"WASH_MANIFEST.json"),"w") as f: json.dump(manifest, f, indent=2)
    print(f"\n[Wash] {len(results)} files, {total_rep} replacements, tamper_checksum={tamper_checksum[:16]}")
    return {"files":len(results),"replacements":total_rep,"tamper_checksum":tamper_checksum}
