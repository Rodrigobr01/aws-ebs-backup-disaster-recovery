"""Real local file recovery drill, not EBS timing. No cloud credentials or network."""
import argparse
import hashlib
import html
import json
import shutil
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from recovery_drill import sha256_file, target

def iso():
    return datetime.now(timezone.utc).isoformat()

def run_drill(history, scenario="success", rto=5, rpo=30):
    if scenario not in ("success","corruption","missing","backup-failure","restore-failure"):
        raise ValueError("Unknown scenario")
    rto,rpo=target(rto),target(rpo)
    history.mkdir(parents=True,exist_ok=True)
    run_id=uuid.uuid4().hex
    result={"id":run_id,"mode":"measured-local-file-copy-not-ebs","scenario":scenario,
            "started_utc":iso(),"rto_target_s":rto,"rpo_target_s":rpo,
            "rto_observed_s":None,"rpo_observed_s":None,"integrity":"not_checked","status":"failed"}
    with tempfile.TemporaryDirectory(prefix="ebs-lab-") as tmp:
        root=Path(tmp); source=root/"source"; backup=root/"snapshot"; restored=root/"restored"
        source.mkdir(); backup.mkdir(); restored.mkdir()
        original=source/"file.txt"; original.write_bytes(b"Rodrigo local recovery fixture\n"*4096)
        expected=sha256_file(original)
        try:
            if scenario=="backup-failure": raise OSError("injected_backup_failure")
            shutil.copy2(original,backup/"file.txt")
            assert sha256_file(backup/"file.txt")==expected
            backup_at=time.perf_counter();result["recovery_point_utc"]=iso()
            failure=time.perf_counter()
            original.unlink()
            result["failure_utc"]=iso()
            result["rpo_observed_s"]=max(0,failure-backup_at)
            if scenario=="restore-failure":raise OSError("injected_restore_failure")
            if scenario!="missing":shutil.copy2(backup/"file.txt",restored/"file.txt")
            if scenario=="corruption":(restored/"file.txt").write_bytes(b"deliberately corrupt")
            actual=sha256_file(restored/"file.txt")
            result["expected_sha256"]=expected;result["actual_sha256"]=actual
            result["integrity"]="pass" if expected==actual else "fail"
            if result["integrity"]=="fail":raise ValueError("checksum_mismatch")
            result["rto_observed_s"]=time.perf_counter()-failure
            result["verified_utc"]=iso()
            result["status"]="pass" if result["rto_observed_s"]<=rto and result["rpo_observed_s"]<=rpo else "objective_breach"
        except (OSError,ValueError) as error:
            result["error"] = str(error) if str(error) in ("injected_backup_failure","injected_restore_failure","checksum_mismatch") else "missing_or_unreadable"
            if result["error"]=="missing_or_unreadable":result["integrity"]="fail"
    result["alert"]=None if result["status"]=="pass" else result.get("error","objective_breach")
    result["completed_utc"]=iso()
    path=history/(run_id+".json")
    with path.open("x",encoding="utf-8") as file:json.dump(result,file,indent=2)
    return result

def dashboard(history,output):
    records=[]
    for path in history.glob("*.json"):
        try:
            record=json.loads(path.read_text())
            if record.get("mode")=="measured-local-file-copy-not-ebs":records.append(record)
        except (ValueError,OSError):continue
    records.sort(key=lambda r:r["started_utc"],reverse=True)
    rows=[]
    for r in records:
        vals=[r["started_utc"],r["scenario"],r["status"],r["integrity"],
              f'{r["rto_observed_s"]:.6f}' if r["rto_observed_s"] is not None else "—",
              f'{r["rpo_observed_s"]:.6f}' if r["rpo_observed_s"] is not None else "—",
              r["alert"] or "—"]
        rows.append("<tr>"+"".join("<td>"+html.escape(str(v))+"</td>" for v in vals)+"</tr>")
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text("""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Recovery Lab | Rodrigo Brizola</title><style>body{font:16px system-ui;margin:3vw;background:#0f2133;color:#e8f1fa}table{border-collapse:collapse;width:100%}th,td{padding:12px;border-bottom:1px solid #456;text-align:left}h1{color:#75e4ce}.table{overflow:auto}</style><h1>Recovery Lab — AWS EBS v1.2.0</h1><p>Recuperação real de arquivos locais com SHA-256. Não mede desempenho EBS ou SLA. Falhas injetadas são controladas.</p>"""+
        f"<h2>{len(records)} ensaios · {sum(r['status']=='pass' for r in records)} aprovados · {sum(r['alert'] is not None for r in records)} alertas</h2>"+
        "<div class='table'><table><thead><tr><th>UTC</th><th>Cenário</th><th>Resultado</th><th>Integridade</th><th>RTO (s)</th><th>RPO (s)</th><th>Alerta</th></tr></thead><tbody>"+"".join(rows)+"</tbody></table></div></html>",encoding="utf-8")
    return len(records)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history",type=Path,default=Path("reports/local-history"))
    parser.add_argument("--dashboard",type=Path,default=Path("reports/local-dashboard.html"))
    parser.add_argument("--scenario",choices=["success","corruption","missing","backup-failure","restore-failure","all"],default="success")
    args=parser.parse_args()
    cases=("success","corruption","missing","backup-failure","restore-failure") if args.scenario=="all" else (args.scenario,)
    results=[run_drill(args.history,scenario) for scenario in cases]
    dashboard(args.history,args.dashboard)
    print(json.dumps(results,indent=2))
    return 0 if all((r["status"]=="pass")== (r["scenario"]=="success") for r in results) else 1

if __name__=="__main__":
    raise SystemExit(main())
