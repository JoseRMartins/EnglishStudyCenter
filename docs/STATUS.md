# STATUS

## Etapa atual
Etapa 3 (Guided Audio) **implementada** em 02/12/2026; o usuário escolheu o W4, capítulo 7, para o piloto. Player, comando por capítulo e aula piloto `w4-c07-l97-98` estão prontos: 195 testes passando (após a pronúncia figurada), doctor sem falhas e piloto em `--ready`. Review **aprovado pelo usuário** em 02/12/2026 (vozes, 10 instruções PT fixas, clipes suspeitos), com um ajuste: a transcrição fonética passou a usar a pronúncia figurada para brasileiros (`tools/respell.py`, `docs/AUDIO.md`). Piloto **publicado** (build `20261202-191038`); o usuário já pode estudar pela aplicação. As aulas 99–100 e 101–102 e a etapa 4 só serão feitas a pedido do usuário.

**Revisão do player e `en_mix` (02/12/2026, feedback do usuário sobre o piloto):** tela de aula refeita (cartão único, estados com cor, progresso segmentado, celebrações, transcrição sincronizada, modo imersão), preset `en_mix` no schema, validador e lote, piloto convertido e 59 clipes regenerados em staging. **Aguardando o usuário** ouvir `staging\_chapters\w4-c07\review-novos.html` e aprovar as capturas; só então publicar (`tools.chapter publish W4 7 --approved`). A versão publicada continua a anterior (build `20261202-191038`, vozes antigas), mas o player novo já vale para ela.

**Padrão 11A-4, gloss e um item por clipe (02/12/2026, decisões do usuário no chat):** aula e Modo imersão no padrão de tela 11A-4 (DESIGN 4.1) com animações de progresso (3.7); campo `gloss` no schema, validador e piloto; formas compostas do piloto separadas em clipes (`remember`/`remembered`, `like`/`liked`) e validador acusando vírgula entre formas. 31 clipes regenerados. Review e capturas **aprovados pelo usuário** em 02/12/2026 ("tudo aprovado") e piloto **publicado** como revision 2 (build `20261203-014202`). O progresso salvo da revision 1 não passa para a 2: a aula recomeça do início. Etapa 4 não iniciada.

## Capítulos gerados
| Livro | Capítulo | Data | Pacotes | Clipes | Tempo de síntese | Situação |
|---|---|---|---|---|---|---|
| W4 | 7 (Describing People) | 02/12/2026 | Guided Audio `w4-c07-l97-98` (piloto da etapa 3; 99–100 e 101–102 ainda não) | 117 (115 sintetizados, 2 do cache) | 464,5 s no total (síntese 409,7 s, RTF 1,91; pico 703 MB) | review aprovado e publicado em 02/12/2026 (build `20261202-191038`) |
| W4 | 7 (Describing People) | 02/12/2026 | mesmo pacote, falas EN de modelo/resposta/diálogo em `en_mix` | 117 (59 sintetizados, 58 já prontos) | 213,6 s no total (síntese 184,8 s, RTF 1,75; pico 531 MB) | substituído pela linha abaixo (não publicado) |
| W4 | 7 (Describing People) | 02/12/2026 | mesmo pacote, formas separadas (+2 clipes) e `gloss` | 119 (31 sintetizados, 4 do cache, 84 já prontos) | 86,7 s no total (síntese 68,0 s, RTF 1,32; pico 510 MB) | review aprovado; publicado em 02/12/2026 como revision 2 (build `20261203-014202`) |

## Etapa 3 — padrão de tela 11A-4, gloss e um item por clipe (02/12/2026)

Pedido do usuário: commit dos docs e do mockup feitos no chat; padrão 11A-4 na aula e no Modo imersão; animações de progresso; separar formas no mesmo clipe; campo `gloss`. Etapa 4 não iniciada.

### Commits
- `c400d3b` Docs: padrão de tela 11A-4, cor de ação, gloss e um item por clipe (DESIGN, GUIDED_AUDIO, CONTENT_FORMAT e `docs/mockups/guided-audio-11A4.png`, só eles).
- Commit desta entrega: código, testes, exemplo, schema e STATUS.

### Divergências encontradas nos docs (não alterados; decidir)
1. DESIGN seção 4, "Telas de estudo: um único cartão principal… barra segmentada", e GUIDED_AUDIO "Player" ("cartão único centralizado… barra segmentada") e "Modo imersão" ("mesmo cartão, mesma barra segmentada") contradizem a 4.1/11A-4. Segui a 4.1, como pedido; os trechos antigos precisam ser reescritos no chat.
2. GUIDED_AUDIO cita o campo `action` da faixa, que não existe no schema nem no CONTENT_FORMAT. O código lê `action` se um dia existir, mas hoje usa o texto antes de ":" no título (título sem ":" vira só ação, ex.: "Passe para a negativa"; "O que você vai aprender", da abertura, sai inteiro em vermelho).
3. DESIGN 2.6 vem antes da 2.5 (só ordem).
4. 3.9 pede texto PT em `--muted` (2,9:1, abaixo de AA); o significado (gloss) usa o mesmo tom. Mantido até o usuário decidir (pendência anterior).

### O que mudou
- **Schema e validador:** `gloss` (texto, 1–300) em `audio`; erro quando clipe `model`/`answer` em inglês não tem `gloss`; aviso para `gloss` em áudio pt-BR; erro para formas separadas por vírgula no mesmo clipe `model`/`answer` (`joined_forms`: duas ou mais partes e todas com uma palavra só, ex.: "eat, ate", "remember, remembered."; frases como "Yes, he does." passam). `gloss` não entra no hash do áudio: preencher significado não regenera clipe. Exemplo `examples/guided_audio.json` com `gloss`.
- **Gerador:** a geração segue GUIDED_AUDIO itens 4–5 (Claude escreve o pacote; o validador barra o erro). O piloto foi refeito assim: `v_remember` "remember." + `v_remembered` "remembered."; `v_like` "like." + `v_liked` "liked."; cada forma em modelo → pausa → modelo, com o intervalo de 3 s do player entre formas. `gloss` em todas as 65 frases EN de modelo/resposta.
- **Servidor:** eventos `play` trazem `gloss` (só en-US); faixas trazem `action` e `subject` (`track_label`); imersão usa ação "Ouça"; título "… (Lições 97–98)" vira título + "Lições 97–98" na linha de dados.
- **Tela (11A-4):** cabeçalho com adesivo, título, "Lições 97–98 · 21 faixas · cerca de 18 min" e interruptor de modo (ativo cheio em Céu); cartão "Blocos da aula" com pílulas "✓ N feitas" (menta), "⏱ faltam N" (manteiga), "de T faixas" e mapa de blocos (concluído menta com ✓, atual com borda e halo Céu, futuros numerados; clique leva à primeira faixa não feita do bloco); palco sem cartão com pontinhos das faixas do bloco ("faixa 2 de 3 do bloco"), pílula de estado, pílula EN/PT, contagem regressiva, frase grande com transcrição sincronizada (palavras futuras clarinhas, atual destacada) e o significado abaixo; player fixo embaixo (sticky) com adesivo na cor do estado, rótulo **ação em vermelho** + "significado", "Faixa 9 de 21 · Bloco 4 de 9", anterior/tocar-pausar grande/próxima/repetir (borda menta), Velocidade (Céu), Resposta (manteiga) e Texto. "Pular pausa" aparece ao lado da pílula só durante "Sua vez". Modo imersão usa a mesma tela: mapa dos blocos com frases, "frase N de M do bloco", "de 65 frases", rótulo "Ouça: “…”", sem chips de Resposta.
- **Desvio consciente do mockup:** a pílula de estado é pastel com texto escuro e borda forte (no mockup é cheia com texto branco), porque branco sobre Manteiga e sobre Céu em 16 px não passa AA. Ícones do player desenhados em CSS (`clip-path`), sem baixar novos ícones.
- **Animações (3.7):** números contam até o valor novo em 500 ms (ease-out, passos de 25 ms por `setTimeout`, para chegar ao fim também em aba de fundo) com pulo 1 → 1,15 → 1; linha do mapa cresce com `width 500ms ease-out`; nó que vira concluído faz "pop" 0,8 → 1,15 → 1 e o ✓ se desenha; halo do nó atual e pontinho atual pulsam; ao abrir a página, contadores e linha partem de zero (primeira pintura adiada 60 ms). Faixa concluída: pontinho salta, ✓ e estrelas; bloco concluído: pílula "Bloco concluído". Com `prefers-reduced-motion`: nada se move, números e linha vão direto ao valor.
- **Revisão de áudio:** cada clipe mostra "significado: “…”" (`tools/audio_batch.py`).

### Testes no navegador (piloto do staging publicado numa pasta temporária do scratchpad, 127.0.0.1:8011, 1280×860, som silenciado por script; `content/` e `data/` intactos)
| Verificação | Resultado |
|---|---|
| Rótulo com gloss | modelo `q_he`: **Troque a palavra na pergunta:** “Como ele é?”; cue `k_she` (sem gloss): só a ação; resposta `a_he`: **Responda:** “Ele tem cabelo curto, cacheado e preto, e barba.”; imersão: **Ouça:** “cabelo ondulado” |
| Contadores | "✓ 1 feita / ⏱ faltam 20 / de 21 faixas" (singular), imersão "de 65 frases" |
| Animações com movimento (reduced-motion desligado por script no CSSOM e no `matchMedia`, painel visível) | contagem 21 → 65 em 14 passos em ~500 ms; linha do mapa 0 → 117 px (12,5 % de 932 px) em ~30 quadros com ease-out; nó 1 com `node-pop` e `check-draw`; estrelas e "Bloco concluído" apareceram; halo `halo` e pontinho `dot-pulse` ativos |
| Animações sem movimento (configuração real deste PC: reduce = true) | contagem 21 → 65 direto; halo, pontinho e pulo com `animation: none`; transição da linha 0 s |
| Defeito achado e corrigido | duas pinturas seguidas com o mesmo alvo cortavam a contagem (saltava direto ao fim); agora a contagem em curso continua |
| Rede | só `localhost:8011` |
| Console | sem erros da aplicação (os erros na lista vinham de um teste meu com iframe, bloqueado pelos cabeçalhos anti-frame da aplicação) |
| Teclado | modo, nós do mapa, pontinhos, transporte, chips e Texto recebem foco com contorno de 3 px |

Capturas: `staging\_chapters\w4-c07\capturas-11a4\` — `1-ouca.png`, `2-sua-vez.png`, `3-confira.png`, `4-imersao.png`.

### Conferência da seção 7 do DESIGN.md
1. Rede desligada: fontes, ícones e imagens locais (`vendor.json` conferido pelo doctor); nenhuma URL externa na página (teste).
2. Requisições só a localhost.
3. Contraste: `--acao` #D63B3B sobre branco 4,6:1 (texto 18 px negrito); pílulas e contadores escuro-sobre-pastel; texto branco só no botão tocar e no modo ativo (19 px negrito, texto grande sobre Céu 3,3:1). Pendente: PT e gloss em `--muted` (2,9:1).
4. Teclado completo com foco visível (acima) e atalhos K/Espaço, N, P, R, S, T, I.
5. Cores: Céu = módulo; menta só em concluído/Confira/repetir; manteiga em Sua vez, faltam e Resposta; pêssego só em erro; vermelho só no verbo da tarefa.
6. Console sem erros da aplicação.
7. Capturas entregues ao usuário.

### Comandos
| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.validate staging\guided_audio\w4-c07-l97-98` (antes do gloss) | 65 erros: 63 frases sem gloss e 2 clipes com formas juntas (`v_remember`, `v_like`) |
| mesmo comando depois do piloto refeito | 0 erros, 0 avisos |
| `.\.venv\Scripts\python.exe -m tools.chapter audio W4 7 --dry-run --only-new` | 119 clipes: 84 prontos, 4 do cache, 31 a sintetizar, 793 caracteres (estimativa do script ~78 s) |
| `.\.venv\Scripts\python.exe -m tools.chapter audio W4 7 --only-new` | 31 sintetizados, 4 do cache, 84 prontos, 0 falhas; 86,7 s (síntese 68,0 s, RTF 1,32); pico 510 MB. Além das 4 formas novas, 27 frases mudaram de voz porque os 2 clipes inseridos deslocam a sequência do `en_mix` |
| `.\.venv\Scripts\python.exe -m tools.validate staging\guided_audio\w4-c07-l97-98 --ready` | 0 erros, 0 avisos |
| `.\.venv\Scripts\python.exe -m tools.doctor` | 0 falhas, 0 avisos |
| `.\.venv\Scripts\python.exe -m pytest -q` | primeira rodada: 263 passed, 3 failed em 305 s — os 3 de `test_audio_batch.py` usam `tests/fixtures/etapa2_lote_teste.json`, que não tinha `gloss` (o validador novo barrou). Fixture recebeu `gloss` nas 10 frases; `pytest -q tests/test_audio_batch.py`: 21 passed. Total: **266 passed** (229 anteriores + 37 em `tests/test_ga_11a4.py`) |

### Publicação (02/12/2026)
O usuário aprovou review e capturas ("Ok, tudo aprovado. Suba tudo."), mantendo como estão o diálogo em `en_mix` e o texto PT/gloss em `--muted`.

| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.chapter publish W4 7 --approved` | recusado: o conteúdo mudou e `revision` continuava 1 (proteção do publish) |
| `revision` 1 → 2 em `staging\guided_audio\w4-c07-l97-98\content.json`; `tools.validate … --ready` | 0 erros, 0 avisos |
| mesmo publish | `[OK]` build `20261203-014202`, `current.json` com revision 2; build anterior mantido em `builds/` |
| conferência com o `content/` real e banco temporário (test client) | página 200; `t_verbs_repeat`: remember. → pausa 4 s → remember. → 3 s → remembered. …, cada play com `gloss`; MP3 200 `audio/mpeg`; imersão com 65 frases |

### Pendências resolvidas (03/12/2026)
1. **Espaçamento entre itens** (o usuário esclareceu: não é a velocidade da voz, que fica em 1.0, e sim o espaço entre um item e o próximo, "frase x + 3 s + frase y; verbo x + 3 s + verbo y"). Na aula publicada, 22 passagens resposta → cue em PT tinham 1,5 s e a resposta → "Muito bem!" final tinha 1 s. Regra nova: 3 s depois de todo modelo ou resposta, seja qual for o clipe seguinte (`config/guided_audio_player.json`: `after_answer_before_cue_s` 1,5 → `after_item_s` 3,0; `gap_seconds`; GUIDED_AUDIO "Intervalos mínimos"). Só instrução → primeiro item continua em 1,5 s. Vale na hora para a aula publicada (config do player, sem republicar nem refazer áudio). Medido no build `20261203-014202`: todas as 76 passagens item → item agora com 3,0 s.
2. **Docs alinhados ao 11A-4:** DESIGN seção 4 ("Telas de estudo" aponta para a 4.1), GUIDED_AUDIO "Player" (mapa de blocos e pontinhos em vez de barra segmentada) e "Modo imersão" (mesma tela 11A-4); DESIGN 2.5 voltou para antes da 2.6.
3. **Campo `action`:** decidido pelo Claude (o usuário deixou a escolha): opcional na faixa, no `schemas/guided_audio.schema.json` (1–60 caracteres) e no CONTENT_FORMAT; sem ele, vale o texto antes de ":" no título. O piloto publicado não foi alterado (mudar o conteúdo exigiria nova revision e zeraria o progresso salvo).

| Comando (03/12/2026) | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.doctor` | 0 falhas, 0 avisos |
| `.\.venv\Scripts\python.exe -m pytest -q` | 266 passed, 3 errors (erros de preparação/encerramento de fixture em `test_guided_audio.py`; a rodada durou 11 h 46 min porque o PC dormiu no meio) |
| `.\.venv\Scripts\python.exe -m pytest -q tests\test_guided_audio.py tests\test_ga_11a4.py` | 82 passed em 84 s (inclui os 3 que deram erro e os 2 testes novos: `action` opcional e 3 s depois de todo item) |

### Pendência
- `git push origin main` depende do login do usuário no GitHub (a janela de credenciais foi fechada na tentativa de 02/12/2026).

## Etapa 3 — revisão do player e preset `en_mix` (02/12/2026)

Pedido do usuário após o piloto: commit dos docs revisados pelo Claude do chat (DESIGN 3.7, 3.9 e telas de estudo; AUDIO `en_mix`; GUIDED_AUDIO Player e Modo imersão; CONTENT_FORMAT; FLASHCARDS), tela de aula refeita, `en_mix` no piloto. Etapa 4 não iniciada.

### Commits
- `e7ec253` Docs: feedback do piloto (só os 5 documentos alterados no chat). Revisados: coerentes entre si; o `en_mix` entrou no CONTENT_FORMAT e no AUDIO; o estado `gap` foi acrescentado à máquina de estados.
- Commit desta entrega: código, testes, config e STATUS.

### Preset `en_mix`
| Item | Onde |
|---|---|
| Resolução por pacote: falas `en_mix` na ordem em que aparecem no pacote (blocos → faixas → eventos; seções → exercícios; cartões), cada ID contado uma vez; blocos de 1 a 7 falas com a mesma voz, sorteados entre as 8 vozes EN aprovadas, nunca repetindo a voz do bloco anterior. Semente = ID do pacote. Sorteio por SHA-256(`en_mix:<id>:<n>`), sem `random` nem `hash()` do Python, então é igual em qualquer máquina e versão | `tools/audio_index.py` (`playback_order`, `en_mix_voices`, `resolve_voices`) |
| `resolve_voice` recusa `en_mix` isolado; `input_sha256` recebe a voz já resolvida. Lote, `validate --ready` e fixture de teste usam `resolve_voices` | `tools/audio_batch.py`, `tools/validate.py`, `tests/conftest.py` |
| Schema: `en_mix` no enum de `voice`. Config: preset `en_mix` (`pool en-US`, `run [1, 7]`, semente = ID do pacote). Doctor confere que o grupo tem ≥ 2 vozes | `schemas/common.schema.json`, `config/audio.json`, `tools/doctor.py` |
| Validador (Guided Audio, aviso): fala EN usada como `model`/`answer` sem `en_mix`; `en_mix` usado só como `instruction`/`cue`. `en_mix` em fala PT é erro (preset é en-US) | `tools/validate.py` (`guided_audio_voices`) |
| Exemplo do contrato: `base`, `read_past` e `negative_answer` passaram a `en_mix` para seguir a regra nova (só a voz; nenhum outro campo) | `examples/guided_audio.json` |
| Review só do que mudou: seção "Clipes novos nesta execução" em todo review; `--only-new` (lote e `tools.chapter audio`) restringe o review aos clipes sintetizados/copiados agora e grava `review-novos.html`, sem sobrescrever o review já aprovado | `tools/audio_batch.py`, `tools/chapter.py` |
| Testes de determinismo: sequência fixada (golden), igual em dois processos com `PYTHONHASHSEED` diferentes, semente = ID, ordem de reprodução (não a do mapa), itens não-`en_mix` não deslocam a sequência, fala repetida conta uma vez, blocos 1–7 sem voz repetida em 4 sementes × 400 falas, só vozes aprovadas, hash muda com a voz, schema/validador/`--ready`/lote | `tests/test_en_mix.py` (19) |

**Piloto `w4-c07-l97-98` (staging):** 63 falas EN com papel `model`/`answer` (inclui as 6 do diálogo, antes `am_fenrir`/`am_puck`) passaram a `en_mix`; instruções e cues continuam no narrador. Resultado: 17 blocos `onyx 4, eric 6, michael 2, fenrir 3, onyx 2, fenrir 4, liam 6, onyx 5, santa 7, eric 2, liam 7, puck 3, onyx 2, fenrir 1, michael 5, onyx 3, puck 1`; 7 das 8 vozes (`am_echo` não saiu nesta semente). 4 falas caíram em `am_michael` e não mudaram (cache). Atenção para o usuário: as falas `dl_a2`, `dl_b2`, `dl_a3`, `dl_b3` do diálogo ficaram todas em `am_onyx`, então os dois personagens soam iguais nesse trecho (efeito da regra "diálogos usam `en_mix`").

| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.chapter validate W4 7 --draft` | 0 erros, 0 avisos |
| `.\.venv\Scripts\python.exe -m tools.chapter audio W4 7 --dry-run --only-new` | 117 clipes: 58 prontos, 59 a sintetizar, 1628 caracteres (estimativa do script ~158 s; pelo RTF medido, ~4 min) |
| `.\.venv\Scripts\python.exe -m tools.chapter audio W4 7 --only-new` | 59 sintetizados, 58 já prontos, 0 falhas; 213,6 s (síntese 184,8 s, RTF 1,75, modelo 2,9 s); pico 531 MB; 1 suspeito: `w_beard` (`am_onyx`, 118,9 ms/car., palavra curta, já era suspeito antes) |
| `.\.venv\Scripts\python.exe -m tools.chapter validate W4 7 --ready` | 0 erros, 0 avisos |

Review para o usuário: `staging\_chapters\w4-c07\review-novos.html` (59 clipes novos, uma amostra de cada uma das 7 vozes, 1 suspeito; nenhuma instrução PT nova nem `pron`). O review completo aprovado antes (`review.html`) ficou intacto.

### Tela de aula (DESIGN 3.7, 3.9 e seção 4; GUIDED_AUDIO Player e Modo imersão)
| Item | Onde |
|---|---|
| Cartão único centralizado (máx. 760 px), conteúdo centralizado: aula e duração, seletor de modo (Aula guiada / 🎧 Modo imersão), pílula do bloco, título da faixa, estado, transcrição, controles, ajustes, barra segmentada, atalhos. Sem cartões de objetivos nem roteiro | `app/templates/guided_audio/lesson.html`, `app/static/css/app.css` |
| Estados 3.9 com cor, ícone e texto: 🎧 Ouça (Céu), 🗣️ Sua vez com contagem regressiva em barra e segundos (Manteiga), ✅ Confira (Menta: `answer` e o modelo que vem depois de uma pausa), ✗ O áudio parou (Pêssego), ⏸ Pausado e ⏭ Próxima faixa (neutros). Pílula `EN` na cor do estado, texto EN 28 px; pílula `PT` secundária, texto PT 19 px em `--muted` | idem; o estado de cada clipe (`state`) vem do servidor |
| Transcrição sincronizada, ligada por padrão: texto aparece só quando o clipe começa, palavra por palavra (proporcional aos caracteres, com peso para pontuação, descontando o silêncio medido do Kokoro: 120 ms no início, 250 ms no fim), palavra falada destacada; texto completo fica até o próximo clipe; durante a pausa de um cue PT só o cue aparece. Desligar mostra "Transcrição desligada: estudo só de ouvido" | `app/modules/guided_audio.py` (`word_starts`), `app/static/js/guided_audio.js` |
| Intervalos mínimos entre clipes seguidos (`gap_after_s`): 3 s entre falas EN, 1,5 s depois de instrução, 1,5 s da resposta-modelo ao próximo cue, 1 s nos outros casos; vale o maior aplicável; 2 s entre faixas; todos × "Tempo para responder" | `config/guided_audio_player.json`, `gap_seconds` |
| Pausa `auto` = próximo `answer`/`model` × 2 + 2 s, limitada a 4–20 s | `auto_pause_seconds` |
| Máquina de estados idle/playing/waiting/gap/paused/done/error; um `Audio()`, um timer; pausa congela o tempo restante de pausa ou intervalo | `guided_audio.js` |
| Progresso segmentado: um segmento por faixa, agrupado por bloco, atual pulsando, clique leva à faixa, título ao passar o mouse; "N de 21 faixas · faltam M" | idem |
| Celebrações (CSS/JS puros, sem som): segmento enche com salto, adesivo ✓ e estrelas saindo do segmento (< 1 s); pílula "🎉 Bloco concluído" ao fechar um bloco; vitória no cartão com troféu desenhado à mão (Manteiga), confete, total de faixas e tempo estudado, "Voltar às aulas" e "Ouvir de novo". Com `prefers-reduced-motion`: só a troca de cor | `app/static/img/trophy.svg`, CSS, JS |
| Progresso no SQLite (`position_json`): faixa atual, faixas concluídas, tempo estudado, posição e tempo da imersão. Reabrir retoma ("Continuar da faixa N") com "↺ Recomeçar"; valores inválidos são descartados | `app/views.py` (`_clean_position`) |
| Modo imersão: só as falas EN de modelo/resposta/diálogo, cada uma uma vez, na ordem da aula; 3 s entre frases (fixo, sem multiplicador; o controle "Tempo para responder" e "Pular pausa" somem); mesmo cartão, transcrição e barra (um segmento por frase, agrupado por bloco). Reutiliza os MP3 da aula | `GET /api/m/guided_audio/<id>/immersion` (acréscimo ao contrato interno), `immersion_payload` |
| Atalhos: K/Espaço, N, P, R, S, T e I (imersão) | JS |
| Testes de servidor: fórmula da pausa, valores da config, regras de intervalo, palavras, eventos com `state`/`gap_after_s`/`words`, página sem painéis e com 21 segmentos, retomada com faixas concluídas/tempo/imersão, imersão (ordem, sem PT, sem repetição, URLs, 404), JS sem `innerHTML` nem estilo inline em HTML | `tests/test_guided_audio.py` (+15) |

### Testes do player no navegador (piloto `en_mix` publicado numa pasta temporária do scratchpad, servidor em 127.0.0.1:8011, som silenciado por script; `content/` e `data/` intactos)
| Teste | Resultado |
|---|---|
| Aula inteira sem tela | Depois do clique, avançou sozinha pelas 21 faixas até a vitória (386 s, áudio a 4× e as 83 pausas puladas por script); 197 clipes tocados e nenhum colado ao anterior |
| Intervalos | Instrução EN → frase EN 3.010 ms; resposta → cue 1.505–1.513 ms; instrução → cue 1.512 ms; resposta → instrução PT 1.006 ms |
| Pausa auto | Faixa 21: 4.607 / 5.111 / 4.807 / 6.406 / 5.005 / 4.514 ms para pausas calculadas de 4,6 / 5,1 / 4,8 / 6,4 / 5,0 / 4,5 s; com 2×, 9.200 ms (4,6 × 2) |
| Transcrição sincronizada | A meio do clipe "What does he look like?" só "What does he look" visível, "look" destacado, "like?" oculto; resposta só aparece quando toca |
| Pausa e retomada | Em "Sua vez": contagem e barra congeladas por 2 s, espera ativa total 9.207 ms para 9.200 ms. Na imersão, intervalo 1.637 + 1.371 = 3.008 ms; nenhum som durante a pausa |
| Retomada | Recarregar a página: "Continuar da faixa N", "↺ Recomeçar" e "2 de 21 faixas" restaurados; Recomeçar zera a barra |
| Imersão | 63 frases em 9 grupos; 3.006–3.010 ms entre frases mesmo com 3×; tecla I alterna os modos |
| Erro | `play()` com falha simulada: estado Pêssego "✗ O áudio parou", mensagem e "Tentar de novo", que retoma o mesmo evento |
| Celebrações | ✓, estrelas, salto do segmento, "Bloco concluído" e vitória com confete conferidos. Este PC está com `prefers-reduced-motion: reduce` (animações do Windows desligadas); as capturas foram feitas desligando essa regra só na aba de teste. No uso normal, com essa configuração, a celebração fica só na troca de cor |

Correções feitas durante o teste: vitória passou a mostrar "N de 21 faixas ouvidas até o fim" quando faixas foram puladas; a barra não fica cheia ao recomeçar depois da vitória; rótulo da imersão sem repetição ("Frase 1"); estrelas maiores.

### Conferência da seção 7 do DESIGN.md
| Item | Resultado |
|---|---|
| 1. Rede desligada | Placa de rede não desligada (alteração de sistema). Equivalente: todos os recursos vieram de `localhost:8011` (`performance.getEntriesByType('resource')`), fontes e troféu locais |
| 2. Requisições externas | Nenhuma |
| 3. Contraste | Escuro sobre pastel: Ouça 6,8; Sua vez 5,8; Confira 5,6; Erro 6,1; Pausado 10,7; texto EN 11,6. **Fora:** texto PT em `--muted` (exigido pelo 3.9) dá 2,9:1 no branco; branco sobre Céu no botão primário 3,3:1 (texto grande, pendência antiga) |
| 4. Teclado | Ordem: Home, trilha, modos, Anterior, Pausar/Continuar, Próxima, Repetir, Pular pausa, velocidade, tempo, transcrição, segmentos; foco de 3 px visível; atalhos funcionam |
| 5. Cores | Céu = módulo; Manteiga só em "Sua vez", estrelas e troféu; Menta só em "Confira" (e confete); Pêssego só em erro. Orçamento: no máximo Céu + uma cor de estado no cartão (3 com a celebração) |
| 6. Console | Sem erros |
| 7. Capturas | `staging\_chapters\w4-c07\capturas-player\` (1-ouca, 2-sua-vez, 3-confira, 4-faixa-concluida, 5-vitoria, 6-imersao), enviadas ao usuário |

### Comandos finais
| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.doctor` | 0 falhas, 0 avisos |
| `.\.venv\Scripts\python.exe -m pytest -q` | **229 passed** em 257 s (195 anteriores + 19 de `test_en_mix.py` + 15 novos em `test_guided_audio.py`) |

### Pendências
1. **Usuário:** ouvir `staging\_chapters\w4-c07\review-novos.html` (59 clipes) e aprovar; decidir se o diálogo deve continuar em `en_mix` (personagens podem sair com a mesma voz) ou voltar a vozes fixas por personagem.
2. **Usuário:** aprovar as capturas da tela; decidir o contraste do texto PT em `--muted` (2,9:1) e se quer celebrações mesmo com as animações do Windows desligadas.
3. Depois da aprovação: `.\.venv\Scripts\python.exe -m tools.chapter publish W4 7 --approved`.

## Etapa 3 — Guided Audio (02/12/2026)

### O que foi implementado
| Item | Arquivos |
|---|---|
| Página da aula (`/m/guided_audio/<id>`) no padrão do DESIGN.md (cor Céu). Contém: faixa atual, status falado (`role=status`), barra de contagem da pausa, controles, velocidade 0,75/1/1,25×, tempo para responder 1/2/3×, transcrição opcional, progresso da sessão, objetivos e roteiro clicável. Retoma da última faixa salva; aula concluída volta ao início | `app/templates/guided_audio/lesson.html`, `app/views.py` |
| API de item: `GET /api/m/guided_audio/<id>/items/<faixa>` devolve uma faixa por vez, com URL, duração (`audio_build.json`), papel e texto de cada evento. Pausa `"auto"` já vem calculada: próximo answer/model × 1,5 + 1,5 s, limitada a 3–15 s | `app/modules/guided_audio.py` |
| Player: máquina de estados idle/playing/waiting/paused/done/error; um único `Audio()` e um timer. Cada navegação incrementa uma geração e descarta callbacks antigos, então não há sobreposição. Pausar congela o tempo que falta; retomar continua de onde parou. Auto avanço só no `ended` real ou no fim da pausa. Erro de mídia para a aula e oferece "Tentar de novo". Velocidade usa `playbackRate` com `preservesPitch`, separada do multiplicador da pausa. Transcrição mostra só o evento atual. Atalhos: K/Espaço, N, P, R, S, T. Preferências ficam em `localStorage`; posição e conclusão vão para `progress` (SQLite) | `app/static/js/guided_audio.js` |
| CSS: barra de progresso (3.7), botões primário e secundário na cor do módulo (3.8), bloco literal (3.6), grupos de opções e `[hidden]` sempre vencendo | `app/static/css/app.css` |
| Instruções fixas: 10 falas `ins_*` com mesmo ID e texto em todas as aulas. O validador recusa `ins_*` diferente do config e avisa quando há o mesmo texto com outro ID | `config/guided_audio_instructions.json`, `tools/validate.py` |
| Vocabulário até o fim do capítulo alvo (regra do CLAUDE.md): o léxico ganhou `first_lesson` (palavra → primeira lição) e o validador descarta palavras de lições posteriores à última do capítulo da fonte | `tools/build_lexicon.py`, `tools/validate.py` |
| Comando por capítulo: `plan` (arquivos, IDs `w4-c07-l97-98`, SHA-256, situação), `validate --draft/--ready`, `audio` (um único lote e um único `staging/_chapters/<cap>/review.html`) e `publish --approved` | `tools/chapter.py` |
| Testes | `tests/test_guided_audio.py` (27) |

### Aula piloto `w4-c07-l97-98` (staging)
- Fonte: `books/W4/W4 Cap7 - Describing People/Lessons_97-98.txt` (SHA-256 `fbfc739d…03d3b8`). Lição 97 completa; da lição 98, só as perguntas do Talk to your friend (o resto não foi extraído).
- 9 blocos, 21 faixas, 280 eventos, 117 falas, cerca de 12 min a 1×:
  - abertura;
  - verbos remember/like;
  - cabelo, olhos e rosto;
  - What does he look like? (substituição e resposta);
  - How tall/How long;
  - descrições (PT→EN, negativa, pergunta);
  - frases úteis (reminds me of, haircut, hair up/down);
  - conversa em duas vozes (`am_fenrir` e `am_puck`) com role-play;
  - revisão final.
- Narrador `en_teacher`/`pt_teacher`. Nenhum `pron` e nenhum heterônimo; 0 palavras fora do léxico.
- Material derivado: das 81 falas EN (sem instruções), 27 são linhas idênticas às do livro; as outras 54 são exemplos, combinações de palavras, pistas e respostas-modelo escritos pelo Claude a partir da lição. As 35 falas PT são traduções e instruções do Claude.
- Clipes marcados como suspeitos (ms/caractere > 110): `w_wavy`, `w_bangs`, `w_beard`, `w_dark_skin`, `k_she`, `k_they`, `k_my_father`, `c_bangs`. São todos de 1–2 palavras, em que o silêncio fixo do início pesa na conta; precisam de escuta.

### Comandos e resultados
| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.build_lexicon` | 1993 palavras de 60 arquivos; 1721 até a lição 102 |
| `.\.venv\Scripts\python.exe -m tools.chapter plan W4 7` | 3 arquivos (97–98, 99–100, 101–102), IDs e hashes |
| `.\.venv\Scripts\python.exe -m tools.chapter validate W4 7 --draft` | 0 erros, 0 avisos (antes da revisão: `remind` e `smile` fora do léxico; frases reescritas e uma substituição ambígua corrigida) |
| `.\.venv\Scripts\python.exe -m tools.chapter audio W4 7 --dry-run` | 117 clipes, 115 a sintetizar, 3235 caracteres, estimativa ~310 s (subestima ~25%) |
| `.\.venv\Scripts\python.exe -m tools.chapter audio W4 7` | 115 sintetizados, 2 do cache, 0 falhas, 8 suspeitos; 464,5 s; RTF 1,91; pico 703 MB |
| `.\.venv\Scripts\python.exe -m tools.chapter validate W4 7 --ready` | 0 erros, 0 avisos |
| `.\.venv\Scripts\python.exe -m pytest -q` | **172 passed** em 265 s (145 anteriores + 27 da etapa 3) |
| `.\.venv\Scripts\python.exe -m tools.doctor` | 0 falhas, 0 avisos |

### Critérios de aceite da etapa 3 (teste no navegador: piloto publicado numa pasta temporária, servidor em 127.0.0.1:8011, som silenciado por script)
| Critério | Evidência |
|---|---|
| Áudio sem tela | Depois do clique em "Começar", a aula avança sozinha de faixa em faixa até "🎉 Aula concluída" |
| Pausas | Sequência instrução → modelo → pausa → modelo confirmada pelo registro de eventos. Pausa auto com 2× = 7,0 s medidos (3,5 s × 2). Pular pausa avança na hora |
| Modelo | Cada pista é seguida de pausa e da resposta-modelo; o validador exige isso |
| Navegação | Próxima no meio da pausa toca só a nova faixa; anterior, repetir e roteiro clicável também funcionam. Atalhos N e T e Enter no botão funcionam |
| Sem sobreposição | Um único `Audio()`; nenhum `play` novo enquanto pausado (contado no registro); callbacks de geração antiga são ignorados |
| Pausa e retomada | Na espera: contagem congelada (barra e segundos iguais após 2,5 s); retomar continua do resto. No áudio: retoma o mesmo clipe |
| Erro | `play()` com falha simulada mostra o aviso e para o fluxo; "Tentar de novo" retoma o mesmo evento |
| Offline | Todas as requisições foram a 127.0.0.1 (HTML, CSS, JS, fontes, item, MP3 com Range); só os MP3 tocados foram baixados |
| Piloto de TXT real | `w4-c07-l97-98`, lições 97–98 reais |
| Console | Sem erros; o bloco de dados `application/json` não viola a CSP |

### Pendências da etapa 3
1. ~~Usuário: ouvir `staging\_chapters\w4-c07\review.html`.~~ Aprovado em 02/12/2026: 4 vozes, as 10 instruções PT fixas (valem para todas as aulas) e os 8 clipes suspeitos. Único ajuste pedido: o IPA do espeak exibido estava ilegível ("bugado"); trocado pela pronúncia figurada (abaixo).
2. ~~Publicar~~ `tools.chapter publish W4 7 --approved` em 02/12/2026 → `content/guided_audio/w4-c07-l97-98/builds/20261202-191038`; página e MP3 conferidos pelo cliente de teste do Flask. O teste com ouvido humano no player (som, ritmo das pausas) é do usuário.
3. Aulas 99–100 e 101–102 do capítulo 7 e Interactive Practice/Flashcards do capítulo: só a pedido.

### Pronúncia figurada (02/12/2026)
Pedido do usuário ao aprovar o review: a transcrição fonética precisa de um padrão próprio para brasileiro lendo inglês.

| Entrega | Onde |
|---|---|
| Conversor dos fonemas en-us do espeak-ng (os mesmos da síntese, inclusive `pron`) para pronúncia figurada: sílabas com hífen, tônica em maiúsculas, í/ú longas, é/á/ó abertas, â, rr = h, r = r retroflexo, th/dh, ch/j/tch/dj, ng, gu antes de e/i; fonema desconhecido é erro | `tools/respell.py` |
| Padrão documentado com tabela | `docs/AUDIO.md` § Pronúncia figurada |
| `review.html`: inglês mostra `pronúncia:` e o IPA recolhido; português não mostra fonemas; `review.json` ganhou `figured` | `tools/audio_batch.py` |
| Testes: 11 frases reais do capítulo, regras (th, ŋ, gu, consoante silábica, divisão silábica), saída só em latim, erro em fonema desconhecido; lote real confere `figured` com `pron` | `tests/test_respell.py`, `tests/test_audio_batch.py` |

Exemplos do capítulo: `What does he look like?` → `uât dâz rrí luk laik?`; `She's a beautiful brunette.` → `chíz a BIÚ-ri-fal brú-NÉT.` O review do capítulo foi regenerado (117 clipes já prontos, 0,9 s, modelo não carregado). O player ainda não exibe pronúncia; só se o usuário pedir.

## Padrão visual — Home e shell (02/12/2026)

Pedido do usuário: aplicar `docs/DESIGN.md` à Home e ao shell; catálogo, pacote e erro só passam a usar o mesmo shell e tokens. Não é etapa do ROADMAP; nenhuma tela de estudo foi criada.

### O que foi feito
| Item | Arquivos |
|---|---|
| Shell (seção 4): barra lateral fixa de 96 px com um único item, Home (adesivo `house`, ativo só na home, `aria-current`); cabeçalho fixo de 64 px com "English Study Center"; área principal em `--bg-soft`, até 1120 px, margem 32 px; rodapé com créditos de ícones e fontes; link "Pular para o conteúdo" | `app/templates/base.html` |
| Tokens (seção 2) em `:root`: fontes, 6 cores × 3 tons, neutros; cor do módulo via `theme-<módulo>` (página) ou `mod-<módulo>` (cartão); componentes cartão apertável, pílula (sólida, suave, aviso), adesivo 24/40/56 px, caixa, botão; foco 3 px afastado 3 px (`--ink` na home e na barra lateral, cor forte do módulo nas páginas dele); uma coluna abaixo de 900 px; sem deslocamento com `prefers-reduced-motion` | `app/static/css/app.css` |
| Home: título curto, grade 2×2, cada cartão inteiro é o link, com ilustração, adesivo do ícone do módulo, nome, subtítulo PT, descrição e pílula de contagem; aviso "N com problema" em pílula pêssego com ⚠️ | `app/templates/home.html` |
| Ilustrações escritas à mão (seção 5), só cor do módulo + branco, traço 4 px, sem degradê, `alt=""` (o texto do cartão diz tudo): fones com ondas (Céu), peça descendo até a lacuna da frase (Lilás), pilha de cartões com um virando (Rosa), blocos de frase montando uma estrutura (Manteiga) | `app/static/img/*.svg` |
| Ícones: sprite `<symbol>` gerado dos SVGs originais, usado com `<svg><use href=".../sprite.svg#nome">` e `currentColor` (sem SVG inline com `xmlns`, sem estilo inline, compatível com a CSP) | `tools/build_icon_sprite.py`, `app/static/icons/sprite.svg` |
| Catálogo, pacote e erro: mesmo shell; trilha "Home / módulo" passou do cabeçalho para o topo da área principal (o cabeçalho só tem o título, seção 4); caixas e linhas de pacote com os tokens | `catalog.html`, `package.html`, `error.html` |
| Manifesto dos arquivos de terceiros (URL, licença, SHA-256) conferido por teste e pelo doctor; `*.ttf` marcado como binário no `.gitattributes` | `app/static/vendor.json`, `tools/doctor.py` (`check_static`), `.gitattributes` |
| Testes | `tests/test_design.py` (18) |

### Fontes e ícones baixados (02/12/2026, acesso externo autorizado pelo usuário só para estas origens)
- `google/fonts`, commit `659809eda7ec80537c26fcc286990c183a71dab0` (main em 02/12/2026): `ofl/fredoka/Fredoka[wdth,wght].ttf` e `ofl/robotomono/RobotoMono[wght].ttf`, renomeados para `*-Variable.ttf` (colchetes atrapalham URL), mais o `OFL.txt` de cada família.
- `FortAwesome/Font-Awesome`, tag `7.3.1` (release mais recente): `svgs/solid/{house,headphones,puzzle-piece,layer-group,flask}.svg` e `LICENSE.txt`, sem alteração.

| Arquivo | Origem | Licença | SHA-256 |
|---|---|---|---|
| `app/static/fonts/Fredoka-Variable.ttf` | google/fonts | SIL OFL 1.1 | `2ba02e68b152868aef9ba28e24b3648c7d457fe6f25c761f2c2c53fb61a73fc8` |
| `app/static/fonts/Fredoka-OFL.txt` | google/fonts | SIL OFL 1.1 | `5c9e7eee5c6b25f4b05b8d53b2e470ea4962f9ced742d044a98f7d95d1375bab` |
| `app/static/fonts/RobotoMono-Variable.ttf` | google/fonts | SIL OFL 1.1 | `66a80e79d17e4c7cabd162e2916578a4cc08fd19eef6e2a643305eae9c567b2b` |
| `app/static/fonts/RobotoMono-OFL.txt` | google/fonts | SIL OFL 1.1 | `50ab8dd54680d3473f649c9db86fece88434d097c7834475c1c72d2f8c429215` |
| `app/static/icons/house.svg` | FortAwesome/Font-Awesome | CC BY 4.0 | `8b076b5846f917058aca54d8892168c9727aa2082e5d45d221f40bb1866d7c87` |
| `app/static/icons/headphones.svg` | FortAwesome/Font-Awesome | CC BY 4.0 | `1e5b6654103894d60b798133b526660bf52927c311923abc421f8b7fed999bbd` |
| `app/static/icons/puzzle-piece.svg` | FortAwesome/Font-Awesome | CC BY 4.0 | `750e85c1ffb407f7f939046a2a3eae97992b389f5c635847073fc46743e1d072` |
| `app/static/icons/layer-group.svg` | FortAwesome/Font-Awesome | CC BY 4.0 | `d195d817f4082d61015a2879cdc3dec857e1267d13fba93a63208302917533e2` |
| `app/static/icons/flask.svg` | FortAwesome/Font-Awesome | CC BY 4.0 | `e92f7f274854db3c88b4945cfc1f5a51f5f7b29cfc6119dad271d6fdd4b37ffe` |
| `app/static/icons/LICENSE.txt` | FortAwesome/Font-Awesome | CC BY 4.0 / SIL OFL 1.1 / MIT | `20c6f40715a567c97b80f6944beb8bb325835cab47ea7dcab89ee3b8e077eced` |

### Conferência da seção 7 do DESIGN.md (servidor real `run.py --port 8010`, painel do navegador)
| Item | Resultado |
|---|---|
| 1. Rede desligada | Não desliguei a placa de rede (alteração de sistema). Equivalente verificado: todos os recursos da página vêm de `127.0.0.1:8010` (`performance.getEntriesByType('resource')` sem nenhum externo), `document.fonts`: Fredoka `loaded` na home e Roboto Mono `loaded` no catálogo (onde há `<code>`), as 4 ilustrações com `naturalWidth` 320 e os 5 ícones do sprite renderizados. Testes também barram `http` no HTML e no CSS |
| 2. Requisições fora de 127.0.0.1 | Nenhuma (aba Rede: HTML, `app.css`, 4 SVG, `sprite.svg`, fonte; tudo `127.0.0.1:8010`) |
| 3. Contraste | Calculado (WCAG): escuro sobre pastel 5,6–7,7:1; escuro sobre branco 6,4–9,6:1; `--ink` 11,6:1. Pílulas de contagem na variante suave (escuro sobre pastel). Ver pendência 2 sobre branco sobre forte e `--muted` |
| 4. Teclado | Tab: "Pular para o conteúdo" → Home → os 4 cartões na ordem; foco de 3 px `--ink` afastado 3 px; Enter abre o catálogo |
| 5. Cores de módulo | Guided Audio Céu, Interactive Practice Lilás, Flashcards Rosa, Grammar Lab Manteiga; menta não usada; pêssego só no aviso de pacote com problema. Teste confere que cada ilustração usa só a cor do seu módulo |
| 6. Console | Sem erros na home e no catálogo (o único erro visto foi o 404 proposital de `/nao-existe`) |
| 7. Captura | Home em 1440 × 1120 (Edge headless) entregue ao usuário para aprovação |

### Comandos e resultados
| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.build_icon_sprite --check` | sprite em dia |
| `.\.venv\Scripts\python.exe -m tools.doctor` | 0 falhas, 0 avisos (inclui `ativos estáticos: 10 arquivos conferem com vendor.json` e `sprite de ícones em dia`) |
| `.\.venv\Scripts\python.exe -m pytest -q` | **145 passed** em 223 s (127 anteriores + 18 de `tests/test_design.py`) |

### Pendências do padrão visual
1. ~~Usuário: aprovar a captura da Home.~~ Aprovada pelo usuário em 02/12/2026.
2. Contraste para decidir no `DESIGN.md` (não alterei o documento): texto branco sobre a cor forte fica abaixo de 4,5:1 em todas as cores (Céu 3,3; Lilás 3,8; Rosa 3,2; Manteiga 1,8), então o botão primário da seção 3.8 com texto branco não passa no WCAG AA, e na Manteiga nem o ícone branco do adesivo chega a 3:1. `--muted` (`#9A93AD`) dá 2,9:1 no branco; para texto secundário criei `--ink-soft` `#625B78` (6,4:1) e deixei `--muted` sem uso em texto. Nesta entrega nenhum texto branco ficou sobre cor forte.
3. A mensagem da página 404 continua a padrão do Werkzeug, em inglês (já era assim; fora do escopo de "sem redesenho").

## Etapa 2 — Áudio em lote (02/12/2026)

### O que foi implementado
| Item | Arquivos |
|---|---|
| CLI de lote: um ou mais pacotes, `--dry-run` (conta e estima), `--review`, `--cache`; rede bloqueada no processo; modelo carregado só se houver clipe a sintetizar | `tools/audio_batch.py` |
| Presets e `en_any` (sha256 do texto mod 8, ordem de `config/audio.json`), hash canônico de entrada, `apply_pron` (movido do smoke test, que agora o importa) | `tools/audio_index.py`, `tools/smoke_audio.py` |
| Síntese: uma sessão ONNX CPU (intra-op 2, inter-op 1), velocidade 1.0, `pron` → fonemas com `is_phonemes=True` (falha se a palavra não for encontrada) | `KokoroSynth` |
| Encoding: WAV temporário (soundfile) → FFmpeg `loudnorm=I=-16:TP=-1.5:LRA=11` → MP3 mono 24 kHz 64 kbps; troca atômica; WAV apagado | `encode_mp3`, `synthesize_clip` |
| Índice `audio_build.json` (`schema_version` 1, `assets` com `input_sha256`, `file_sha256`, `duration_ms`, `file`; mais `generator` e `encoding_profile` informativos) gravado depois de **cada** clipe (temporário + `fsync` + replace) | `save_index` |
| Pular válidos: mesmo ID + mesmo hash de entrada + arquivo com o mesmo SHA-256 → não sintetiza nem carrega o modelo | `plan` |
| Reaproveitar: hash igual a outro clipe do lote vira cópia; cache por conteúdo em `staging/_audio_cache/<input_sha256>.mp3/.json` (frases fixas e instruções geram uma vez entre pacotes/capítulos) | `plan`, `copy_from_cache`, `save_to_cache` |
| Retomada: índice parcial guarda só o concluído; ao reiniciar apaga a pasta de trabalho `.audio_work/`, ignora trava órfã (`msvcrt.locking`, solta quando o processo morre) e regenera MP3 truncado/alterado. Dois lotes no mesmo pacote ao mesmo tempo são recusados | `PackageLock`, `run_batch` |
| Órfãos: IDs que saíram do mapa `audio` são removidos do índice e de `audio/` | `prune_orphans` |
| Checagens: ffprobe (mp3, mono, 24 kHz, duração), silêncio (pico < 0,01) = falha fora do índice, ms/caractere fora de 35–110 = suspeito, diferença síntese × MP3 > 200 ms = suspeito | `_check_and_measure`, `synthesize_clip` |
| `review.html` (um por execução: no pacote, ou `--review` para vários pacotes de um capítulo) com uma amostra de cada voz, todos os itens com `pron`, com heterônimo, instruções PT (papel `instruction`), suspeitos e falhas; pronúncia figurada (EN, desde 02/12/2026; antes IPA cru), voz resolvida, ms/car. e data de geração por clipe; `review.json` com todos os detalhes e tempos | `write_review` |
| Testes | `tests/test_audio_batch.py` (21), `tests/fixtures/etapa2_lote_teste.json` |

Pausas continuam sendo eventos do player; nada de silêncio sintetizado. O app web não importa `audio_batch` (teste).

### Lote de teste real (EN/PT)
Pacote `staging/guided_audio/teste-etapa2` (cópia de `tests/fixtures/etapa2_lote_teste.json`): 14 itens de áudio, frases criadas pelo Claude para testar o motor (material derivado, não são do livro), fonte fictícia com hash de zeros, portanto **não publicável** de propósito. Cobre as 8 vozes EN aprovadas (6 via `en_any`, `am_michael` via `en_teacher`, `am_fenrir` por nome), `pm_alex` via `pt_teacher`, `pron` de `read` no passado, `read` no presente sem `pron`, número por extenso em PT e um texto repetido em outro ID.

| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.audio_batch staging\guided_audio\teste-etapa2 --dry-run` | 14 clipes, 13 a sintetizar, 402 caracteres, estimativa ~41 s |
| mesmo comando sem `--dry-run`, **processo morto à força** (Stop-Process) depois do 4º clipe | índice com 4 assets; sobraram `.audio_work/` e `.audio_batch.lock` |
| mesmo comando de novo (retomada) | 4 já prontos, 1 duplicado (`read_answer` = `read_past`), 9 sintetizados, 0 falhas, 0 suspeitos; 51,3 s no total (modelo 3,1 s, síntese 38,8 s, RTF 1,96); pico de RAM 483 MB; restos removidos |
| mesmo comando de novo | 14 já prontos em 0,4 s, sem carregar o modelo; arquivos intactos |
| `.\.venv\Scripts\python.exe -m tools.validate staging\guided_audio\teste-etapa2 --ready` | MP3, índice, hashes, encoding e durações sem erro; único erro: fonte fictícia `books/_teste/etapa2.txt` (esperado); avisos: `read_present` sem `pron` (intencional) e `tom` fora do léxico |
| Navegador (pasta servida em 127.0.0.1 só para o teste) | os 30 players do `review.html` carregaram, durações iguais às do índice |

Fonemas: `read_past` = `aɪ ɹˈɛd ðə nˈuːz jˈɛstɚdˌeɪ.` (1 troca de `pron`); `read_present` = `aɪ ɹˈiːd ðə nˈuːz ˈɛvɹi mˈɔːɹnɪŋ.` Tempos por clipe (síntese → áudio): de 2,6 s → 2,0 s (`fenrir_hi`) a 5,1 s → 3,0 s (`pt_numbers`); 52–81 ms/caractere. RTF 1,96 nesta execução (inclui aquecimento da sessão em frases curtas); a estimativa do `--dry-run` usa 0,095 s/caractere da etapa 0 e subestimou ~25%.

### Critérios de aceite da etapa 2
| Critério | Evidência |
|---|---|
| Lote de teste EN/PT | lote real acima; `test_batch_generates_valid_package_and_review` (pacote passa em `--ready`) |
| "I read the news yesterday" com `pron` sai /ɹˈɛd/ | lote real (`read_past`); `test_real_kokoro_read_past_with_pron` (Kokoro de verdade, processo da CLI com rede bloqueada, confere fonemas e `--ready`) |
| Repetir pula itens válidos | lote real (0,4 s); `test_repeat_skips_valid_items_without_loading_model` (modelo nem é carregado, arquivos não mudam) |
| Alteração de texto/voz regenera só o necessário | `test_change_regenerates_only_that_clip` (texto, voz PT, voz EN, `pron`: só aquele clipe, os outros MP3 byte a byte iguais); `test_text_change_without_rerun_blocks_ready`; `test_removed_audio_is_pruned` |
| Arquivo faltante impede publicação | `test_missing_file_blocks_publication_and_is_regenerated` (`--ready` e `publish` recusam; o lote regenera só ele e a publicação passa) |
| Retomada após interrupção | lote real morto com Stop-Process; `test_resume_after_interruption` (Ctrl+C no 4º clipe: índice parcial, `--ready` recusa, retomada sintetiza só o restante); `test_resume_after_hard_kill_leftovers` |
| Extras | duplicados sintetizados uma vez, cache entre pacotes, um review para vários pacotes, clipe silencioso falha, pacote inválido recusado antes de carregar o modelo, lote concorrente recusado, `--dry-run` não grava nada, `en_any` estável e só com vozes aprovadas |

### Comandos e resultados finais
| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.doctor --hash` | 0 falhas, 0 avisos |
| `.\.venv\Scripts\python.exe -m pytest -q` | **127 passed** em 223 s (9 etapa 0 + 97 etapa 1 + 21 etapa 2) |

### Pendências da etapa 2
1. ~~Usuário: ouvir `staging\guided_audio\teste-etapa2\review.html`.~~ Aprovado pelo usuário em 02/12/2026 (vozes, `pron` de `read`, instruções PT e as 8 vozes EN).
2. Decisão registrada: `audio_batch` exige validação estrutural (não `--draft`), para o lote de teste rodar sem fonte real; o fluxo normal continua `validate --draft` → `audio_batch` → `validate --ready` → `publish`.

## Etapa 1 — Núcleo (02/12/2026)

### O que foi implementado
| Item | Arquivos |
|---|---|
| Factory Flask, config, sem debug/reloader | `app/__init__.py`, `run.py` |
| Home com 4 módulos, catálogo por módulo, visão geral do pacote, página de erro | `app/views.py`, `app/templates/{base,home,catalog,package,error}.html`, `app/static/css/app.css` |
| Registro dos módulos (título, pasta de fonte, etapa do player) | `app/modules/__init__.py` |
| Catálogo por diretório: lê `current.json` a cada request, valida `content.json` no schema (cache por mtime/tamanho, morre no reinício), pacote quebrado aparece como "com problema" e não derruba a home | `app/catalog.py` |
| Schemas num registry local do `jsonschema` (sem rede), JSON sem chaves duplicadas | `app/contract.py` |
| SQLite: conexão por request, `foreign_keys=ON`, `busy_timeout`, migrações por `user_version` (v1: `progress`, `attempts`, `flashcard_state`, `flashcard_reviews`, `settings`), backup via `Connection.backup` antes de migrar banco existente, recusa banco mais novo que o código | `app/db.py` |
| IDs seguros, nomes reservados do Windows, `safe_join` que resolve symlinks/junctions | `app/safety.py` |
| Segurança HTTP: Host só loopback, Origin/Sec-Fetch-Site em mutações, POST só JSON, limite de 64 KB, CSP `self`, `nosniff`, sem CORS, mídia com CSP sandbox | `app/security.py` |
| Normalização de respostas digitadas (NFC, casefold, apóstrofo, espaços, `.?!` final) | `app/grading.py` (a correção por tipo é da etapa 4) |
| Validador `--structural` / `--draft` / `--ready` | `tools/validate.py` |
| Hash canônico de áudio e resolução de presets (`en_any` = sha256(texto) mod 8) para o `--ready` e a etapa 2 | `tools/audio_index.py` |
| Publicação por build novo + ponteiro atômico, rollback, listagem | `tools/publish.py` |
| Léxico das lições | `tools/textlang.py`, `tools/build_lexicon.py` → `derived/lexicon.json` |
| Lista de heterônimos de `docs/AUDIO.md` | `config/heteronyms.json` |
| Inicialização por duplo clique (CRLF; `*.bat text eol=crlf` no `.gitattributes`) | `start.bat` |
| Doctor: checa também `app/`, `run.py`, `start.bat`, heterônimos, léxico em dia com as fontes e versão do banco | `tools/doctor.py` |
| Testes | `tests/conftest.py`, `tests/test_core_app.py`, `tests/test_validate.py`, `tests/test_publish.py`, `tests/test_lexicon.py` |

### Rotas
Implementadas: `GET /`, `GET /m/<module>`, `GET /m/<module>/<package_id>` (estrutura do pacote; a tela de estudo de cada módulo chega nas etapas 3–6 e a página diz isso), `GET /media/<module>/<package_id>/audio/<audio_id>.mp3` (só IDs do mapa `audio`, com Range/206), `GET /media/<module>/<package_id>/images/<filename>` (só imagens referenciadas), `POST /api/m/<module>/<package_id>/progress` (400 malformado, 404 pacote, 409 revisão antiga), `GET /health` (usado pelo `run.py` para saber se o app já está aberto; acréscimo ao contrato interno).
Ainda não existem (chegam com os motores): `items`, `check`, `reveal` (etapas 3–6) e `rate` (etapa 5). Não há botão nem rota falsa para elas.

### Léxico (`build_lexicon` sobre as fontes reais)
`.\.venv\Scripts\python.exe -m tools.build_lexicon` → **60 lições (W2 1–60 e W4 61–120), 1993 palavras distintas**. Trechos: 5456; 4125 classificados EN, 816 PT descartados, 438 indefinidos mantidos (palavras soltas sem diacrítico, quase sempre vocabulário EN), 77 indefinidos descartados; 689 pares `EN | PT`.
- Lê só `Lessons_*.txt`. `Grammar_w4.txt` (organograma em PT com exemplos que já estão nas lições) e os `.docx` ficam de fora.
- Separação EN/PT heurística: palavras funcionais de cada idioma, diacríticos do PT e vocabulário aprendido dos pares `palavra | tradução`. Ignora o cabeçalho de extração, subtítulos `===`/`---`, `[lacuna]`, linhas-rótulo terminadas em `:` e a seção "NOTAS DA PÁGINA" (o nome do aluno escrito na folha não entra). Palavras PT citadas em frase EN ("How do you say 'faculdade'?") são descartadas.
- Limitação conhecida: sobram poucas grafias que existem nos dois idiomas (ex.: `area`, `final`) e empréstimos com acento (`café`, `résumé`, `fiancé`), que são palavras legítimas das lições.
- Saída determinística (sem data). O validador avisa quando o léxico fica desatualizado em relação às fontes; o doctor também.
- `derived/` foi acrescentado ao `.gitignore` por ser regenerável a partir de `sources/` (desvio deliberado da lista de `ARCHITECTURE.md` §5). `sources/` é versionado: o repositório é privado (decisão do usuário, 02/12/2026); a linha `sources/` saiu do `.gitignore`.

### Validador — regras implementadas
- `--structural` (acréscimo aos níveis do CONTENT_FORMAT, para validar os exemplos fictícios sem fonte real): schema Draft 2020-12; `module`/`id` iguais à pasta; IDs navegáveis únicos no pacote (blocos, faixas, seções, exercícios, cartões); IDs locais únicos (opções, tokens, left/right); nomes reservados do Windows; `audio_id` existentes e sem órfãos; preset/voz compatível com `lang`; voz reprovada; `pron` de palavra ausente (aviso); heterônimo sem `pron` (aviso); `targets` em objetivos/subtemas (texto exato) e objetivo/subtema sem exercício (aviso); `correct_option_id` válido; opções com textos distintos; exatamente uma `___` em `fill_blank_*`; `model_answer` em `accepted_answers` após normalização; `order_tokens` usa cada token uma vez; `match_pairs` bijetor; Guided Audio: faixa não começa/termina com pausa, `cue` seguido de pausa e com `answer` antes do próximo `cue`, sem pausas seguidas, pausa `auto` seguida de `answer`/`model`; Flashcards: texto e idioma do áudio iguais a cada lado, cartões duplicados.
- `--draft`: fonte dentro de `sources/<pasta do módulo>/`, sem traversal (o pattern do schema aceita `..`; o validador recusa), SHA-256 real (zeros recusados), UTF-8 não vazio; imagens referenciadas existem; MP3/imagens órfãos; vocabulário: palavras EN fora do léxico + vocabulário da fonte (flexões simples aceitas) → aviso até 5, erro acima de 5; léxico ausente é erro.
- `--ready`: `audio_build.json` (`schema_version` 1, `assets` = exatamente o mapa `audio`), arquivo `audio/<id>.mp3` presente, `file_sha256`, `input_sha256` recalculado (texto, pron, idioma, voz resolvida, velocidade, hashes do modelo e das vozes, kokoro-onnx 0.6.1, perfil de encoding), ffprobe: mp3 mono 24 kHz, duração ±150 ms do índice. Pacote sem fala pode não ter `audio_build.json`.

### Publicação
`validate --ready` no staging → revisão menor recusada; mesma revisão só se o conteúdo sem `voice`/`pron` for idêntico → cópia só de `content.json`, `audio_build.json`, MP3 do índice e imagens referenciadas (`review.html` não vai) para `content/<module>/<id>/builds/<AAAAMMDD-HHMMSS>/` (UTC; sufixo `-N` se colidir) → `validate --ready` no destino (falhou: apaga só a pasta nova) → `current.json` via temporário + `fsync` + `os.replace`. Rollback (`--rollback <module>/<id>`) aponta para o build anterior ao atual depois de conferir a integridade dele (o hash da fonte não bloqueia rollback). Nenhum build é apagado.

### Comandos e resultados (02/12/2026)
| Comando | Resultado |
|---|---|
| `.\.venv\Scripts\python.exe -m tools.build_lexicon` | 60 lições, 1993 palavras |
| `.\.venv\Scripts\python.exe -m tools.validate examples\flashcards.json examples\grammar_lab.json examples\guided_audio.json examples\interactive_practice.json --structural` | 4 × 0 erros, 0 avisos |
| `.\.venv\Scripts\python.exe -m tools.doctor --hash` | 0 falhas, 0 avisos (inclui léxico em dia e banco na versão 1) |
| `.\.venv\Scripts\python.exe -m pytest -q` | **106 passed** em 152 s (9 da etapa 0 + 97 da etapa 1) |
| `.\.venv\Scripts\python.exe run.py --port 8765` | servidor real: `/`, os 4 catálogos, `/health` e o CSS responderam 200; segunda instância detectou o app já rodando; navegador sem erros de console |

### Critérios de aceite da etapa 1
| Critério | Evidência |
|---|---|
| Home funciona offline | `test_real_server_works_with_network_blocked`: servidor real em 127.0.0.1 com toda conexão não-loopback bloqueada; `test_html_has_no_external_resources` (sem CDN/URL externa) |
| Quatro áreas vazias | `test_home_lists_four_empty_modules`, `test_empty_module_catalog` (×4) |
| Exemplos validam estruturalmente | `test_examples_are_structurally_valid` (×4), `test_cli_examples_structural`; e `test_examples_are_not_publishable` (×4) mostra que o hash de zeros é recusado no `--draft` |
| Fixtures rejeitam conteúdo inválido | `test_invalid_fixture_rejected` (32 casos nos 4 módulos), chaves duplicadas, hash/traversal/pasta errada da fonte, vocabulário >5, mídia órfã, MP3 ausente/adulterado/desatualizado/fora do encoding, índice órfão |
| Rollback testado | `test_new_revision_then_rollback`, `test_rollback_refuses_broken_previous_build`, `test_failed_destination_keeps_pointer_and_removes_partial_build`, `test_publish_while_old_build_file_is_open`, `test_pointer_switch_is_seen_without_restart` |
| Não carregar TTS no web | `test_web_does_not_load_tts` (processo novo: depois de servir páginas, nenhum de `kokoro_onnx`, `onnxruntime`, `soundfile`, `phonemizer`, `espeakng_loader` em `sys.modules`), `test_app_sources_do_not_import_tts` |

Fixtures: lição fictícia no formato das extrações (marcada como fictícia em `tests/conftest.py`) e os exemplos do contrato; MP3 de teste são tons gerados pelo FFmpeg, não fala. Nenhuma lição real foi transformada em pacote nesta etapa.

### Decisões de implementação (revisáveis)
- Direções de flashcard no banco: `en_pt` e `pt_en`.
- `flashcard_reviews` sem FK para `flashcard_state` (reset de estado não deve exigir apagar histórico); decidir de novo na etapa 5 se necessário.
- `--structural` e `GET /health` são acréscimos; nenhum schema ou exemplo foi alterado.

### Pendências da etapa 1
- Nenhuma bloqueante. Abrir pelo `start.bat` (duplo clique) e conferir a home é verificação do usuário.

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
| Geração de conteúdo | Por capítulo, sob demanda, no ritmo do estudo: Guided Audio + Interactive Practice + Flashcards do capítulo; Grammar Lab à parte, por tópico da grade | Usuário, 02/12/2026 |
| Repositório GitHub | Privado; `sources/` versionado | Usuário, 02/12/2026 |

## Achados do teste de síntese

- `read` no passado sai como presente (/ɹˈiːd/) no espeak-ng. Correção comprovada com `pron: {"read": "ɹˈɛd"}` + `is_phonemes=True`. `live` e `record` saíram corretos pelo contexto.
- Frases de referência para o smoke test da etapa 0:
  - EN (`am_michael`): "Last Saturday, I went to the supermarket with my brother. We bought some bread, cheese and coffee. On the way home, it started to rain, so we stopped at a small café. I read the news on my phone while he talked to the waiter." (com `pron` para `read`)
  - PT (`pm_alex`): "No sábado passado, eu fui ao supermercado com o meu irmão. Agora, diga em inglês: eu fui ao banco ontem. Muito bem. Agora troque banco por escola e repita a frase inteira."


## Pendências do usuário
- Nenhuma. Fontes copiadas pelo Claude em 02/12/2026 a partir de `C:\Users\joser\OneDrive\40 Estudos\42 Idiomas\Inglês`, sem MP3/ZIP da Wizard, sem `.gdoc`, sem o prompt do parceiro de prática e, da pasta "Inglês — Gramática Prática", só a grade. Novas lições ou CSV entram copiando para a mesma estrutura.
