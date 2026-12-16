#!/usr/bin/env python3
"""
Converte arquivos .mkv do Cine Guto para .mp4 (vídeo copiado sem perda + áudio Português AAC estéreo).
Apaga o .mkv original após conversão bem-sucedida e remove .url / LEIA-ME.txt.
"""

import json
import os
import subprocess
import sys

MEDIA_ROOT = os.environ.get("CINE_ROOT", "/srv/arquivos/pendrive")


def pick_portuguese_audio_index(mkv_path: str) -> int:
    """Retorna o índice absoluto do stream de áudio em Português (ou melhor fallback)."""
    res = subprocess.run(
        [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_streams",
            "-select_streams", "a",
            mkv_path,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return 1
    try:
        streams = json.loads(res.stdout).get("streams", [])
    except Exception:
        return 1

    if not streams:
        return 1

    # 1. Procura explicitamente por português na tag language ou title
    for s in streams:
        tags = {k.lower(): str(v).lower() for k, v in (s.get("tags") or {}).items()}
        lang = tags.get("language", "")
        title = tags.get("title", "")
        if lang in ("por", "pt", "pt-br", "pob") or any(
            w in title for w in ("portug", "dublad", "brasil", "pt-br", "ptbr")
        ):
            return int(s["index"])

    # 2. Se houver 2+ faixas e a primeira for inglês, escolhe a segunda
    if len(streams) >= 2:
        t0 = {k.lower(): str(v).lower() for k, v in (streams[0].get("tags") or {}).items()}
        if t0.get("language", "") in ("eng", "en"):
            return int(streams[1]["index"])

    return int(streams[0]["index"])


def convert_file(mkv_path: str) -> bool:
    base = os.path.splitext(mkv_path)[0]
    mp4_path = base + ".mp4"
    tmp_dir = "/srv/arquivos/cartao" if os.path.ismount("/srv/arquivos/cartao") else os.path.dirname(mkv_path)
    tmp_path = os.path.join(tmp_dir, ".cine_conv_tmp.mp4")

    audio_idx = pick_portuguese_audio_index(mkv_path)
    print(f"[CONV] {os.path.basename(mkv_path)} (áudio stream #{audio_idx})", flush=True)

    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-i", mkv_path,
        "-map", "0:v:0",
        "-map", f"0:{audio_idx}",
        "-c:v", "copy",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        tmp_path,
    ]
    res = subprocess.run(cmd, check=False)
    if res.returncode == 0 and os.path.isfile(tmp_path) and os.path.getsize(tmp_path) > 1_000_000:
        os.remove(mkv_path)
        import shutil
        shutil.move(tmp_path, mp4_path)
        print(f"[OK]   {os.path.basename(mp4_path)}", flush=True)
        return True
    else:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        print(f"[ERRO] Falha ao converter {mkv_path}", flush=True)
        return False


def main():
    mkvs = []
    for root, _, files in os.walk(MEDIA_ROOT):
        for f in sorted(files):
            full = os.path.join(root, f)
            low = f.lower()
            if low.endswith(".url") or low == "leia-me.txt":
                try:
                    os.remove(full)
                except OSError:
                    pass
            elif low.endswith(".mkv"):
                mkvs.append(full)

    if not mkvs:
        print("Nenhum .mkv encontrado para converter.")
        return

    print(f"Encontrados {len(mkvs)} arquivo(s) .mkv para converter...", flush=True)
    ok = 0
    for m in mkvs:
        if convert_file(m):
            ok += 1
    print(f"Concluído: {ok}/{len(mkvs)} convertidos para MP4 (áudio PT-BR AAC).", flush=True)


if __name__ == "__main__":
    main()
