"""手動備份自動補跑：PC1 H:\\XQ → NAS、notebook 台指期訊號分析 → NAS

2026-12-24 新增。背景：這兩份側錄資料原本是「使用者叫一聲 → agent 跑 robocopy」，
斷線／關機／重開後就得再叫一次。現在由 Windows 排程 `ManualBackupAuto` 每 30 分鐘
（＋登入時）跑這支：有差額就補、沒差額幾秒結束；斷線中就紀錄 skip，下一輪自動重試。

規則（與先前手動備份一致）：
- 目的地 `\\\\<NAS>\\backup\\manual\\{台指期訊號分析,XQ_PC1}`（先試 LAN 192.168.1.121，不通改 tailnet 100.65.113.20）
- 來源：notebook 的 `D:\\!!AI agent 工作指南\\...\\台指期訊號分析`、PC1 的 `\\\\100.84.223.110\\XQ`
- 用 `robocopy /E`（**不加 /MIR**）：來源端刪掉/整理的檔，NAS 保留不動
- 只複製「檔名不存在或 size/mtime 不同」的檔案；複製後對這次新增/變更的檔案算
  SHA256（來源 vs NAS）確認，全數相符才算成功
- 來源不可達（PC1 關機／離線）或 NAS 不通 → 只寫 log、結束碼 0，下一輪再試

用法：
    python -X utf8 manual_backup_auto.py              # 正常（排程用）
    python -X utf8 manual_backup_auto.py --dry-run    # 只列差額，不複製
    python -X utf8 manual_backup_auto.py --full-hash  # 不管差額，全部檔案都算 SHA256
    python -X utf8 manual_backup_auto.py --only pc1_xq

結束碼：0＝成功或無事可做（含來源離線 skip）；1＝複製/驗證失敗（下一輪會重試）
"""
import argparse
import datetime
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_FILE = ROOT / "logs" / "manual_backup_auto.log"
ROBO_LOG_DIR = ROOT / "logs"
LOCK_FILE = ROOT / "working" / "_manual_backup_auto.lock"
CREATE_NO_WINDOW = 0x08000000  # Windows: 子行程不開黑視窗（pythonw／排程跑時不干擾側錄）

NAS_CANDIDATES = [
    Path(r"\\192.168.1.121\backup\manual"),
    Path(r"\\100.65.113.20\backup\manual"),
]

SOURCES = [
    {
        "name": "nbtf",
        "label": "notebook 台指期訊號分析",
        "src": Path(r"D:\!!AI agent 工作指南\奇狐勝劵與XQ與trading view程式轉換介面與回測軟體\台指期訊號分析"),
        "dst_rel": "台指期訊號分析",
    },
    {
        "name": "pc1xq",
        "label": "PC1 H:\\XQ",
        "src": Path(r"\\100.84.223.110\XQ"),
        "dst_rel": "XQ_PC1",
    },
]


def log(msg):
    """寫 log 檔＋（有 console 才）印出。pythonw 下 sys.stdout 是 None，不能讓它炸。"""
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    try:
        if sys.stdout is not None:
            print(line, flush=True)
    except Exception:
        pass
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def _pid_alive(pid):
    try:
        import ctypes
        from ctypes import wintypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not h:
            return False
        code = wintypes.DWORD()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and code.value == STILL_ACTIVE
    except Exception:
        return False


def acquire_lock():
    """同一時間只一個 instance（排程 IgnoreNew 之外，手動同時跑也擋）。"""
    try:
        LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        if LOCK_FILE.exists():
            try:
                old = int(LOCK_FILE.read_text(encoding="utf-8").strip() or 0)
            except Exception:
                old = 0
            if old and old != os.getpid() and _pid_alive(old):
                return False
        LOCK_FILE.write_text(str(os.getpid()), encoding="utf-8")
        return True
    except OSError:
        return True


def release_lock():
    try:
        if LOCK_FILE.exists() and LOCK_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
            LOCK_FILE.unlink()
    except OSError:
        pass


def is_dir_safe(p):
    try:
        return Path(p).is_dir()
    except OSError:
        return False


def exists_safe(p):
    try:
        return os.path.exists(p)
    except OSError:
        return False


def pick_nas():
    for base in NAS_CANDIDATES:
        if is_dir_safe(base):
            return base
    return None


def walk(root):
    """{relative_path: (size, mtime_int)}；root 不存在回 None。"""
    if not is_dir_safe(root):
        return None
    out = {}
    for dp, dns, fns in os.walk(root):
        for fn in fns:
            full = os.path.join(dp, fn)
            try:
                st = os.stat(full)
            except OSError:
                continue
            rel = os.path.relpath(full, root)
            out[rel] = (st.st_size, int(st.st_mtime))
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def backup_one(s, nas_base, dry_run=False, full_hash=False):
    name = s["name"]
    src = s["src"]
    dst = nas_base / s["dst_rel"]
    log(f"--- [{name}] {s['label']} → {dst}")
    s_walk = walk(src)
    if s_walk is None:
        log(f"  SKIP 來源不可達（離線／關機？）：{src}")
        return True
    if not is_dir_safe(dst):
        try:
            dst.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            log(f"  SKIP 目的地無法建立：{e}")
            return True
    d_walk = walk(dst) or {}
    changed = sorted(r for r in s_walk if r not in d_walk or s_walk[r] != d_walk[r])
    if not changed:
        if not full_hash:
            log(f"  無差額（src {len(s_walk)} 檔，dst {len(d_walk)} 檔）")
            return True
        check = sorted(s_walk)
        log(f"  無差額；--full-hash → 全部 {len(check)} 檔算 SHA256")
    else:
        tot = sum(s_walk[r][0] for r in changed)
        log(f"  差額：{len(changed)} 檔（{tot / 2**30:.2f} GiB）")
        for r in changed[:15]:
            log(f"    + {s_walk[r][0] / 1048576:9.1f} MB  {r}")
        if len(changed) > 15:
            log(f"    …另有 {len(changed) - 15} 檔")
        check = changed
        if dry_run:
            log("  [dry-run] 不複製")
            return True

        robolog = ROBO_LOG_DIR / f"robocopy_auto_{name}.log"
        cmd = [
            "robocopy", str(src), str(dst), "/E", "/J", "/COPY:DAT", "/DCOPY:T",
            "/R:3", "/W:3", "/NP", f"/LOG+:{robolog}",
        ]
        t0 = datetime.datetime.now()
        try:
            # 無 console 視窗（pythonw／排程執行時，robocopy 是 console 程式，
            # 不給 CREATE_NO_WINDOW 會閃一個黑視窗，螢幕側錄會被干擾）
            r = subprocess.run(cmd, capture_output=True, timeout=6 * 3600,
                               creationflags=CREATE_NO_WINDOW)
            rc = r.returncode
        except Exception as e:
            log(f"  robocopy 異常：{e}")
            return False
        dt = (datetime.datetime.now() - t0).total_seconds()
        if rc >= 8:
            log(f"  robocopy 失敗 rc={rc}（{dt:.0f}s），詳見 {robolog}；下一輪重試")
            return False
        log(f"  robocopy rc={rc}（{dt:.0f}s）")

    # 複製後驗證：清單/大小/mtime
    s_after = walk(src)
    d_after = walk(dst) or {}
    if s_after is None:
        log("  驗證中断：來源又不可達")
        return False
    missing = [r for r in s_after if r not in d_after]
    size_bad = [r for r in s_after if r in d_after and s_after[r][0] != d_after[r][0]]
    mtime_bad = [r for r in s_after if r in d_after and s_after[r][1] != d_after[r][1]]
    if missing or size_bad or mtime_bad:
        log(f"  驗證失敗：missing={len(missing)} size_bad={len(size_bad)} mtime_bad={len(mtime_bad)}")
        for r in (missing + size_bad)[:5]:
            log(f"    ! {r}")
        return False
    hash_bad = 0
    for i, r in enumerate(check, 1):
        if r not in s_after or r not in d_after:
            hash_bad += 1
            continue
        try:
            a = sha256(os.path.join(src, r))
            b = sha256(os.path.join(dst, r))
        except OSError as e:
            log(f"    讀取失敗（{r}）：{e}")
            hash_bad += 1
            continue
        if a != b:
            hash_bad += 1
            log(f"    HASH BAD: {r}")
    if hash_bad:
        log(f"  SHA256 驗證失敗 {hash_bad}/{len(check)} 檔（下一輪重試）")
        return False
    log(f"  OK：複製+驗證完成；SHA256 {len(check)}/{len(check)} 相符；dst 共 {len(d_after)} 檔 / "
        f"{sum(v[0] for v in d_after.values())} bytes")
    return True


def main():
    ap = argparse.ArgumentParser(description="手動備份自動補跑（PC1 H:\\XQ、notebook 台指期訊號分析 → NAS）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--full-hash", action="store_true")
    ap.add_argument("--only", help="只做其中一個來源（nbtf 或 pc1xq）")
    args = ap.parse_args()

    if not acquire_lock():
        log("另一個 instance 正在跑，跳過")
        return 0
    try:
        nas = pick_nas()
        if nas is None:
            log("SKIP NAS 不可達（LAN/tailnet 都不通），下一輪再試")
            return 0
        log(f"===== manual_backup_auto 開始（NAS={nas}）=====")
        ok = True
        for s in SOURCES:
            if args.only and s["name"] != args.only:
                continue
            try:
                r = backup_one(s, nas, dry_run=args.dry_run, full_hash=args.full_hash)
            except Exception as e:
                log(f"[{s['name']}] 未預期錯誤：{type(e).__name__}: {e}")
                r = False
            ok = ok and r
        log(f"===== 結束：{'全部 OK' if ok else '有失敗，下一輪重試'} =====")
        return 0 if ok else 1
    finally:
        release_lock()


if __name__ == "__main__":
    sys.exit(main())
