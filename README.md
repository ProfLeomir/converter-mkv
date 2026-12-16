# Converter MKV → MP4 (PT-BR)

Script Python que converte arquivos `.mkv` para `.mp4` mantendo o vídeo original sem perda (`-c:v copy`), selecionando automaticamente a faixa de áudio em Português e convertendo-a para AAC estéreo compatível com navegadores e TV Box.

## Requisitos
- Python 3 + `ffmpeg` / `ffprobe`

## Como usar
```bash
CINE_ROOT=/caminho/para/seus/filmes python3 converter_mkv.py
```
