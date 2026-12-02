# Áudio compartilhado — Kokoro ONNX offline

## Estado em 02/12/2026

Teste feito pelo Claude fora do Windows do usuário, com `kokoro-onnx` + `kokoro-v1.0.onnx` (≈325 MB) + `voices-v1.0.bin`, release `model-files-v1.0` do repositório thewh1teagle/kokoro-onnx. O usuário comparou Kokoro, Piper e edge-tts e escolheu o Kokoro. Também aprovou as vozes abaixo, todas masculinas.

| Idioma | Vozes aprovadas |
|---|---|
| Inglês americano (`en-us`) | `am_michael`, `am_fenrir`, `am_puck`, `am_echo`, `am_liam`, `am_eric`, `am_onyx`, `am_santa` |
| Português BR (`pt-br`) | `pm_alex` (reserva `pm_santa`) |

`am_adam` foi reprovada. Vozes femininas e de outros sotaques não entram sem autorização.

## Instalação no PC alvo

- Verificar `py -3.12 --version`, `ffmpeg -version`, `ffprobe -version` e `git --version` (opcional). Faltando algo, usar instalador oficial ou winget, com permissão. Criar `py -3.12 -m venv .venv` e usar `.\.venv\Scripts\python.exe -m pip`.
- Web: Flask, jsonschema, fsrs. Dev: pytest. Áudio: `kokoro-onnx`, `onnxruntime` (CPU) e `soundfile`. Conferir a resolução com `pip install --dry-run --report`, impedir torch, onnxruntime-gpu e CUDA, fixar versões após smoke test e `pip check`.
- Baixar uma vez `kokoro-v1.0.onnx` e `voices-v1.0.bin` para `models/kokoro/`, registrando URL, SHA-256, licença e versão do pacote. Variante INT8 só se RAM ou tempo inviabilizarem o FP32, e só depois de nova escuta do usuário.
- G2P: usar o caminho embutido, `Kokoro.create(text, voice=..., speed=..., lang="en-us" | "pt-br")`, que traz espeak-ng empacotado. Não instalar misaki, misaki-fork nem spaCy (puxam dependências pesadas e não foram necessários no teste).
- Uma sessão ONNX, um processo, sem paralelismo por frase; limitar threads (intra-op 2, inter-op 1) se a versão permitir. Medir tempo e RAM em vez de pressupor.
- Smoke test da etapa 0: gerar `am_michael` e `pm_alex` com as frases de `docs/STATUS.md`, repetir desconectado da internet e pedir ao usuário que confirme que o som bate com o teste aprovado.

## Configuração

`config/audio.json` mapeia presets para vozes reais, com locale, velocidade, versão do modelo e paths locais. Nenhum segredo ou URL de API.

| Valor de `voice` no JSON | Resolve para |
|---|---|
| `en_teacher` | `am_michael` (narrador padrão das aulas) |
| `pt_teacher` | `pm_alex` |
| `en_any` | uma das 8 vozes EN, escolhida por SHA-256 do texto módulo 8: mesma frase, mesma voz, em qualquer módulo |
| `en_mix` | frases em inglês **sequenciais** (modelos, respostas, diálogos, imersão): as 8 vozes em blocos de tamanho irregular, de 1 a 7 frases seguidas com a mesma voz, sem padrão previsível e sem repetir a voz do bloco anterior. Semente fixa = ID do pacote, para o resultado ser determinístico e o cache não mudar a cada build. Origem: prompt de imersão do usuário (o cérebro não deve conseguir prever a troca de voz). |
| nome direto (`am_fenrir` etc.) | a própria voz; usar em diálogos para separar personagens |

Instruções e cues usam o narrador fixo (`en_teacher`, `pt_teacher`). `en_any` fica para itens soltos sem ordem fixa (cartões embaralhados).

Velocidade de síntese 1.0. Alterar voz, preset ou `pron` invalida o cache daquela fala.

## Pronúncia forçada (`pron`)

O espeak-ng decide a pronúncia sem olhar o contexto da frase. Testes de 02/12/2026:

| Frase | Fonemas gerados | Resultado |
|---|---|---|
| I read the news … yesterday. | ɹˈiːd | ❌ passado lido como presente |
| I live in Brazil. / We watched it live. | lˈɪv / lˈaɪv | ✅ |
| She will record a song. / I broke the record. | ɹᵻkˈɔːɹd / ɹˈɛkɚd | ✅ |

Por isso cada item de `audio` aceita `pron`: objeto palavra → fonemas, por exemplo `{"read": "ɹˈɛd"}`. O `audio_batch` fonemiza o texto com o G2P embutido, troca as ocorrências daquela palavra (palavra inteira, sem diferenciar maiúsculas) pelos fonemas dados e sintetiza com `is_phonemes=True`. `text` continua limpo para exibição.

`config/heteronyms.json` lista palavras de risco (read, lead, live, record, wind, tear, close, use, present, object, wound, bow, minute, content, desert, permit, project, refuse, row, sow). O validador avisa quando uma delas aparece sem `pron`; o Claude decide pelo contexto se o padrão serve.

## Pronúncia figurada

O IPA do espeak-ng (`ɹᵻmˈɛmbɚ`) não serve para estudo. Onde a pronúncia for exibida, usa-se a **pronúncia figurada**, padrão próprio para quem lê inglês com olhos de brasileiro, gerado por `tools/respell.py` a partir dos mesmos fonemas usados na síntese (inclusive `pron`). Só fala em inglês recebe; fala em português não mostra fonemas. É aproximação de leitura: o áudio é a referência.

- Palavras de 2+ sílabas: sílabas com hífen e tônica em MAIÚSCULAS (`ri-MÉM-bâr`, `BIÚ-ri-fal`). Monossílabos sem marca (`rrí`, `laik`).
- Encontros com s no meio da palavra se dividem (`MÂS-téch`); `ng` nunca abre sílaba (`SING-âr`).

| Som (IPA) | Escreve | Exemplo |
|---|---|---|
| iː / ɪ, i, ᵻ | í / i | sheep `chíp`, ship `chip` |
| uː / ʊ | ú / u | food `fúd`, look `luk` |
| ɛ, æ | é | bed `béd`, bad `béd` |
| ʌ | â | but `bât` |
| ə, ɐ (fraca) | a | a `a`, the `dha` |
| ɑ, ɑː / ɔ, ɔː | á / ó | dark `dárk`, tall `tól` |
| ɜː, ɚ | âr | her `rrâr`, father `FÁ-dhâr` |
| aɪ, eɪ, oʊ, aʊ, ɔɪ | ai, ei, ou, au, ói | like `laik`, how `rrau` |
| h | rr (sopro, como o r de "rato") | he `rrí`, hair `rrér` |
| ɹ, ɾ | r (sempre retroflexo, o r caipira; nunca o de "rato") | red `réd`, beautiful `BIÚ-ri-fal` |
| θ / ð | th / dh (língua entre os dentes) | think `think`, they `dhei` |
| ʃ, ʒ, tʃ, dʒ | ch, j, tch, dj | she `chí`, church `tchârtch`, jump `djâmp` |
| ŋ | ng (n antes de k/g) | long `lóng`, think `think` |
| j / w | i / u | you `iú`, what `uât` |
| k / ɡ | k / g (gu antes de e, i) | give `guiv` |

`t` e `d` são sempre duros (`MÍ-di-am`, nunca "mídjiam"); `l` final é o do inglês, sem virar "u". Fonema sem grafia na tabela é erro, não chute: amplie a tabela e o teste (`tests/test_respell.py`).

No `review.html` cada fala em inglês mostra `pronúncia:` e, recolhido, o IPA do espeak, útil só para conferir um `pron`.

## Lote

1. Ler JSON validado em staging e montar a fila a partir de `audio`. Um idioma por clipe, preset compatível com o idioma. Pausas são eventos do player, nunca silêncio sintetizado.
2. Hash SHA-256 dos dados canônicos: texto, `pron`, idioma, voz resolvida, velocidade, hash dos pesos e vozes, versão do pacote e perfil de encoding. ID e hash iguais com arquivo válido: pular. Reusar duplicatas idênticas dentro do lote.
3. WAV temporário por fala com `soundfile`, no sample rate do modelo. FFmpeg para MP3 mono, 24 kHz, 64 kbps CBR, com `loudnorm=I=-16:TP=-1.5:LRA=11` para igualar volume entre vozes e idiomas. Remover o WAV após sucesso.
4. Gravar `audio/<id>.mp3` e `audio_build.json` (`schema_version: 1`, `assets` por ID com `input_sha256`, `file_sha256`, `duration_ms`, `file`). Arquivo temporário + replace. Falhas não marcam o pacote pronto; a CLI retoma lote interrompido.
5. Checagens automáticas: decodificação e duração por ffprobe; clipe silencioso ou truncado; duração por caractere fora de 35–110 ms marca o clipe como suspeito.
6. Gerar `staging/<module>/<id>/review.html`, página local com player para: uma amostra de cada voz usada, todos os itens com `pron`, todos os itens com heterônimo, todas as instruções PT novas e todos os clipes suspeitos. O usuário ouve e aprova. `validate --ready` confere índice, existência, hash, duração e mídia; sem ele não publicar.

## Runtime

Somente HTMLAudioElement com MP3 local. Velocidade 0.75×, 1×, 1.25× via `playbackRate` com pitch preservado; pausa de resposta independente; repetir e avançar. Nada de Web Speech, TTS no navegador, modelo carregado na aplicação, download automático, reconhecimento ou gravação. Áudio ausente é erro de preparação. Testar com a rede desligada.

## Referências

- https://github.com/thewh1teagle/kokoro-onnx — instalação, pesos, `is_phonemes`.
- https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md — vozes e notas de qualidade.
