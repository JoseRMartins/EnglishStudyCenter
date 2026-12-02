# Arquitetura técnica v1

## 1. Estratégia

Monólito modular local, um processo Flask, SQLite para estado do aluno, JSON para conteúdo regenerável e arquivos MP3 para áudio. Jinja entrega páginas; JavaScript puro executa as interações. Não usar SPA com framework, ORM, serviços em background ou build. A aula e a central de exercícios são áreas separadas, não fases obrigatórias da mesma sessão.

```
EnglishStudyCenter/
├── CLAUDE.md
├── README.md
├── docs/                        # especificações e STATUS.md
├── references/                  # auditorias originais
├── schemas/                     # contratos JSON
├── examples/                    # dados de teste, não publicados
├── run.py                       # ponto de entrada; chama create_app()
├── requirements.txt             # dependências web + validação fixadas após teste
├── requirements-audio.txt       # dependências da ferramenta offline, fixadas
├── requirements-dev.txt         # pytest e ferramentas de teste opcionais
├── .gitignore
├── .venv/                       # ambiente Python 3.12
├── app/
│   ├── __init__.py              # factory e configuração
│   ├── db.py                    # SQLite e migrações
│   ├── catalog.py               # leitura de pacotes válidos
│   ├── grading.py               # correção objetiva compartilhada
│   ├── modules/
│   │   ├── guided_audio.py
│   │   ├── interactive_practice.py
│   │   ├── flashcards.py
│   │   └── grammar_lab.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── home.html
│   │   ├── guided_audio/
│   │   ├── interactive_practice/
│   │   ├── flashcards/
│   │   └── grammar_lab/
│   └── static/
│       ├── css/app.css
│       └── js/                  # common, player, exercises, flashcards
├── tools/
│   ├── __init__.py
│   ├── doctor.py                # ambiente e dependências
│   ├── validate.py              # schema + semântica + mídia
│   ├── audio_batch.py           # Kokoro; somente CLI
│   ├── publish.py               # staging → content com rollback
│   ├── import_anki.py           # CSV/TSV de texto até a etapa final
│   └── build_lexicon.py         # sources/books → derived/lexicon.json
├── config/
│   ├── audio.json               # presets → vozes aprovadas, caminhos locais
│   └── heteronyms.json          # palavras de pronúncia ambígua
├── models/kokoro/               # pesos + licenças e hashes
├── sources/
│   ├── books/                   # .txt, um por lição
│   ├── anki/                    # exportações originais
│   └── grammar/                 # grade e capítulos originais
├── staging/<module>/<id>/       # pacotes em construção
├── content/
│   └── <module>/<id>/
│       ├── current.json         # {"build": "<nome>", "revision": N}
│       └── builds/<nome>/       # content.json, audio_build.json, audio/, images/
├── derived/
│   └── lexicon.json             # vocabulário das lições, gerado por tools/build_lexicon.py
├── data/
│   ├── study.sqlite3
│   └── backups/                 # backup SQLite quando necessário
├── tests/                       # unitários e integração Flask
└── start.bat                    # duplo clique: inicia o servidor e abre o navegador
```

Somente os arquivos de especificação, exemplos e referências são entregues nesta fase. O Claude cria o restante. `run.py` importa `create_app` de `app/__init__.py`.

## 2. Fluxo e isolamento

```
TXT do livro / export Anki / grade
          │ Claude (geração de conteúdo)
          ▼
staging: content.json + imagens locais
          │ validate --draft → audio_batch → validate --ready
          ▼
publish (servidor rodando; nova pasta de build + troca de ponteiro)
          ▼
content: JSON + MP3 + índice de áudio
          │ Flask / leitura
          ▼
Navegador local  ↔  SQLite (estado, respostas e cartões)
```

- Não importar `kokoro_onnx`, `onnxruntime`, `soundfile` ou carregar pesos em `app/` nem na inicialização web. A CLI de áudio é um processo separado, encerrado ao terminar.
- Conteúdo em disco é fonte de verdade; não duplicar JSON no SQLite. Ler catálogo por diretórios; cache leve opcional, invalidado no reinício. Pacotes inválidos são sinalizados, não derrubam a home. Sem carregar todos os exercícios ou áudios na memória.
- `content.json` e `audio_build.json` ficam fora de static. Servir somente mídia publicada por rota específica. Projetar um exercício/track por vez e não enviar gabarito antes de corrigir (não é mecanismo antitrapaça, apenas evita spoilers).
- `sources/` nunca é publicado nem alterado. `staging/` não é servido. Imagens opcionais, originais/licenciadas ou SVG simples local; não instalar modelo de imagem.
- Para publicar sem parar o servidor: copiar o pacote validado de staging para uma pasta nova `content/<module>/<id>/builds/<AAAAMMDD-HHMMSS>/`, validar o destino e só então gravar `current.json` por arquivo temporário + `os.replace` (atômico no mesmo volume). O catálogo lê `current.json` a cada request. Builds nunca são sobrescritos, então um MP3 em reprodução nunca fica preso a uma pasta sendo trocada (problema real no Windows). Rollback = apontar `current.json` para o build anterior. Manter os dois últimos builds; apagar os mais antigos só com pedido do usuário. Nunca excluir fontes nem banco.
- Revisão de conteúdo: cada regeneração didática aumenta `revision`; manter ID do pacote. Alteração só de áudio mantém `revision` e gera novo build. `revision` é pedagógica; build é físico. Geração de novos exercícios não reutiliza IDs de itens que mudaram de significado. Estado antigo fica separado por revisão; cartões têm identidade própria.

## 3. Rotas mínimas (contrato interno HTTP local)

| Método e rota | Uso |
|---|---|
| GET `/` | Quatro módulos, contagem de pacotes, sem carregar modelos |
| GET `/m/<module>` | Catálogo do módulo |
| GET `/m/<module>/<package_id>` | Página de estudo do pacote, revisão atual |
| GET `/api/m/<module>/<package_id>/items/<item_id>` | Item público, sem solução antecipada; track ou cartão conforme módulo |
| POST `/api/m/<module>/<package_id>/check` | Correção de exercício; corpo `{revision,item_id,answer}`; retorna estado, modelo, explicação, áudio de feedback se houver |
| POST `/api/m/<module>/<package_id>/reveal` | Solução solicitada ou verso do cartão; não registra acerto |
| POST `/api/m/<module>/<package_id>/progress` | Salva posição/conclusão; não declara domínio |
| POST `/api/m/flashcards/<package_id>/rate` | `{revision,card_id,direction,rating}`; atualiza revisão local |
| GET `/media/<module>/<package_id>/audio/<audio_id>.mp3` | MP3 cadastrado, suporta Range |
| GET `/media/<module>/<package_id>/images/<filename>` | Imagem referenciada e permitida |

Módulos válidos: `guided_audio`, `interactive_practice`, `flashcards`, `grammar_lab`. Pacote não encontrado: 404. Revisão antiga: 409 e instrução de recarregar. Resposta malformada: 400; sem gabarito indevido. `check` só para os dois módulos de exercício. Guided Audio pode receber a sequência completa de eventos, mas não exibir respostas antecipadas. Flashcards envia frente primeiro e verso em `reveal`; modo contínuo pode pré-carregar o próximo áudio, não exibi-lo. A rota de catálogo não deve revelar fontes fora do pacote.

## 4. SQLite mínimo

Usar conexões por request, `PRAGMA foreign_keys=ON`, transações curtas, `busy_timeout` e migrações numeradas via `PRAGMA user_version`. WAL opcional em disco local; não copiar SQLite aberto pelo filesystem: usar `sqlite3.Connection.backup`. Datas UTC ISO 8601.

| Tabela | Campos essenciais |
|---|---|
| `progress` | `module, package_id, revision` (PK composta), `position_json, completed, updated_at` |
| `attempts` | `id` PK, `module, package_id, revision, item_id, answer_json, result` (`correct/incorrect/review/revealed/skipped`), `created_at` |
| `flashcard_state` | `package_id, card_id, direction` (PK composta), `due_at, fsrs_card_json, review_count, updated_at` |
| `flashcard_reviews` | `id` PK, `package_id, card_id, direction, rating, reviewed_at, fsrs_log_json` |
| `settings` | `key` PK, `value_json` |

Dados de `progress` por revisão; `attempts` nunca contam autoavaliação como acerto. Flashcards preservam IDs quando as frases permanecem iguais; alteração de uma frase exige novo ID ou reset explícito. Regenerar voz não altera a identidade. Não implementar migração do histórico Anki antes do final. Não fazer reset automático de banco nem apagar tabelas ao reiniciar.

## 5. Interface e desempenho

- Home com quatro cards grandes. Cada módulo tem catálogo próprio, voltar à home e tela de estudo independente. Sem obrigar sequência entre módulos.
- Desktop responsivo, teclado, foco visível, contraste, botões claros. JS em módulos/arquivos locais, CSS local, fontes do sistema; sem CDN.
- Um player HTMLAudioElement ativo por vez, preload limitado (`metadata`/próximo item), sem baixar todos os áudios. Sem autoplay antes do clique do aluno.
- `debug=False`, `use_reloader=False`, bind `127.0.0.1:8000` (porta configurável). Servidor Flask embutido suficiente para uso pessoal local; não expor à LAN/Internet.
- Restringir Host e Origin de mutações a loopback esperado, exigir JSON em POST, sem CORS e sem código remoto. Validar IDs, resolução de paths e extensão; impedir traversal inclusive symlinks/junctions fora da raiz. Limitar tamanho de payload; renderizar conteúdo como texto, nunca HTML bruto.
- Instalação é feita pelo Claude na etapa 0, pelo terminal. `start.bat` apenas inicia a aplicação e abre `http://127.0.0.1:8000`, sem instalar dependências nem gerar áudio. `.bat` evita a política de execução do PowerShell, que bloqueia `.ps1` por duplo clique. `.gitignore`: `.venv/`, `models/`, `sources/`, `content/`, `staging/`, `data/`, caches e arquivos temporários. Git local opcional e sem envio remoto.
