import os
import sys

# Privasi & Mode Offline: matikan telemetri & token implisit Hugging Face SEBELUM import faster_whisper
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
os.environ["DO_NOT_TRACK"] = "1"

import ctypes
import re
import time
import threading
import winsound
from urllib.parse import urlparse
import numpy as np
import sounddevice as sd
import pyperclip
import requests
from pynput import keyboard

# ==========================================
# KONFIGURASI (UBAH SESUAI KEBUTUHAN)
# ==========================================
HOTKEY = keyboard.Key.ctrl_r          # Tahan tombol ini untuk bicara (bisa ganti Key.f9, Key.alt_r, dll)
WHISPER_MODEL = "large-v3-turbo"      # Nama model cache lokal ATAU folder lokal (mis. "models/large-v3-turbo")
OFFLINE_MODE = True                   # True = 100% offline (nol akses internet, hanya lokal/cache & localhost)
LANGUAGE = "id"                       # "id" tetap bisa nangkep istilah Inggris yang nyempil
SAMPLE_RATE = 16000

# Pengaturan LM Studio
USE_LM_STUDIO = True
LM_STUDIO_URL = "http://localhost:1234/v1/chat/completions"
LM_STUDIO_MODEL = "local-model"       # Otomatis pakai model yang sedang aktif di LM Studio

# Petunjuk gaya bicara biar Whisper lebih akurat sejak awal
INITIAL_PROMPT = (
    "Transkrip percakapan santai bahasa Indonesia campur istilah Inggris. "
    "Gunakan ejaan yang wajar dan benar."
)

# Prompt khusus koreksi cadel & salah dengar tanpa ubah gaya bicara
SYSTEM_PROMPT = """Kamu adalah asisten koreksi transkrip suara (speech-to-text) bahasa Indonesia (terkadang campur Inggris).
Tugasmu HANYA memperbaiki hasil transkrip mentah sebelum ditempel ke layar:
1. Perbaiki kata yang salah tangkap akibat pelafalan cadel atau tidak jelas (terutama tertukarnya huruf R/L, S/C/Z, atau konsonan yang mirip) berdasarkan konteks kalimat yang paling masuk akal.
2. Perbaiki tanda baca dan kapitalisasi seperlunya agar enak dibaca.
3. JANGAN mengubah gaya bahasa (kalau santai/gaul, biarkan santai), JANGAN meringkas, JANGAN menambahkan penjelasan, dan JANGAN menjawab isi kalimatnya.
4. Keluarkan HANYA teks hasil koreksi final tanpa tanda kutip pembungkus."""

ENABLE_BEEP = True                    # Bunyi tipis tanda mulai & selesai rekam
# ==========================================


_DLL_DIR_HANDLES = []
_HTTP_LOCAL = threading.local()
_VK_V = keyboard.KeyCode.from_vk(0x56)
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_LOOPBACK_HOSTS = frozenset(("127.0.0.1", "localhost", "::1"))

if OFFLINE_MODE:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"


def is_loopback_url(url: str) -> bool:
    """True hanya jika URL memakai http/https menuju loopback lokal (127.0.0.1 / localhost / ::1)."""
    try:
        parsed = urlparse(str(url or "").strip())
        host = (parsed.hostname or "").strip().lower()
        return parsed.scheme in ("http", "https") and host in _LOOPBACK_HOSTS
    except Exception:
        return False


def _get_http_session():
    sess = getattr(_HTTP_LOCAL, "session", None)
    if sess is None:
        sess = requests.Session()
        sess.trust_env = False  # bypass proxy sistem untuk localhost
        orig_request = sess.request

        def _guarded_request(method, url, *args, **kwargs):
            if OFFLINE_MODE and not is_loopback_url(url):
                raise ConnectionError(f"Mode 100% Offline aktif: koneksi keluar ke '{url}' diblokir.")
            if OFFLINE_MODE and "allow_redirects" not in kwargs:
                kwargs["allow_redirects"] = False
            return orig_request(method, url, *args, **kwargs)

        sess.request = _guarded_request
        _HTTP_LOCAL.session = sess
    return sess


def register_nvidia_dlls():
    """Otomatis daftarkan DLL CUDA dari pip supaya faster-whisper jalan di GPU Windows."""
    if sys.platform != "win32":
        return
    seen = set()
    for site_dir in sys.path:
        nvidia_base = os.path.join(site_dir, "nvidia")
        if os.path.isdir(nvidia_base):
            for sub in ("cublas", "cudnn"):
                bin_path = os.path.join(nvidia_base, sub, "bin")
                norm = os.path.normcase(os.path.abspath(bin_path))
                if norm in seen or not os.path.isdir(bin_path):
                    continue
                seen.add(norm)
                os.environ["PATH"] = bin_path + os.pathsep + os.environ.get("PATH", "")
                if hasattr(os, "add_dll_directory"):
                    try:
                        _DLL_DIR_HANDLES.append(os.add_dll_directory(bin_path))
                    except Exception:
                        pass


register_nvidia_dlls()
from faster_whisper import WhisperModel


def resolve_model_ref(model_name: str = None):
    """Prioritaskan folder model lokal: <dir>/models/<name>, <dir>/<name>, path absolut, lalu cache HF lokal."""
    name = str(model_name if model_name is not None else WHISPER_MODEL or "").strip() or "large-v3-turbo"
    cands = []
    if not os.path.isabs(name):
        cands.append(os.path.join(_SCRIPT_DIR, "models", name))
        cands.append(os.path.join(_SCRIPT_DIR, name))
    cands.append(name)
    for p in cands:
        if os.path.isdir(p):
            return p, True
    return name, False


def load_whisper():
    if OFFLINE_MODE:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    ref, is_local_dir = resolve_model_ref(WHISPER_MODEL)
    local_only = True if OFFLINE_MODE else is_local_dir
    print(f"[INIT] Memuat Whisper '{ref}' (offline={OFFLINE_MODE}, local_files_only={local_only})...")
    try:
        model = WhisperModel(ref, device="cuda", compute_type="float16", local_files_only=local_only)
        print("[INIT] Whisper aktif di GPU (CUDA).")
        return model
    except Exception as e:
        print(f"[WARN] GPU gagal dimuat ({e}), beralih ke CPU...")
        try:
            model = WhisperModel(ref, device="cpu", compute_type="int8", local_files_only=local_only)
            print("[INIT] Whisper aktif di CPU.")
            return model
        except Exception as e2:
            if OFFLINE_MODE:
                print(
                    f"[ERROR] Mode 100% Offline aktif: model '{WHISPER_MODEL}' tidak ditemukan di lokal/cache.\n"
                    f"        Salin folder model ke 'models/{WHISPER_MODEL}', arahkan WHISPER_MODEL ke folder lokal,\n"
                    "        atau ubah OFFLINE_MODE = False sementara khusus untuk download pertama kali."
                )
            raise e2


def beep(freq, duration_ms):
    if ENABLE_BEEP:
        try:
            winsound.Beep(freq, duration_ms)
        except Exception:
            pass


def polish_with_lm_studio(raw_text: str) -> str:
    if not USE_LM_STUDIO or not raw_text:
        return raw_text

    payload = {
        "model": LM_STUDIO_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": raw_text},
        ],
        "temperature": 0.1,
        "max_tokens": 512,
    }

    try:
        resp = _get_http_session().post(LM_STUDIO_URL, json=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            return raw_text
        content = (choices[0].get("message") or {}).get("content") or ""
        cleaned = content.strip()

        # Bersihkan tag <think> kalau kebetulan pakai model reasoning
        cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL).strip()

        # Hapus tanda kutip luar kalau LLM tidak sengaja membungkus teks
        if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
            cleaned = cleaned[1:-1].strip()

        return cleaned or raw_text
    except requests.exceptions.ConnectionError:
        print("[WARN] Server LM Studio belum nyala di localhost:1234. Pakai teks mentah Whisper.")
        return raw_text
    except Exception as e:
        print(f"[WARN] LM Studio error ({e}). Pakai teks mentah Whisper.")
        return raw_text


def _win32_private_clip_copy(text: str) -> bool:
    """Salin teks ke clipboard Windows + 3 flag privasi resmi (blokir Clipboard History Win+V & Cloud Sync)."""
    if os.name != "nt":
        return False
    try:
        from ctypes import wintypes

        u32 = ctypes.WinDLL("user32", use_last_error=True)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        u32.OpenClipboard.argtypes = [wintypes.HWND]; u32.OpenClipboard.restype = wintypes.BOOL
        u32.CloseClipboard.argtypes = []; u32.CloseClipboard.restype = wintypes.BOOL
        u32.EmptyClipboard.argtypes = []; u32.EmptyClipboard.restype = wintypes.BOOL
        u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]; u32.SetClipboardData.restype = wintypes.HANDLE
        u32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]; u32.RegisterClipboardFormatW.restype = wintypes.UINT
        k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]; k32.GlobalAlloc.restype = wintypes.HGLOBAL
        k32.GlobalLock.argtypes = [wintypes.HGLOBAL]; k32.GlobalLock.restype = wintypes.LPVOID
        k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]; k32.GlobalUnlock.restype = wintypes.BOOL
        k32.GlobalFree.argtypes = [wintypes.HGLOBAL]; k32.GlobalFree.restype = wintypes.HGLOBAL

        def _set_bytes(fmt, raw):
            hmem = k32.GlobalAlloc(0x0042, len(raw))
            if not hmem:
                return False
            ptr = k32.GlobalLock(hmem)
            if not ptr:
                k32.GlobalFree(hmem)
                return False
            try:
                ctypes.memmove(ptr, raw, len(raw))
            finally:
                k32.GlobalUnlock(hmem)
            if not u32.SetClipboardData(fmt, hmem):
                k32.GlobalFree(hmem)
                return False
            return True

        if not u32.OpenClipboard(None):
            return False
        try:
            if not u32.EmptyClipboard():
                return False
            raw_text = (("" if text is None else str(text)) + "\x00").encode("utf-16-le")
            if not _set_bytes(13, raw_text):  # CF_UNICODETEXT
                return False
            for name, payload in (
                ("ExcludeClipboardContentFromMonitorProcessing", b"\x01\x00\x00\x00"),
                ("CanIncludeInClipboardHistory", b"\x00\x00\x00\x00"),
                ("CanUploadClipboardDataToCloud", b"\x00\x00\x00\x00"),
            ):
                fid = int(u32.RegisterClipboardFormatW(name) or 0)
                if fid:
                    _set_bytes(fid, payload)
            return True
        finally:
            u32.CloseClipboard()
    except Exception:
        return False


def _clip_copy(text: str):
    for i in range(3):
        if _win32_private_clip_copy(text):
            return
        if i < 2:
            time.sleep(0.05)
    pyperclip.copy(text)


def paste_to_cursor(text: str):
    old_clip = None
    try:
        old_clip = pyperclip.paste()
    except Exception:
        pass
    _clip_copy(text)
    time.sleep(0.05)
    kb = keyboard.Controller()
    with kb.pressed(keyboard.Key.ctrl):
        kb.press(_VK_V)
        kb.release(_VK_V)
    if old_clip is not None:
        time.sleep(0.4)
        try:
            _clip_copy(old_clip)
        except Exception:
            pass


class VoiceDictationApp:
    def __init__(self, model):
        self.model = model
        self.is_recording = False
        self.is_processing = False
        self.audio_frames = []
        self.stream = None
        self.lock = threading.Lock()

    def _audio_callback(self, indata, frames, time_info, status):
        if self.is_recording:
            self.audio_frames.append(indata.copy())

    def start_recording(self):
        with self.lock:
            if self.is_recording or self.is_processing:
                return
            self.audio_frames = []
            st = None
            try:
                st = sd.InputStream(
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                    callback=self._audio_callback,
                )
                self.is_recording = True
                st.start()
                self.stream = st
            except Exception as e:
                self.is_recording = False
                self.stream = None
                if st is not None:
                    try:
                        st.close()
                    except Exception:
                        pass
                print(f"[ERROR] Gagal membuka mikrofon: {e}")
                return

        print("\n[REKAM] Silakan bicara...")
        beep(850, 70)

    def stop_and_process(self):
        with self.lock:
            if not self.is_recording:
                return
            self.is_recording = False
            self.is_processing = True
            stream, self.stream = self.stream, None

        try:
            if stream:
                try:
                    stream.stop()
                finally:
                    stream.close()
            beep(550, 70)
            frames_copy = list(self.audio_frames)
            threading.Thread(target=self._process_audio, args=(frames_copy,), daemon=True).start()
        except Exception as e:
            print(f"[ERROR] Gagal menghentikan rekaman: {e}")
            with self.lock:
                self.is_processing = False

    def _process_audio(self, frames):
        try:
            if not frames:
                return

            audio_np = np.concatenate(frames, axis=0).flatten()
            duration = len(audio_np) / SAMPLE_RATE

            # Abaikan kalau cuma kepencet sebentar (< 0.3 detik)
            if duration < 0.3:
                print("[SKIP] Terlalu singkat.")
                return

            t0 = time.time()
            segments, _ = self.model.transcribe(
                audio_np,
                language=LANGUAGE,
                beam_size=5,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=400),
                initial_prompt=INITIAL_PROMPT,
            )
            raw_text = " ".join(seg.text.strip() for seg in segments).strip()

            if not raw_text:
                print("[SKIP] Tidak ada suara terdeteksi.")
                return

            print(f"[WHISPER]   ({time.time() - t0:.2f}s): {raw_text}")

            t1 = time.time()
            final_text = polish_with_lm_studio(raw_text)
            if USE_LM_STUDIO:
                print(f"[LM STUDIO] ({time.time() - t1:.2f}s): {final_text}")

            paste_to_cursor(final_text)
            beep(1100, 60)
            print("[OK] Teks ditempel ke layar.")
        except Exception as e:
            print(f"[ERROR] Gagal memproses: {e}")
        finally:
            with self.lock:
                self.is_processing = False

    def on_press(self, key):
        if key == HOTKEY:
            self.start_recording()

    def on_release(self, key):
        if key == HOTKEY:
            self.stop_and_process()


if __name__ == "__main__":
    whisper_model = load_whisper()
    app = VoiceDictationApp(whisper_model)

    print("\n==================================================")
    print("SIAP! Tahan [CTRL KANAN] sambil ngomong, lalu lepas.")
    print("Tekan Ctrl+C di jendela ini untuk keluar.")
    print("==================================================")

    with keyboard.Listener(on_press=app.on_press, on_release=app.on_release) as listener:
        listener.join()