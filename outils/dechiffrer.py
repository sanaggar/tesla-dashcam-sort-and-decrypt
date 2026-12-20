#!/usr/bin/env python3
"""Batch-decrypt encrypted Tesla dashcam clips (firmware 2026.20+).

Usage:
    python3 -I dechiffrer.py [drive_dir] [output_dir] [--test] [--workers N]

  drive_dir     the drive's TeslaCam folder, read only and never modified.
                Optional: when omitted, the plugged-in Tesla drive is found
                automatically (Windows drive letters, /Volumes on macOS,
                /media and /run/media on Linux).
  output_dir    where the decrypted copies go, mirroring the drive's layout.
                Optional: defaults to a "TeslaCam_decrypted" folder in the
                user's home folder.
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
    out_root = os.path.abspath(os.path.expanduser(a.sortie or os.path.join("~", "TeslaCam_decrypted")))
    print(f"Tesla drive / clé Tesla : {src_root}")
    print(f"Output / sortie         : {out_root}")
    if out_root == src_root or out_root.startswith(src_root + os.sep):
        sys.exit("The output folder must be outside the drive. / Le dossier de sortie doit être en dehors de la clé.")

    # 1. inventory
    todo, copies, deja, erreurs = [], [], 0, []
    for root, _, files in os.walk(src_root):
        for f in sorted(files):
            p = os.path.join(root, f)
            if not os.path.isfile(p) or os.path.islink(p):
                continue
            rel = os.path.relpath(p, src_root)
            dst = os.path.join(out_root, rel)
            if not f.lower().endswith(".mp4"):
                # event.json, thumb.png, README: small files use an undocumented variant
                # of the format, so they are copied as is (the event time is in the folder name)
                copies.append((p, dst, rel))
                continue
            try:
                h = read_header(p)
            except NotEncrypted:
                copies.append((p, dst, rel))
                continue
            except Exception as e:  # noqa: BLE001
                erreurs.append(f"{rel} : {e}")
                continue
            if os.path.exists(dst):
                deja += 1
                continue
            h.update(src=p, dst=dst, rel=rel)
            todo.append(h)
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
    if free < total_go * 1e9 * 1.05:
        sys.exit(f"Not enough space: {free/1e9:.0f} GB free for {total_go:.0f} GB. / "
                 f"Pas assez de place : {free/1e9:.0f} Go libres pour {total_go:.0f} Go.")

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
    for p, dst, rel in copies:
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), mode=0o700, exist_ok=True)
            shutil.copyfile(p, dst)

    # 3. fetch keys in batches, decrypt in parallel
    lock = threading.Lock()
    st = {"ok": 0, "ko": 0, "go": 0.0}
    echecs = []
    t0 = time.time()

    def work(h, key):
        d = os.path.dirname(h["dst"])
        os.makedirs(d, mode=0o700, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".dechiffrage-", dir=d)
        os.close(fd)
        try:
            decrypt_file(h["src"], tmp, h, key)
            os.replace(tmp, h["dst"])
            ok, err = True, None
        except Exception as e:  # noqa: BLE001
            ok, err = False, str(e)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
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
        with open(log, "w") as f:
            f.write("\n".join(echecs) + "\n")
        print(f"Failures are listed in {log} (run the same command again to retry).")
        print(f"Liste des échecs : {log} (relancez la même commande pour réessayer).")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:  # Ctrl+C before decryption started (e.g. at the token prompt)
        print("\nStopped, nothing was decrypted. / Arrêté, rien n'a été déchiffré.")
        sys.exit(130)
