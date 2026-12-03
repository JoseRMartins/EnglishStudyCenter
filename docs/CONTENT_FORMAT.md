# Contrato de conteúdo JSON — v1

Os quatro schemas em `schemas/` são normativos (Draft 2020-12). Os exemplos em `examples/` são fictícios, validados estruturalmente, não são material publicado. O schema `common.schema.json` é compartilhado; carregar os cinco schemas no registry local do `jsonschema`, sem resolver URLs pela rede. Seus `$id` são identificadores, não recursos a baixar.

## Envelope comum

| Campo | Regra |
|---|---|
| `schema_version` | 1 |
| `module` | `guided_audio`, `interactive_practice`, `flashcards`, `grammar_lab` |
| `id` | ID estável do pacote, único por módulo; minúsculas ASCII, números, hífen, underscore |
| `revision` | inteiro >=1; incrementar ao mudar conteúdo pedagógico |
| `title` | título exibido |
| `source` | `kind`, `file` relativo a sources/, `scope` descrevendo lição/tópico/baralho, `sha256` real da fonte |
| `audio` | dicionário ID → `{text, lang, voice, pron?, gloss?}`; `lang` = `en-US` ou `pt-BR`; `voice` = preset (`en_teacher`, `pt_teacher`, `en_any`, `en_mix`) ou voz aprovada pelo nome; `pron` opcional, palavra → fonemas (`docs/AUDIO.md`); `gloss` opcional, significado em pt-BR de um clipe em inglês (obrigatório em `model`/`answer` do Guided Audio) |

Áudio referenciado sempre por ID, nunca URL ou Base64. `audio/<id>.mp3` é derivado. `image` opcional no estímulo: `{file,alt}`, caminho `images/...` dentro do pacote. O mapa `audio` contém somente itens usados. `source.file` deve estar na pasta apropriada ao módulo; exemplos usam hash ilustrativo de zeros, rejeitado para publicação.

## Módulos

| Módulo | Estrutura específica |
|---|---|
| Guided Audio | `objectives[]`, `blocks[]` → `tracks[]` (`id`, `title`, `action?`, `events`) → `events[]`: play (`audio_id`, `role`), pause (`seconds`: número ou `"auto"`). `action` opcional: o verbo da tarefa mostrado em vermelho no rótulo do player ("Ouça e repita"); sem ele, vale o texto antes de ":" no título. |
| Interactive Practice | `objectives[]`, `sections[]` → `exercises[]`. |
| Flashcards | `cards[]`: `id`, `en`, `pt`, `audio_en`, `audio_pt`, `tags[]`. |
| Grammar Lab | `topic` (`id`, `code` da grade, `order`, `name`, `subtopics[]`), `reference` opcional (`rule` + `examples` e/ou `doc_url`), `sections[]` → `exercises[]`. |

Todos usam IDs únicos dentro do pacote para itens navegáveis (blocos, tracks, seções, exercícios ou cartões). Sequência = ordem dos arrays; nunca ordenar alfabeticamente. Objetivos e subtemas referenciam o conteúdo efetivamente fornecido.

## Motor compartilhado de exercícios

Campos comuns: `id`, `type`, `instruction`, `prompt`, `explanation` (feedback PT-BR), `stimulus` opcional (`text`, `audio_id`, `image`), `feedback_audio_id` opcional, `targets[]` (tópicos/objetivos). Tipos e payload:

| Tipo | Campos próprios | `answer` recebido |
|---|---|---|
| `multiple_choice`, `fill_blank_choice`, `listen_choice`, `reading_choice` | `options[]` com `{id,text}`, `correct_option_id` | string ID |
| `fill_blank_text`, `dictation`, `translation`, `transform`, `error_correction` | `accepted_answers[]`, `model_answer` | string |
| `order_tokens` | `tokens[]` com `{id,text}`, `accepted_orders[][]` | array de IDs |
| `match_pairs` | `left[]`, `right[]` com `{id,text}`, `pairs[]` com `{left_id,right_id}` | objeto de IDs esquerda → direita |
| `open_response` | `model_answer`, `criteria[]` | string; sempre `review`, não pontuar |

`fill_blank_*`: exatamente uma marca `___` no prompt; múltiplas lacunas tornam-se itens distintos no MVP. `listen_choice` e `dictation` exigem áudio de estímulo e não exibem transcrição antes do feedback. `reading_choice` exige `stimulus.text`. `order_tokens` aceita ordem(s) explícita(s), IDs distinguem palavras repetidas. `match_pairs` exige bijeção. Imagem pode acompanhar questões de escolha/associação quando necessário; não criar imagem sem utilidade pedagógica.

## Correção

- Alternativas por ID, associação por mapa, ordenação pela sequência de IDs. Embaralhar apresentação, nunca o gabarito. Não depender de drag-and-drop: permitir clique/teclado.
- Digitação: Unicode NFC, `casefold`, trim, reduzir espaços consecutivos, equivaler apóstrofo curvo a reto, tolerar apenas pontuação final `.?!` por padrão. Não remover diacríticos, palavras, ordem ou diferenças de contração. Incluir contrações e outras variantes legítimas em `accepted_answers` quando aplicável; modelo também deve constar. Se pontuação/capitalização for o objetivo, não usar esse tipo no MVP sem modo de comparação explícito.
- Traduções têm múltiplas formas válidas. Fora da lista, retornar `review` (comparar manualmente), não afirmar incorreção linguística; mesmo para outras respostas abertas, preferir `review` se o exercício admite alternativas que não podem ser enumeradas. `incorrect` somente em questões fechadas/controladas cujo conjunto de respostas é definido. Mostrar explicação e modelo após checagem; `reveal` não conta acerto. Não usar fuzzy matching, LLM, regex indiscriminada ou notas falsas.
- Contabilizar certos, errados, pulados e revisão manual separados. Primeira tentativa e retentativas separadas; nota objetiva = certos / (certos + errados) quando denominador >0. Exibir cobertura respondida à parte.

## Validação semântica adicional ao schema

1. IDs e referências resolvem, não duplicam; arrays não vazios; `targets` existem nos objetivos (texto exato) ou subtemas. IDs sem traversal e nomes de arquivos seguros no Windows; rejeitar nomes reservados como `con`, `nul`, `com1`.
2. Fonte existe, hash corresponde; texto não vazio; áudio de cartão corresponde exatamente à frase e ao idioma de cada lado. Preset corresponde ao idioma. Gabaritos existentes, opções diferentes, alternativas plausíveis; modelo presente em `accepted_answers` após normalização. Ordenações e associações usam todos IDs uma vez. Rejeitar mídias órfãs ou sem referência no JSON (índice fora do mapa).
3. No Guided Audio, cada evento `cue` que pede resposta tem uma pausa e um `answer` posterior; a repetição de `model` pode ser seguida de pausa e novo `model`; repetir/instruir são eventos explícitos; não concatenar idiomas. A sequência de um track não começa nem termina com pausa. Permitir repetição só quando intencional.
4. `--draft`: schema, referências, fonte, imagens; MP3 pode faltar. `--ready`: inclui `audio_build.json` e MP3 válidos, correspondência de hashes e encoding (via AUDIO.md). Pacote sem fala pode ter `audio:{}` e `assets:{}`.
5. Vocabulário: palavras fora de `derived/lexicon.json` e do vocabulário da fonte alvo geram aviso; mais de 5 por pacote bloqueia `--draft`. Heterônimos de `config/heteronyms.json` sem `pron` geram aviso.
6. Conferência pedagógica pelo Claude: língua natural, coerência de traduções, sem tópicos fora da lição, cobertura adequada, sem perguntas ambíguas, sem repetição mecânica entre seções (exceto treino deliberado). Regenerar em staging e publicar após validação.
