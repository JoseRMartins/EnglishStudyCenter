# STATUS

## Etapa atual
Etapa 0 (ambiente) **concluída** em 02/12/2026: testes automáticos passaram e o usuário aprovou por escuta os MP3 do smoke test (am_michael com `pron` e pm_alex). Próximo passo: etapa 1 (núcleo), somente a pedido do usuário.

## Etapa 0 — Ambiente (02/12/2026)

### Ferramentas encontradas no PC
| Item | Antes | Ação |
|---|---|---|
| Python 3.12 | ausente (sem `py`; `python` era o atalho da Microsoft Store; havia um Python 3.14 em `C:\Python314`, fora do PATH, não usado) | Python 3.12.10 x64, pacote oficial NuGet `python` da PSF, extraído em `.tools/python312/` (sem admin, sem PATH, sem registro) |
| FFmpeg/ffprobe | ausentes | FFmpeg 9.1 essentials (gyan.dev, GPLv3) em `.tools/ffmpeg/bin/` (ffplay removido) |
| git | 2.56.1 | nada |
| winget | 1.29 | não usado |
| Hardware | Intel i5-8265U, 7,89 GB RAM, AMD64, 318 GB livres | — |

Nada foi instalado fora da pasta do projeto; PATH e política de execução intactos.

### Downloads e integridade
| Arquivo | Origem | Verificação |
|---|---|---|
| `python.3.12.10.nupkg` | `https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg` | SHA-512 igual ao `packageHash` do catálogo NuGet (autor: Python Software Foundation) |
| `ffmpeg-9.1-essentials_build.zip` | `https://www.gyan.dev/ffmpeg/builds/packages/` | SHA-256 `b9bbbb3a…d658fd` igual ao `.sha256` publicado |
| `kokoro-v1.0.onnx` (FP32) | release `model-files-v1.0` de thewh1teagle/kokoro-onnx | tamanho 325532387 igual ao release; SHA-256 `7d5df8ec…36a6c5` registrado em `config/audio.json` (o GitHub não publica digest desse asset) |
| `voices-v1.0.bin` | idem | tamanho 28214398 igual; SHA-256 `bca610b8…1fbf7d` registrado |

Licenças: Kokoro-82M Apache-2.0; kokoro-onnx MIT; FFmpeg build GPLv3 (`.tools/ffmpeg/LICENSE`).

### Pacotes (venv `.venv`, Python 3.12.10, pip 26.3)
Resolução conferida com `pip install --dry-run --report` antes de instalar. Fixados em `requirements.txt` (Flask 3.1.3, jsonschema 4.26.0, fsrs 6.3.4 + deps), `requirements-audio.txt` (kokoro-onnx 0.6.1, onnxruntime 1.32.0 CPU, soundfile 0.14.0, numpy 2.5.5, phonemizer 3.6.0, espeakng-loader 0.2.4 + deps) e `requirements-dev.txt` (pytest 9.2.0). Sem torch, onnxruntime-gpu/directml, CUDA, misaki ou spaCy. O onnxruntime CPU lista também `AzureExecutionProvider`; o código força `CPUExecutionProvider`.

### Arquivos criados
`.gitignore`, `requirements*.txt`, `config/audio.json` (presets, vozes aprovadas, hashes, encoding, caminhos do FFmpeg), `tools/__init__.py`, `tools/doctor.py`, `tools/smoke_audio.py` (só etapa 0; o lote definitivo é a etapa 2), `tests/test_environment.py`. Fora do Git: `.tools/`, `.venv/`, `models/kokoro/`, `staging/_smoke/etapa0/`.

### Comandos e resultados
| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.doctor --hash` | 0 falhas, 0 avisos |
| `.\.venv\Scripts\python.exe -m pip check` | No broken requirements found |
| `.\.venv\Scripts\python.exe -m pytest -q` | 9 passed (Python/venv, doctor, pacotes proibidos, smoke web Flask real em 127.0.0.1, SQLite FK/user_version, vozes do config, `read` padrão /ɹˈiːd/, `pron` → /ɹˈɛd/ sem tocar `bread`, G2P pt-br) |
| `.\.venv\Scripts\python.exe -m tools.smoke_audio --offline` | 2 MP3 gerados; rede bloqueada dentro do processo |

### Smoke test de áudio (medido, sem promessa de velocidade)
CPU, sessão única, intra-op 2 / inter-op 1, velocidade 1.0, MP3 mono 24 kHz 64 kbps com loudnorm I=-16.
| Clipe | Voz | Síntese | Áudio | RTF | ms/caractere |
|---|---|---|---|---|---|
| `staging/_smoke/etapa0/smoke_en_am_michael.mp3` | am_michael, `pron read=ɹˈɛd` (1 troca) | 22,0 s | 14,5 s | 1,51 | 65 |
| `staging/_smoke/etapa0/smoke_pt_pm_alex.mp3` | pm_alex | 15,8 s | 9,9 s | 1,59 | 58 |

Carga do modelo 2,5 s; pico de working set do processo 750 MB. Relatório completo com fonemas: `staging/_smoke/etapa0/smoke_report.json`.

### Pendências da etapa 0
1. ~~Usuário: ouvir os dois MP3 e confirmar que o som bate com o teste aprovado.~~ Aprovado pelo usuário em 02/12/2026.
2. **Usuário (opcional, recomendado em AUDIO.md, não bloqueia a etapa 1):** repetir `.\.venv\Scripts\python.exe -m tools.smoke_audio --offline` com o Wi-Fi desligado. O Claude só conseguiu bloquear a rede dentro do processo Python.

### Como recriar o ambiente
Baixar os três itens da tabela de downloads, conferir hashes, extrair `tools/` do nupkg para `.tools/python312/` e `bin/` do FFmpeg para `.tools/ffmpeg/bin/`, colocar os pesos em `models/kokoro/`, depois:
```powershell
.\.tools\python312\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-audio.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m tools.doctor --hash
```
O `.venv` depende de `.tools/python312/`; não apagar essa pasta.

## Decisões tomadas antes da etapa 0 (02/12/2026)

| Tema | Decisão | Origem |
|---|---|---|
| Motor de voz | Kokoro-82M via `kokoro-onnx`, FP32 (`kokoro-v1.0.onnx` + `voices-v1.0.bin`, release `model-files-v1.0`) | Usuário comparou Kokoro, Piper e edge-tts por escuta; Kokoro venceu |
| G2P | Embutido do kokoro-onnx (espeak-ng), `en-us` e `pt-br`; sem misaki/spaCy | Teste do Claude |
| Vozes EN | `am_michael`, `am_fenrir`, `am_puck`, `am_echo`, `am_liam`, `am_eric`, `am_onyx`, `am_santa` | Aprovadas pelo usuário; `am_adam` reprovada |
| Voz PT | `pm_alex`; reserva `pm_santa` | Usuário aceita qualquer voz masculina PT |
| Narrador padrão | `en_teacher` = `am_michael`, `pt_teacher` = `pm_alex` | Proposta do Claude |
| Áudios da Wizard | Proibidos, mesmo com frases iguais | Usuário |
| Interface | 1 plataforma, 4 partes | Usuário |
| PC alvo | Windows 11, ~8 GB RAM, sem GPU | Usuário |
| Desenvolvimento | Aba Code do Claude Desktop, local | Usuário |
| Anki | Uso só no PC; importação do histórico na última etapa | Usuário |
| Agendamento de cartões | FSRS (`fsrs`) | Proposta do Claude, revisável |
| Uso | Só no PC; sem celular, sem exportação de aula em MP3 único | Usuário |

## Achados do teste de síntese

- `read` no passado sai como presente (/ɹˈiːd/) no espeak-ng. Correção comprovada com `pron: {"read": "ɹˈɛd"}` + `is_phonemes=True`. `live` e `record` saíram corretos pelo contexto.
- Frases de referência para o smoke test da etapa 0:
  - EN (`am_michael`): "Last Saturday, I went to the supermarket with my brother. We bought some bread, cheese and coffee. On the way home, it started to rain, so we stopped at a small café. I read the news on my phone while he talked to the waiter." (com `pron` para `read`)
  - PT (`pm_alex`): "No sábado passado, eu fui ao supermercado com o meu irmão. Agora, diga em inglês: eu fui ao banco ontem. Muito bem. Agora troque banco por escola e repita a frase inteira."


## Pendências do usuário
- Nenhuma. Fontes copiadas pelo Claude em 02/12/2026 a partir de `C:\Users\joser\OneDrive\40 Estudos\42 Idiomas\Inglês`, sem MP3/ZIP da Wizard, sem `.gdoc`, sem o prompt do parceiro de prática e, da pasta "Inglês — Gramática Prática", só a grade. Novas lições ou CSV entram copiando para a mesma estrutura.
