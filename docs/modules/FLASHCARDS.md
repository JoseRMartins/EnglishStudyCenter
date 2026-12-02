# Flashcards — instruções do módulo

## Identidade

Estilo Anki simplificado: frase EN de um lado e PT-BR do outro, ambas com áudio natural, sem recriar todo o Anki. Preservar as frases que o usuário já possui. Histórico importado só na etapa final.

## Importação inicial (somente conteúdo)

- Importar **um capítulo por vez**, quando o usuário pedir o capítulo (`CLAUDE.md`, "Geração por capítulo"). Um baralho por capítulo, ID `w2-c05` / `w4-c07`. Nunca importar e sintetizar todos os capítulos de uma vez.

- Fontes reais em `sources/anki/` (cópia de 02/12/2026; nunca alterar):
  - `W4/<capítulo>/anki_PT_EN*.csv` + `anki_EN_PT.csv` (caps 5–10): uma nota por linha, separador ` ; ` com espaços, sem cabeçalho. Prefixos a remover: `Como eu falo: ` (frente PT) e `Traduza: ` (frente EN). O par de arquivos vira UM cartão com duas direções; casar pelas frases normalizadas (NFC, trim) e nunca duplicar. Nomes com ` (1)` são o mesmo arquivo, não versões diferentes.
  - `W4/w4_*_Cap1..4.txt`: só frases EN, uma por linha. O PT dessas frases está nos `.apkg`.
  - `W2/w2_cap*_phrases.txt`: blocos de linha EN + linha `(PT)` entre parênteses + linha vazia.
  - `English Wizard.apkg`, `English_Wizard_revisado.apkg`, `W2/Wizard_English_W2_ALL_Phrases.apkg`: ler só os campos das notas (SQLite interno) para completar o PT que faltar e conferir divergências. Revlog e agendamento ficam para a etapa 8. Em conflito entre `.apkg` e CSV, mostrar ao usuário e não escolher sozinho.
  - `w4_<cap>.txt` dentro das pastas dos caps 5–10 é derivado dos CSV e não precisa ser importado.
- Mostrar prévia por arquivo (total, vazias, duplicadas, sem par) antes do primeiro import.
- Fonte secundária: export `Notes in Plain Text` do Anki, regras abaixo.

- O usuário exporta `Notes in Plain Text` do Anki, TSV UTF-8. Referência: https://docs.ankiweb.net/exporting.html. Suportar separador explicitamente escolhido se necessário; não separar frases por `;` cegamente. Ler cabeçalhos/comentários do Anki, campos entre aspas, quebras internas; pedir mapeamento EN/PT/tags quando não inequívoco.
- Mostrar prévia e total importável, linhas vazias/duplicadas e mapeamento; não inverter idiomas sem confirmação. Remover marcação HTML e `[sound:...]` antigos apenas para extrair a frase limpa; conservar palavras e pontuação, não traduzir/corrigir silenciosamente. Não tocar mídia original. Manter `sources/anki` intacto.
- ID estável por nota quando export fornece GUID; converter a ID seguro via hash. Sem GUID, hash dos dois textos normalizados NFC + namespace do baralho; duplicatas idênticas sinalizadas, deduplicar só conforme política aprovada. IDs não dependem de voz nem ordem. Gerar dois refs de áudio por cartão: EN com `voice: "en_any"` (voz fixa por frase, variada entre cartões) e PT com `pt_teacher`. Tags opcionais.
- `schemas/flashcards.schema.json`, `examples/flashcards.json`. Gerar áudio em lote antes de publicar; substituir só voz sem mudar `revision` ou IDs. Não importar `.colpkg`, `revlog` ou intervalos na fase inicial; do `.apkg`, só os campos de texto.

## Estudo

- Escolher baralho e direção EN→PT, PT→EN, ou alternada. Mostrar frente e tocar áudio automaticamente após clique inicial. Espaço revela verso, toca o segundo áudio; replay dos lados sem sobreposição. Botões Errei/Difícil/Bom/Fácil (teclas 1–4), próximo, anterior em modo livre.
- Modo livre (ordenado/embaralhado), erros e revisão agendada simples. Cada direção possui estado separado. Modo escuta contínua opcional depois do núcleo: frente → pausa → verso, sem classificar automaticamente; e modo imersão do baralho, igual ao do Guided Audio (só inglês, 3 s entre frases, vozes `en_mix` na ordem do baralho).
- Agendamento: FSRS pela biblioteca `fsrs` (py-fsrs, Python puro), parâmetros padrão, retenção desejada 0,9. Errei/Difícil/Bom/Fácil = Again/Hard/Good/Easy. Estado serializado em `flashcard_state.fsrs_card_json`, log em `flashcard_reviews`. Motivo: o Anki moderno também usa FSRS, então a importação do histórico na etapa 8 pode reprocessar o revlog no mesmo modelo. Fila: vencidos, depois novos (limite diário configurável, padrão 20), sem repetir o par cartão/direção antes do vencimento. Modo livre não altera a agenda a menos que o aluno classifique.
- Não exigir migração do histórico para usar o módulo. No final, estudar mapeamento de GUID/card template/direção do Anki; não prometer equivalência de agendamento. Importação futura deve ter backup, dry-run, contagem de não mapeados, validação e aprovação explícita.

## Aceite

Importar TSV fictício com EN/PT invertíveis, aspas, HTML e áudio antigo; textos preservados; ambos os lados têm áudio novo; revisão simples persiste no SQLite; regenerar voz não perde identidade; offline. Testar sem acessar banco ou histórico real do Anki.
