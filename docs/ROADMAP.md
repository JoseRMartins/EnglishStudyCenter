# Ordem de desenvolvimento — executar uma etapa por solicitação

As etapas constroem os motores. O conteúdo real é gerado depois, capítulo a capítulo, a pedido do usuário (`CLAUDE.md`, "Geração por capítulo"). Nas etapas 3 a 5 o piloto é um único capítulo indicado pelo usuário; nunca gerar o livro inteiro.

| Etapa | Entrega | Critério de aceite antes de avançar |
|---|---|---|
| 0. Ambiente | `doctor`, setup, Python 3.12/venv, Flask, SQLite, dependências mínimas, FFmpeg, Kokoro ONNX CPU, vozes/modelos, locks e STATUS | Smoke test web e síntese EN/PT offline com as vozes já aprovadas (`docs/STATUS.md`); `pip check`, sem torch; usuário confirma que o som no Windows bate com o teste; registrar tempo/RAM sem prometer velocidade. |
| 1. Núcleo | Factory Flask, home 4 módulos, rotas, catálogo, SQLite/migrações, paths seguros, validador draft/ready, `publish` por build + ponteiro, `build_lexicon`, `start.bat` | Home funciona offline; quatro áreas vazias; exemplos validam estruturalmente; fixtures rejeitam conteúdo inválido; rollback testado; não carregar TTS no web. |
| 2. Áudio em lote | CLI, presets, `en_any`, `pron`, loudnorm, geração MP3, índice/hash, retomada, `review.html` | Lote de teste EN/PT, "I read the news yesterday" com `pron` sai /ɹˈɛd/, repetir pula itens válidos; alteração de texto/voz regenera só o necessário; arquivo faltante impede publicação. |
| 3. Guided Audio | Player de eventos e uma lição piloto do capítulo indicado pelo usuário; comando de geração por capítulo (`Gerar capítulo N do W2/W4`) | Áudio sem tela, pausas, modelo, navegação, sem sobreposição; validar piloto de TXT real se disponível, senão fixture fictícia. |
| 4. Interactive Practice | Motor de exercícios e seção por lição | Todos os tipos do contrato com testes de correção/reveal/skip; feedback e áudio; sessão piloto. |
| 5. Flashcards | Importador por capítulo dos CSV `PT;EN` (par de arquivos → um cartão), listas de frases e campos do `.apkg`, duas faces/áudios, direção, FSRS | TSV teste, voz EN/PT, frente e verso, estado por direção, manter ID ao refazer áudio; nenhum histórico Anki importado. |
| 6. Grammar Lab | Grade ordenada, seções por subtema e motor compartilhado | Exercícios de um tópico real ou fixture; validar alvo, corrigir, regenerar isoladamente. |
| 7. Consolidação | Teste ponta a ponta, UX, uso CPU/RAM, documentação operacional e backup | 4 módulos funcionais sem Internet; atualizar um pacote sem afetar outros; navegador sem erros; fluxo completo de estudo e inicialização. |
| 8. Histórico Anki (última) | Planejar e implementar importação do histórico só após aprovação | Backup SQLite/Anki, dry-run, mapa de notas/cards/direção, contagem de mapeados e divergências, migração reversível; só aplicar após autorização. |

## Comandos alvo (a implementar, não existem no pacote)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m tools.doctor
.\.venv\Scripts\python.exe -m tools.validate staging/guided_audio/w4-l061-062 --draft
.\.venv\Scripts\python.exe -m tools.audio_batch staging/guided_audio/w4-l061-062
.\.venv\Scripts\python.exe -m tools.validate staging/guided_audio/w4-l061-062 --ready
.\.venv\Scripts\python.exe -m tools.publish staging/guided_audio/w4-l061-062
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run.py
```

## Registro de avanço

Criar `docs/STATUS.md`: etapa, data, arquivos alterados, comandos e resultado, critérios aprovados, pendências/bloqueios e próximo passo. Não marcar como implementado aquilo que é apenas especificação. Se uma fonte real não estiver disponível, usar fixture; nunca fabricar a lição do usuário.

## Não implementar agora

Histórico importado Anki antes da etapa 8, LLM dentro da plataforma, reconhecimento de fala, TTS sob demanda, gerenciador de versões sofisticado, administração de usuários, gamificação, cloud, modelos de imagem, frameworks JS ou banco externo. Melhorias adicionais somente após uso real.
