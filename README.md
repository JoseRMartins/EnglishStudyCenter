# English Study Center — pacote de especificação v1.1

Este repositório contém especificações, não a aplicação pronta. O Claude Code implementará o sistema diretamente no PC.

## Como começar

1. Extraia o ZIP em uma pasta de trabalho (`C:\GithubProjetos\EnglishStudyCenter`).
2. Abra a pasta na aba **Code** do Claude Desktop, em sessão local com acesso ao terminal.
3. Envie: `Leia CLAUDE.md e docs/ROADMAP.md. Execute somente a etapa 0. Verifique as ferramentas existentes, instale somente o necessário e reporte os testes. Não avance para outra etapa sem minha solicitação.`
4. As fontes já foram copiadas em 02/12/2026: `sources/books/W2|W4/<capítulo>/Lessons_XX-YY.txt` (+ `Grammar_w4.txt` e os `*_Grammar_Completo.docx`), `sources/anki/` (CSV, listas de frases e `.apkg`) e `sources/grammar/` (`grade_gramatica_inglesa.txt`, `dificuldades recorrentes.txt`). Sem áudio da Wizard. Não é necessário fornecer mais nada para iniciar os testes.

## Documentos

| Arquivo | Finalidade |
|---|---|
| `CLAUDE.md` | Regras gerais do agente e decisões fixas |
| `docs/ARCHITECTURE.md` | Estrutura de pastas, Flask, SQLite, rotas e publicação |
| `docs/CONTENT_FORMAT.md` | Contratos JSON e referências de mídia |
| `docs/AUDIO.md` | Kokoro ONNX, CPU, lote e qualidade |
| `docs/ROADMAP.md` | Sequência de desenvolvimento com critérios de aceite |
| `docs/modules/GUIDED_AUDIO.md` | Professor por áudio, inspirado no Catch Up |
| `docs/modules/INTERACTIVE_PRACTICE.md` | Exercícios variados, inspirado no Wiz.me |
| `docs/modules/FLASHCARDS.md` | Cartões bilíngues, estilo Anki |
| `docs/modules/GRAMMAR_LAB.md` | Exercícios da grade gramatical |
| `schemas/*.schema.json` | JSON Schema Draft 2020-12, contratos normativos |
| `examples/*.json` | Quatro exemplos de conteúdo, fictícios, sem mídia pronta |
| `references/*.md` | Auditorias originais preservadas, apenas para referência pedagógica |

## Escopo

Uma aplicação Flask local com quatro módulos independentes. O Claude gera/atualiza conteúdos no sistema de arquivos; a aplicação só executa conteúdos já preparados. Nenhum áudio original da Wizard. Não haverá geração de áudio, chamada a IA ou serviço externo durante o estudo. O download inicial de ferramentas e pesos pode exigir Internet; o Claude Desktop pode usar serviços da Anthropic durante o desenvolvimento. Isso não integra uma API de IA ao programa de estudo.

Vozes, motor e G2P foram testados e aprovados pelo usuário em 02/12/2026 (`docs/STATUS.md`). As regras de armazenamento, formatos de exercício, agendamento FSRS dos cartões e ordem de implementação são decisões de projeto desta v1.1. Ajustes nesses pontos devem preservar as decisões fixas. A síntese foi testada fora do Windows do usuário; a etapa 0 repete o teste no PC alvo.

## Verificação do pacote

Os cinco JSON Schemas foram verificados e os quatro exemplos passaram na validação Draft 2020-12; casos negativos de campos obrigatórios, propriedades extras e listening sem áudio também foram rejeitados. Validação semântica, execução Flask, áudio e testes Windows ainda são tarefas de implementação. Referência para instruções de projeto do Claude Code: https://code.claude.com/docs/en/how-claude-code-works.
