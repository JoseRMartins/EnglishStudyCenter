"""Smoke test de síntese da etapa 0 (Kokoro ONNX, CPU, offline).

Gera as duas frases de referência de docs/STATUS.md em MP3 para o usuário ouvir:
  - EN, am_michael, com pron {"read": "ɹˈɛd"}
  - PT, pm_alex

Uso:
    .\\.venv\\Scripts\\python.exe -m tools.smoke_audio [--offline] [--out staging/_smoke/etapa0]

--offline bloqueia qualquer conexão de rede dentro do processo (socket.connect
falha) para provar que a síntese não depende da Internet. Isso não substitui o
teste com o Wi-Fi desligado, que só o usuário pode fazer.

Este script é só da etapa 0; o lote definitivo será tools/audio_batch (etapa 2).
"""

from __future__ import annotations

import argparse
import ctypes
import json
import re
import socket
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SAMPLES = [
    {
        "id": "smoke_en_am_michael",
        "lang": "en-US",
        "voice": "am_michael",
        "text": (
            "Last Saturday, I went to the supermarket with my brother. We bought some bread, "
            "cheese and coffee. On the way home, it started to rain, so we stopped at a small "
            "café. I read the news on my phone while he talked to the waiter."
        ),
        "pron": {"read": "ɹˈɛd"},
    },
    {
        "id": "smoke_pt_pm_alex",
        "lang": "pt-BR",
        "voice": "pm_alex",
        "text": (
            "No sábado passado, eu fui ao supermercado com o meu irmão. Agora, diga em inglês: "
            "eu fui ao banco ontem. Muito bem. Agora troque banco por escola e repita a frase inteira."
        ),
        "pron": {},
    },
]

STRESS = str.maketrans("", "", "ˈˌ")


def block_network() -> None:
    def _refuse(*_a, **_k):
        raise OSError("rede bloqueada pelo smoke test (--offline)")

    socket.socket.connect = _refuse  # type: ignore[method-assign]
    socket.socket.connect_ex = _refuse  # type: ignore[method-assign]
    socket.create_connection = _refuse  # type: ignore[assignment]


def peak_rss_mb() -> float:
    """Pico de working set do processo (Windows), em MB."""

    class PMC(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    k32 = ctypes.WinDLL("kernel32")
    psapi = ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return pmc.PeakWorkingSetSize / (1024 * 1024)


def apply_pron(tokenizer, text: str, g2p_lang: str, pron: dict[str, str]) -> tuple[str, int]:
    """Fonemiza o texto e troca a leitura padrão de cada palavra de `pron`.

    Compara sem marcas de acento tônico, porque o espeak-ng pode rebaixar o
    acento dentro da frase. Retorna (fonemas, número de substituições).
    """
    phonemes = tokenizer.phonemize(text, g2p_lang)
    total = 0
    for word, forced in pron.items():
        default = tokenizer.phonemize(word, g2p_lang).translate(STRESS)
        parts = re.split(r"(\s+)", phonemes)
        for i, part in enumerate(parts):
            m = re.fullmatch(r"([^\w]*)(.+?)([.,;:!?…]*)", part)
            if m and m.group(2).translate(STRESS) == default:
                parts[i] = m.group(1) + forced + m.group(3)
                total += 1
        phonemes = "".join(parts)
    return phonemes, total


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default="staging/_smoke/etapa0")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.offline:
        block_network()

    import numpy as np
    import onnxruntime as ort
    import soundfile as sf
    from kokoro_onnx import Kokoro

    cfg = json.loads((ROOT / "config" / "audio.json").read_text(encoding="utf-8"))
    eng, rt_cfg, enc = cfg["engine"], cfg["runtime"], cfg["encoding"]
    ffmpeg = ROOT / cfg["ffmpeg"]["ffmpeg"]
    ffprobe = ROOT / cfg["ffmpeg"]["ffprobe"]
    out_dir = (ROOT / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    so = ort.SessionOptions()
    so.intra_op_num_threads = rt_cfg["intra_op_threads"]
    so.inter_op_num_threads = rt_cfg["inter_op_threads"]
    sess = ort.InferenceSession(
        str(ROOT / eng["model"]["file"]), sess_options=so, providers=rt_cfg["providers"]
    )
    kokoro = Kokoro.from_session(sess, str(ROOT / eng["voices"]["file"]))
    load_s = time.perf_counter() - t0
    print(f"modelo carregado em {load_s:.1f} s; providers={sess.get_providers()}; offline={args.offline}")

    results = []
    for s in SAMPLES:
        g2p = cfg["languages"][s["lang"]]["g2p"]
        if s["voice"] not in cfg["languages"][s["lang"]]["voices"]:
            raise SystemExit(f"voz não aprovada: {s['voice']}")
        if s["pron"]:
            phon, n = apply_pron(kokoro.tokenizer, s["text"], g2p, s["pron"])
            if n == 0:
                raise SystemExit(f"{s['id']}: pron não encontrou a palavra no texto")
            src, is_ph = phon, True
        else:
            phon, n = kokoro.tokenizer.phonemize(s["text"], g2p), 0
            src, is_ph = s["text"], False

        t1 = time.perf_counter()
        samples, sr = kokoro.create(src, voice=s["voice"], speed=cfg["speed"], lang=g2p, is_phonemes=is_ph)
        synth_s = time.perf_counter() - t1
        samples = np.asarray(samples, dtype=np.float32)
        audio_s = len(samples) / sr

        wav = out_dir / f"{s['id']}.wav"
        mp3 = out_dir / f"{s['id']}.mp3"
        tmp = out_dir / f"{s['id']}.tmp.mp3"
        sf.write(wav, samples, sr)
        cmd = [
            str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav),
            "-af", f"loudnorm={enc['loudnorm']}",
            "-ac", str(enc["channels"]), "-ar", str(enc["sample_rate"]),
            "-c:a", enc["codec"], "-b:a", enc["bitrate"], "-f", "mp3", str(tmp),
        ]
        subprocess.run(cmd, check=True)
        tmp.replace(mp3)
        wav.unlink()
        probe = json.loads(subprocess.run(
            [str(ffprobe), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(mp3)],
            capture_output=True, text=True, check=True,
        ).stdout)
        st = probe["streams"][0]
        dur = float(probe["format"]["duration"])
        ms_per_char = dur * 1000 / len(s["text"])
        res = {
            "id": s["id"], "voice": s["voice"], "lang": s["lang"], "file": mp3.relative_to(ROOT).as_posix(),
            "pron_replacements": n, "phonemes": phon,
            "synth_seconds": round(synth_s, 2), "audio_seconds": round(audio_s, 2),
            "rtf": round(synth_s / audio_s, 3),
            "mp3": {"codec": st["codec_name"], "sample_rate": int(st["sample_rate"]), "channels": st["channels"],
                    "bit_rate": int(probe["format"].get("bit_rate", 0)), "duration_s": round(dur, 2)},
            "ms_per_char": round(ms_per_char, 1),
            "suspect": not (35 <= ms_per_char <= 110),
        }
        results.append(res)
        print(f"{s['id']}: síntese {synth_s:.1f} s para {audio_s:.1f} s de áudio (RTF {res['rtf']}), "
              f"{ms_per_char:.0f} ms/caractere, pron trocas={n}")
        print(f"   fonemas: {phon}")

    report = {
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "offline_guard": args.offline,
        "model_load_seconds": round(load_s, 2),
        "peak_working_set_mb": round(peak_rss_mb(), 1),
        "threads": {"intra_op": rt_cfg["intra_op_threads"], "inter_op": rt_cfg["inter_op_threads"]},
        "results": results,
    }
    (out_dir / "smoke_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"pico de RAM do processo: {report['peak_working_set_mb']} MB")
    print(f"relatório: {(out_dir / 'smoke_report.json').relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
