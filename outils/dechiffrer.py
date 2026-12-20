#!/usr/bin/env python3
"""Batch-decrypt encrypted Tesla dashcam clips (firmware 2026.20+).

Usage:
    python3 -I dechiffrer.py [drive_dir] [output_dir] [--test] [--workers N]

  drive_dir     the drive's TeslaCam folder, read only and never modified.
                Optional: when omitted, the plugged-in Tesla drive is found
                automatically (Windows drive letters, /Volumes on macOS,
                /media and /run/media on Linux).
  output_dir    where the decrypted copies go, mirroring the drive's layout.
                Optional: when omitted, the copies go to a "TeslaCam_decrypted"
                folder in the user's home folder. If an external drive or another
                USB drive is plugged in, the tool lists the choices with their free
                space and asks which one to use (the Tesla drive is never offered).
  --test        read the headers and count the files, without contacting Tesla
                or writing anything

Works on Linux, macOS and Windows with Python 3.9+ and the "cryptography" package.

The Tesla token is prompted for at start-up (hidden input) or read from the
TESLA_TOKEN environment variable. It is never printed or written to disk, and it
is only sent to https://dashcam.tesla.com (hard-coded below).

What is sent to Tesla for each file: its identifier and the ownership metadata
already stored in its header (VIN, key_id, timestamp, wrapped key, public key).
The video itself never leaves the machine.

Container format (as documented by github.com/crstian19/tesla-dashcam-decrypt-go,
MIT license, reviewed at commit 6c1a4b0):
  0x0000  8   plaintext MP4 size (uint64, big-endian)
  0x0004  16  correlation id (sent as "id")
  0x0014  4   signature: 0x00001000
  0x1000  4   key_id    | 0x1004 65 public key (0x04...) | 0x1045 17 VIN
  0x1056  8   timestamp | 0x105e 44 wrapped key
  0x2000+     4096-byte AES-128-CBC pages; the IV of page n is
              MD5(MD5(key) + str(n), zero-padded to 32 bytes)

User-facing messages are shown in English, then French.
"""
import argparse, base64, concurrent.futures as cf, getpass, glob, hashlib, json, os, shutil
import ssl, string, struct, sys, tempfile, threading, time, urllib.error, urllib.request

if sys.version_info < (3, 9):
    sys.exit("Python 3.9 or later is required. / Python 3.9 ou plus récent est nécessaire.")

try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except ImportError:
    sys.exit("The 'cryptography' package is missing. Install it with:\n"
             "Le paquet 'cryptography' est manquant. Installez-le avec :\n"
             f"    {os.path.basename(sys.executable)} -m pip install cryptography")

# Never crash on a console that cannot show some characters (e.g. the progress bar).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

API = "https://dashcam.tesla.com"  # hard-coded: the token is never sent anywhere else
BATCH_PATH = "/api/1/decrypt/batch"
BATCH_SIZE = 20
PAGE = 4096
PAYLOAD = 0x2000
META = 0x1000


class NotEncrypted(Exception):
    pass


class Unauthorized(Exception):
    pass


# ---------------------------------------------------------------- header
def read_header(path):
    with open(path, "rb") as f:
        probe = f.read(META + 4)
        if len(probe) < 0x18 or struct.unpack(">I", probe[0x14:0x18])[0] != META:
            raise NotEncrypted()
        if len(probe) < META + 4:
            raise ValueError("truncated file, incomplete header / fichier tronqué, en-tête incomplet")
        if probe[META:META + 4] == b"\0\0\0\0":
            raise ValueError("metadata never written, interrupted clip / métadonnées jamais écrites, clip interrompu")
        size = struct.unpack(">Q", probe[0:8])[0]
        if size == 0:
            raise ValueError("declared size is zero / taille déclarée nulle")
        f.seek(META)
        meta = f.read(0x105e + 44 - META)
    if len(meta) < 0x105e + 44 - META:
        raise ValueError("truncated file, incomplete metadata / fichier tronqué, métadonnées incomplètes")

    def field(off, n):
        return meta[off - META: off - META + n]

    pub = field(0x1004, 65)
    if pub[0] != 4:
        raise ValueError("invalid public key / clé publique invalide")
    vin = field(0x1045, 17).rstrip(b"\0")
    if len(vin) != 17 or any(c > 0x7F for c in vin):
        raise ValueError("invalid VIN / VIN invalide")
    h = probe[4:20].hex()
    return {
        "id": f"{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}",
        "size": size,
        "vin": vin.decode(),
        "key_id": struct.unpack(">I", field(0x1000, 4))[0],
        "timestamp": struct.unpack(">Q", field(0x1056, 8))[0],
        "wrapped_key": base64.b64encode(field(0x105e, 44)).decode(),
        "public_key": base64.b64encode(pub).decode(),
    }


# ---------------------------------------------------------------- decryption
def page_iv(root, n):
    m = root + str(n).encode()
    return hashlib.md5(m.ljust(32, b"\0")).digest()


def looks_right(path, first_page):
    """Sanity-check the first decrypted page (CBC does not report a wrong key)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".mp4":
        return first_page[4:8] == b"ftyp"
    if ext == ".json":
        return first_page.lstrip()[:1] in (b"{", b"[")
    if ext == ".png":
        return first_page[:8] == b"\x89PNG\r\n\x1a\n"
    return True


def decrypt_file(src, dst_tmp, hdr, key):
    """Write the plaintext MP4 to dst_tmp. Raise if the key does not match."""
    root = hashlib.md5(key).digest()
    algo = algorithms.AES(key)
    remaining = hdr["size"]
    with open(src, "rb") as fi, open(dst_tmp, "wb") as fo:
        fi.seek(PAYLOAD)
        n = 0
        while remaining > 0:
            page = fi.read(PAGE)
            if len(page) != PAGE:
                raise ValueError(f"incomplete data at page {n} / données incomplètes à la page {n}")
            d = Cipher(algo, modes.CBC(page_iv(root, n))).decryptor()
            clear = d.update(page) + d.finalize()
            if n == 0 and not looks_right(src, clear):
                raise ValueError("unreadable output, the key does not match / résultat illisible, la clé ne correspond pas")
            out = clear[:remaining]
            fo.write(out)
            remaining -= len(out)
            n += 1


# ---------------------------------------------------------------- Tesla API
def fetch_keys(token, batch):
    """batch: headers with unique ids. Return ({id: key}, {id: error})."""
    items = [{k: h[k] for k in ("id", "vin", "key_id", "timestamp", "wrapped_key", "public_key")}
             for h in batch]
    body = json.dumps({"items": items}).encode()
    last = None
    for attempt in range(4):
        if attempt:
            time.sleep(2 ** (attempt - 1))
        req = urllib.request.Request(API + BATCH_PATH, data=body, method="POST", headers={
            "Authorization": "Bearer " + token, "Content-Type": "application/json",
            "Accept": "application/json", "Origin": API, "Referer": API + "/"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read((4 << 20) + 1)
            if len(raw) > 4 << 20:
                raise ValueError("response is implausibly large / réponse anormalement grande")
            res = json.loads(raw)
            keys, errs = {}, {}
            for x in res.get("results", []):
                if x.get("error"):
                    errs[x.get("id")] = x["error"]
                else:
                    keys[x["id"]] = base64.b64decode(x["key"])
            return keys, errs
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise Unauthorized()
            last = f"HTTP {e.code}"
            if e.code != 429 and e.code < 500:
                break
        except (urllib.error.URLError, TimeoutError) as e:
            if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
                raise RuntimeError(
                    "Python cannot check Tesla's HTTPS certificate. On macOS, open the Python folder in "
                    "Applications and double-click 'Install Certificates.command', then try again. / "
                    "Python ne parvient pas à vérifier le certificat HTTPS de Tesla. Sur Mac, ouvrez le "
                    "dossier Python dans Applications et double-cliquez sur 'Install Certificates.command', "
                    "puis réessayez.")
            last = str(e)
    raise RuntimeError(f"key request failed / échec de la demande de clés: {last}")


def describe_token(token):
    """Show what the token allows and when it expires, decoded locally."""
    try:
        part = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except Exception:  # noqa: BLE001
        print("(This token cannot be decoded locally, so its permissions cannot be shown.)\n"
              "(Ce jeton n'est pas lisible localement : impossible d'afficher ses droits.)")
        return
    scp = claims.get("scp") or claims.get("scope") or "not stated / non indiqué"
    if isinstance(scp, str):
        scp = scp.split()
    exp = claims.get("exp")
    mins = int((exp - time.time()) / 60) if exp else None
    scopes = ", ".join(scp) if isinstance(scp, list) else scp
    print(f"Token permissions: {scopes} | " + (f"expires in {mins} min" if exp else "no expiry stated"))
    print(f"Droits du jeton : {scopes} | " + (f"expire dans {mins} min" if exp else "expiration non indiquée"))
    risques = [x for x in (scp if isinstance(scp, list) else []) if "vehicle_cmds" in x or "vehicle_charging" in x]
    if risques:
        print("WARNING: this token can also control the car (" + ", ".join(risques) + ").")
        print("ATTENTION : ce jeton permet aussi de commander la voiture.")
        if input("Continue anyway? / Continuer quand même ? (yes/oui, no/non) ").strip().lower() not in ("yes", "oui"):
            sys.exit("Stopped. / Arrêt demandé.")


# ---------------------------------------------------------------- drive detection
def find_drives(system=None, isdir=os.path.isdir, globber=glob.glob, user=None):
    """Return the TeslaCam folders of the plugged-in drives, for the given OS."""
    system = system or ("windows" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux")
    if system == "windows":
        cands = [f"{letter}:\\TeslaCam" for letter in string.ascii_uppercase[2:]]
        return [c for c in cands if isdir(c)]
    if system == "mac":
        pats = ["/Volumes/*/TeslaCam"]
    else:
        user = user or os.environ.get("USER") or os.environ.get("LOGNAME") or "*"
        pats = [f"/media/{user}/*/TeslaCam", f"/run/media/{user}/*/TeslaCam", "/media/*/TeslaCam", "/mnt/*/TeslaCam"]
    found = []
    for pat in pats:
        for c in sorted(globber(pat)):
            if isdir(c) and c not in found:
                found.append(c)
    return found


def choose_drive():
    """Find the Tesla drive automatically, asking only when there are several."""
    drives = find_drives()
    if not drives:
        sys.exit("No Tesla drive found (no 'TeslaCam' folder on the plugged-in drives). Plug in the USB drive, "
                 "wait a few seconds and try again, or give the TeslaCam folder path after the command.\n"
                 "Aucune clé Tesla trouvée (pas de dossier 'TeslaCam' sur les clés branchées). Branchez la clé, "
                 "attendez quelques secondes et réessayez, ou indiquez le chemin du dossier TeslaCam après la commande.")
    if len(drives) == 1:
        return drives[0]
    print("Several Tesla drives found. / Plusieurs clés Tesla trouvées :")
    for i, d in enumerate(drives, 1):
        print(f"  {i}. {d}")
    while True:
        choice = input("Which one? Type its number, then Enter. / Laquelle ? Tapez son numéro, puis Entrée : ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(drives):
            return drives[int(choice) - 1]


# ---------------------------------------------------------------- output choice
OUT_NAME = "TeslaCam_decrypted"
# Windows drive types (GetDriveTypeW): only local disks are offered, never CD/DVD or network drives.
DRIVE_REMOVABLE, DRIVE_FIXED = 2, 3


def windows_disks():
    """Roots of the local disks (fixed or removable) that have a volume, e.g. ['C:\\', 'E:\\']."""
    import ctypes
    k = ctypes.windll.kernel32
    old = k.SetErrorMode(1)  # SEM_FAILCRITICALERRORS: no "insert a disk" pop-up for an empty card reader
    try:
        mask, roots = k.GetLogicalDrives(), []
        for i, letter in enumerate(string.ascii_uppercase):
            root = f"{letter}:\\"
            if mask >> i & 1 and k.GetDriveTypeW(root) in (DRIVE_REMOVABLE, DRIVE_FIXED) and os.path.isdir(root):
                roots.append(root)
        return roots
    finally:
        k.SetErrorMode(old)


def windows_label(root):
    """Volume name of a Windows disk, or '' if it has none."""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(261)
        if ctypes.windll.kernel32.GetVolumeInformationW(root, buf, 261, None, None, None, None, 0):
            return buf.value
    except Exception:  # noqa: BLE001
        pass
    return ""


# File systems never offered: network shares, CD/DVD images, read-only system images.
SKIP_FS = {"nfs", "nfs4", "cifs", "smb3", "smbfs", "afpfs", "webdav", "davfs", "fuse.sshfs", "sshfs",
           "fuse.rclone", "9p", "ceph", "glusterfs", "iso9660", "udf", "cd9660", "squashfs", "cvmfs"}


def mount_types(system=None):
    """{mount point: file system type} on macOS and Linux, {} if unknown."""
    system = system or ("windows" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux")
    types = {}
    try:
        if system == "linux":
            with open("/proc/self/mounts") as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 3:
                        mp = parts[1].replace("\\040", " ").replace("\\011", "\t").replace("\\134", "\\")
                        types[mp] = parts[2]
        elif system == "mac":
            import re, subprocess
            out = subprocess.run(["/sbin/mount"], capture_output=True, text=True, timeout=10).stdout
            for line in out.splitlines():
                m = re.search(r" on (.+) \(([\w.]+)", line)
                if m:
                    types[m.group(1)] = m.group(2)
    except Exception:  # noqa: BLE001
        pass
    return types


def find_disks(system=None, globber=glob.glob, ismount=os.path.ismount, user=None, fstypes=None):
    """Return (root, name) for each mounted disk other than the system's own folders."""
    system = system or ("windows" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux")
    if system == "windows":
        out = []
        for root in windows_disks():
            label = windows_label(root)
            out.append((root, f"{root[:2]} {label}".strip()))
        return out
    if system == "mac":
        pats = ["/Volumes/*"]
    else:
        user = user or os.environ.get("USER") or os.environ.get("LOGNAME") or "*"
        pats = [f"/media/{user}/*", f"/run/media/{user}/*", "/media/*", "/mnt/*"]
    out = []
    for pat in pats:
        for c in sorted(globber(pat)):
            # only real mount points: skips /media/<user> itself, empty /mnt folders and
            # macOS's "Macintosh HD" link to the system disk
            if ismount(c) and c not in [r for r, _ in out]:
                out.append((c, os.path.basename(c.rstrip("\\/")) or c))
    fstypes = mount_types(system) if fstypes is None else fstypes
    return [(r, n) for r, n in out if fstypes.get(r, "").lower() not in SKIP_FS]


def device_of(path, stat=os.stat):
    """Device id of the disk that holds path (or its nearest existing parent), None if unknown."""
    path = os.path.abspath(path)
    while not os.path.exists(path):
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent
    try:
        return stat(path).st_dev
    except OSError:
        return None


def mount_root(path, ismount=os.path.ismount):
    """The mount point (disk root) that holds path or its nearest existing parent."""
    path = os.path.abspath(path)
    while not os.path.exists(path):
        path = os.path.dirname(path)
    while not ismount(path):
        parent = os.path.dirname(path)
        if parent == path:
            break
        path = parent
    return path


DISK_FOLDERS = ("/Volumes", "/media", "/run/media", "/mnt")


def output_problem(out_root, src_root, home=None, ismount=os.path.ismount, stat=os.stat):
    """Why an output folder given on the command line cannot be used, or None."""
    home = home or os.path.expanduser("~")
    out = os.path.abspath(out_root)
    if device_of(out, stat) is None:
        return "drive not found / disque introuvable"
    root = mount_root(out, ismount)
    # a folder under /Volumes, /media or /mnt whose disk is not mounted: writing there would
    # silently fill the computer's own disk instead
    if os.name != "nt" and any(out == c or out.startswith(c + "/") for c in DISK_FOLDERS) \
            and not any(root == c or root.startswith(c + "/") for c in DISK_FOLDERS):
        return "disk not plugged in / disque non branché"
    src_dev = device_of(src_root, stat)
    if src_dev is not None and src_dev != device_of(home, stat) and device_of(out, stat) == src_dev:
        return "on the Tesla drive / sur la clé Tesla"
    if device_of(root, stat) != device_of(home, stat) and os.path.isdir(os.path.join(root, "TeslaCam")):
        return "on another Tesla drive / sur une autre clé Tesla"
    return None


def is_time_machine(root):
    """Time Machine backup disk, old (HFS+) or new (APFS) layout."""
    try:
        names = os.listdir(root)
    except OSError:
        return False
    import re
    return "Backups.backupdb" in names or os.path.basename(root.rstrip("/")).startswith("Backups of ") \
        or any(re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d{6}\.(backup|previous|inprogress)", n) for n in names)


def can_write(folder, dry=False):
    """True if a file can be created in folder. The test file is removed at once.
    In a dry run nothing is written, so only the permissions are checked."""
    if dry:
        return os.access(folder, os.W_OK)
    try:
        fd, p = tempfile.mkstemp(prefix=".tesla-decrypt-write-test-", dir=folder)
        os.close(fd)
        os.remove(p)
        return True
    except OSError:
        return False


def space_needed(out_root, todo, copies):
    """Bytes still to write into out_root, and the number of videos already there."""
    need, done = 0, 0
    for h in todo:
        if os.path.exists(os.path.join(out_root, h["rel"])):
            done += 1
        else:
            need += h["size"]
    for p, rel, size in copies:
        if not os.path.exists(os.path.join(out_root, rel)):
            need += size
    return need, done


def list_destinations(src_root, todo, copies, disks=None, home=None,
                      stat=os.stat, usage=shutil.disk_usage, writable=can_write):
    """The computer, then every other plugged-in disk, each with its free space and
    whether it can be used. The Tesla drive and the computer's own disks are left out."""
    home = home or os.path.expanduser("~")
    disks = find_disks() if disks is None else disks
    src_dev, home_dev = device_of(src_root, stat), device_of(home, stat)
    dests, seen = [], set()

    def add(label, base, is_home):
        out_root = os.path.join(base, OUT_NAME)
        d = {"label": label, "path": out_root, "home": is_home, "ok": False, "why": "", "free": 0, "need": 0, "done": 0}
        dests.append(d)
        try:
            d["free"] = usage(base).free
        except OSError:
            d["why"] = "unreadable / illisible"
            return
        d["need"], d["done"] = space_needed(out_root, todo, copies)
        if not is_home and os.path.isdir(os.path.join(base, "TeslaCam")):
            d["why"] = "Tesla drive / clé Tesla"
        elif not is_home and is_time_machine(base):
            d["why"] = "Time Machine backup / sauvegarde Time Machine"
        elif not writable(out_root if os.path.isdir(out_root) else base, True):  # permissions only: nothing written
            d["why"] = "read only / lecture seule"
        elif d["free"] < d["need"] * 1.05:
            d["why"] = "not enough space / pas assez de place"
        else:
            d["ok"] = True

    add("This computer / Cet ordinateur", home, True)
    for root, name in disks:
        dev = device_of(root, stat)
        if dev is None or dev in (src_dev, home_dev) or dev in seen:
            continue  # the Tesla drive itself, the computer's own disk, or a disk already listed
        seen.add(dev)
        add(f"Disk / Disque {name}", root, False)
    return dests


def show_destinations(dests):
    for i, d in enumerate(dests, 1):
        mark = "OK" if d["ok"] else "X  " + d["why"]
        resume = f" | {d['done']} already done / déjà faits" if d["done"] else ""
        print(f"  {i}. {d['label']} — {d['free']/1e9:.0f} GB free / Go libres, "
              f"{d['need']/1e9:.0f} GB needed / Go nécessaires{resume} — {mark}")
        print(f"     {d['path']}")


def no_space_message(need):
    gb = max(1, round(need * 1.05 / 1e9 + 0.5))
    return (f"Not enough space. Free up space, or plug in an external drive (or a USB drive) with at least "
            f"{gb} GB free and run the same command again: the tool will offer to use it.\n"
            f"Pas assez de place. Libérez de la place, ou branchez un disque externe (ou une clé USB) avec au "
            f"moins {gb} Go libres et relancez la même commande : l'outil vous proposera de l'utiliser.")


def choose_output(dests, ask=input, probe=can_write):
    """Pick the output folder. Without any other disk plugged in, use the computer
    without asking (as before); otherwise list the choices and ask."""
    home = dests[0]
    if len(dests) == 1:
        if not home["ok"]:
            show_destinations(dests)
            sys.exit(no_space_message(home["need"]))
        return home["path"]

    def usable(d):
        base = d["path"] if os.path.isdir(d["path"]) else os.path.dirname(d["path"])
        if probe(base):
            return True
        print("Cannot write to this disk (read only?). / Impossible d'écrire sur ce disque (lecture seule ?).")
        d["ok"], d["why"] = False, "read only / lecture seule"
        return False
    print("Where should the decrypted videos go? / Où mettre les vidéos déchiffrées ?")
    show_destinations(dests)
    if not any(d["ok"] for d in dests):
        sys.exit(no_space_message(min(d["need"] for d in dests)))
    while True:
        c = ask("Type a number, then Enter. / Tapez un numéro, puis Entrée : ").strip()
        if c.isdigit() and 1 <= int(c) <= len(dests):
            d = dests[int(c) - 1]
            if d["ok"] and usable(d):
                return d["path"]
            if not any(x["ok"] for x in dests):
                sys.exit(no_space_message(min(x["need"] for x in dests)))
            if not d["ok"] and d["why"] == "read only / lecture seule":
                continue
            print(f"This choice cannot be used ({d['why']}). / Ce choix n'est pas utilisable ({d['why']}).")


# ---------------------------------------------------------------- decryption loop
def submit_all(ex, futs, pending, token, work, lock, st, echecs, workers):
    """Ask Tesla for the keys batch by batch and queue the decryption of each file."""
    while pending:
        batch, seen, rest = [], set(), []
        for h in pending:
            if len(batch) < BATCH_SIZE and h["id"] not in seen:
                seen.add(h["id"])
                batch.append(h)
            else:
                rest.append(h)
        pending = rest
        try:
            keys, errs = fetch_keys(token, batch)
        except Unauthorized:
            print("\nToken rejected or expired: get a new one from dashcam.tesla.com and run the "
                  "same command again (finished files are skipped).")
            print("Jeton refusé ou expiré : récupérez-en un nouveau sur dashcam.tesla.com et relancez "
                  "la même commande (ce qui est déjà fait sera sauté).")
            ex.shutdown(cancel_futures=True)
            break
        except RuntimeError as e:
            with lock:
                for h in batch:
                    echecs.append(f"{h['rel']} : {e}")
                    st["ko"] += 1
            continue
        for h in batch:
            if h["id"] in keys:
                futs.append(ex.submit(work, h, keys[h["id"]]))
            else:
                with lock:
                    st["ko"] += 1
                    echecs.append(f"{h['rel']} : {errs.get(h['id'], 'no key returned / pas de clé renvoyée')}")
        # do not queue too far ahead of the workers
        while sum(not f.done() for f in futs) > workers * 3:
            time.sleep(0.2)


def stop_cleanly(ex, st):
    """Ctrl+C: let the files in progress finish, drop the rest, and explain how to resume."""
    print("\n\nStopping: finishing the files in progress... / Arrêt : fin des fichiers en cours...", flush=True)
    try:
        ex.shutdown(wait=True, cancel_futures=True)
    except KeyboardInterrupt:  # second Ctrl+C: quit at once (only the files in progress are lost)
        print("\nStopped. / Arrêté.", flush=True)
        os._exit(130)
    print(f"Stopped after {st['ok']} files. Run the same command again to resume: finished files are skipped.")
    print(f"Arrêté après {st['ok']} fichiers. Relancez la même commande pour reprendre : "
          "ce qui est déjà fait sera sauté.", flush=True)
    sys.exit(130)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Batch-decrypt Tesla dashcam clips from a USB drive. / "
                                 "Déchiffre en lot les clips dashcam Tesla d'une clé USB.")
    ap.add_argument("source", nargs="?", help="the drive's TeslaCam folder (found automatically if omitted) / "
                    "le dossier TeslaCam de la clé (trouvé automatiquement s'il est omis)")
    ap.add_argument("sortie", nargs="?", help="output folder (default: TeslaCam_decrypted in your home folder) / "
                    "dossier de sortie (par défaut : TeslaCam_decrypted dans votre dossier personnel)")
    ap.add_argument("--test", action="store_true", help="dry run: contact no one, write nothing / essai à blanc : ne contacte personne, n'écrit rien")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    src_root = os.path.abspath(os.path.expanduser(a.source)) if a.source else choose_drive()
    if not os.path.isdir(src_root):
        sys.exit(f"Folder not found / dossier introuvable: {src_root}")
    if os.path.basename(src_root.rstrip("\\/")) != "TeslaCam" and os.path.isdir(os.path.join(src_root, "TeslaCam")):
        src_root = os.path.join(src_root, "TeslaCam")  # the drive root was given (e.g. E: on Windows)
    print(f"Tesla drive / clé Tesla : {src_root}")
    out_root = None
    if a.sortie:
        out_root = os.path.abspath(os.path.expanduser(a.sortie))
        if out_root == src_root or out_root.startswith(src_root + os.sep):
            sys.exit("The output folder must be outside the drive. / Le dossier de sortie doit être en dehors de la clé.")
        why = output_problem(out_root, src_root)
        if why:
            sys.exit(f"This output folder cannot be used ({why}): {out_root}\n"
                     f"Ce dossier de sortie n'est pas utilisable ({why}) : {out_root}")

    # 1. inventory (the drive is only read)
    allenc, allcopies, erreurs = [], [], []
    for root, _, files in os.walk(src_root):
        for f in sorted(files):
            p = os.path.join(root, f)
            if not os.path.isfile(p) or os.path.islink(p):
                continue
            rel = os.path.relpath(p, src_root)
            if not f.lower().endswith(".mp4"):
                # event.json, thumb.png, README: small files use an undocumented variant
                # of the format, so they are copied as is (the event time is in the folder name)
                allcopies.append((p, rel, os.path.getsize(p)))
                continue
            try:
                h = read_header(p)
            except NotEncrypted:
                allcopies.append((p, rel, os.path.getsize(p)))
                continue
            except Exception as e:  # noqa: BLE001
                erreurs.append(f"{rel} : {e}")
                continue
            h.update(src=p, rel=rel)
            allenc.append(h)

    # 2. where to write
    if out_root is None:
        dests = list_destinations(src_root, allenc, allcopies)
        if a.test:
            print("Possible destinations / destinations possibles :")
            show_destinations(dests)
            out_root = dests[0]["path"]
        else:
            out_root = choose_output(dests)
    print(f"Output / sortie         : {out_root}")
    todo, deja = [], 0
    for h in allenc:
        h["dst"] = os.path.join(out_root, h["rel"])
        if os.path.exists(h["dst"]):
            deja += 1
        else:
            todo.append(h)
    copies = [(p, os.path.join(out_root, rel), rel) for p, rel, _ in allcopies]
    total_go = sum(h["size"] for h in todo) / 1e9
    print(f"To decrypt: {len(todo)} ({total_go:.1f} GB) | already done: {deja} | "
          f"other files (copied as is): {len(copies)} | unreadable: {len(erreurs)}")
    print(f"À déchiffrer : {len(todo)} ({total_go:.1f} Go) | déjà faits : {deja} | "
          f"autres fichiers (copiés tels quels) : {len(copies)} | illisibles : {len(erreurs)}")
    for e in erreurs[:20]:
        print("  !", e)
    if a.test:
        vins = sorted({h["vin"][:3] + "…" + h["vin"][-4:] for h in todo})
        print("Dry run: nothing was sent or written. Vehicle(s):", ", ".join(vins) or "-")
        print("Essai à blanc : rien n'a été envoyé ni écrit. Véhicule(s) :", ", ".join(vins) or "-")
        return
    existing = out_root
    while not os.path.exists(existing):
        existing = os.path.dirname(existing)
    free = shutil.disk_usage(existing).free
    need, _ = space_needed(out_root, todo, allcopies)
    if free < need * 1.05:
        sys.exit(f"{free/1e9:.0f} GB free for {need/1e9:.0f} GB. / {free/1e9:.0f} Go libres pour {need/1e9:.0f} Go.\n"
                 + no_space_message(need))
    if not can_write(existing):
        sys.exit(f"Cannot write to / impossible d'écrire dans : {existing}")

    # 2. token (never printed or written)
    token = os.environ.get("TESLA_TOKEN") or getpass.getpass("Paste your Tesla token (hidden input), then press Enter.\n"
                                                          "Collez votre jeton Tesla (saisie masquée), puis appuyez sur Entrée.\n> ")
    token = token.strip().strip('"').strip()
    for prefix in ("authorization:", "bearer "):  # accept the whole copied header line too
        if token.lower().startswith(prefix):
            token = token[len(prefix):].strip()
    if not token:
        sys.exit("No token. / Pas de jeton.")
    describe_token(token)

    os.makedirs(out_root, mode=0o700, exist_ok=True)
    out_dev = device_of(out_root)
    try:
        for p, dst, rel in copies:
            if not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), mode=0o700, exist_ok=True)
                shutil.copyfile(p, dst)
    except OSError as e:
        sys.exit(f"Cannot write to the output folder / impossible d'écrire dans le dossier de sortie: {e}")

    # 3. fetch keys in batches, decrypt in parallel
    lock = threading.Lock()
    st = {"ok": 0, "ko": 0, "go": 0.0}
    echecs = []
    t0 = time.time()

    def work(h, key):
        tmp = None
        try:
            if device_of(out_root) != out_dev:
                raise OSError("output drive unplugged / disque de sortie débranché")
            d = os.path.dirname(h["dst"])
            os.makedirs(d, mode=0o700, exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".dechiffrage-", dir=d)
            os.close(fd)
            decrypt_file(h["src"], tmp, h, key)
            os.replace(tmp, h["dst"])
            ok, err = True, None
        except Exception as e:  # noqa: BLE001
            ok, err = False, str(e)
        finally:
            try:
                if tmp and os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:  # e.g. the output drive was unplugged
                pass
        with lock:
            if ok:
                st["ok"] += 1
                st["go"] += h["size"] / 1e9
            else:
                st["ko"] += 1
                echecs.append(f"{h['rel']} : {err}")
            done = st["ok"] + st["ko"]
            el = time.time() - t0
            eta = el / max(st["go"], 1e-9) * (total_go - st["go"]) if st["go"] else 0
            bar = "█" * int(30 * done / len(todo)) + "░" * (30 - int(30 * done / len(todo)))
            print(f"\r{bar} {done}/{len(todo)} | {st['go']:.1f}/{total_go:.1f} GB | "
                  f"failed/échecs {st['ko']} | ~{max(eta, 0)/60:.0f} min left/restantes ", end="", flush=True)

    pending = list(todo)
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = []
        try:
            submit_all(ex, futs, pending, token, work, lock, st, echecs, a.workers)
            cf.wait(futs)
        except KeyboardInterrupt:
            stop_cleanly(ex, st)

    mins = (time.time() - t0) / 60
    print(f"\nDone: {st['ok']} decrypted, {st['ko']} failed, {len(copies)} copied, "
          f"in {mins:.0f} min -> {out_root}")
    print(f"Terminé : {st['ok']} déchiffrés, {st['ko']} échecs, {len(copies)} copiés, "
          f"en {mins:.0f} min -> {out_root}")
    if echecs:
        log = os.path.join(out_root, "echecs_dechiffrement.txt")
        try:
            with open(log, "w") as f:
                f.write("\n".join(echecs) + "\n")
        except OSError:  # e.g. the output drive is full or was unplugged
            print("\n".join(echecs[:20]))
            log = "(not saved / non enregistrée)"
        print(f"Failures are listed in {log} (run the same command again to retry).")
        print(f"Liste des échecs : {log} (relancez la même commande pour réessayer).")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:  # Ctrl+C before decryption started (e.g. at the token prompt)
        print("\nStopped, nothing was decrypted. / Arrêté, rien n'a été déchiffré.")
        sys.exit(130)
