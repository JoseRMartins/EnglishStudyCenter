# English Study Center — instruções obrigatórias ao Claude Code

## Missão

Implementar uma central local de estudos de inglês, de uso pessoal, com quatro módulos independentes e infraestrutura comum. Os materiais são descartáveis e podem ser regenerados pelo Claude; preservar o motor, as fontes e os dados pessoais que o usuário desejar conservar.

## Decisões fixas — não negociar nem substituir

- Windows 11, 8 GB RAM, CPU sem GPU.
- Python 3.12 (x64 se o Windows for x64), Flask, SQLite via `sqlite3`, HTML/CSS/JS puros, sem build.
- Um aplicativo, quatro áreas: Guided Audio (Catch Up), Interactive Practice (Wiz.me), Flashcards (Anki), Grammar Lab (grade própria).
- Kokoro-82M via `kokoro-onnx` e ONNX Runtime CPU, offline, sem PyTorch nem CUDA. G2P embutido do `kokoro-onnx` (espeak-ng) para `en-us` e `pt-br`; não instalar misaki nem spaCy. Gerar áudios em lote antes do estudo; nunca durante a execução da plataforma.
- Vozes aprovadas pelo usuário por escuta em 02/12/2026, todas masculinas. Inglês americano: `am_michael`, `am_fenrir`, `am_puck`, `am_echo`, `am_liam`, `am_eric`, `am_onyx`, `am_santa`. Português: `pm_alex` (reserva `pm_santa`). `am_adam` foi reprovada. Nenhuma outra voz sem autorização.
- O Claude não escuta áudio. Qualidade sonora só é aprovada pelo usuário, a partir da playlist de revisão (`docs/AUDIO.md`).
- Fontes do livro: `.txt` por lição, já extraídos. Nunca usar áudio original da Wizard, baixar mídias dela ou acessar seus serviços.
- Importação do histórico do Anki somente na última etapa. Importação das frases em texto está liberada na etapa Flashcards.
- Sem avaliação automática de fala, microfone obrigatório, upload de gravação, APIs externas, CDN, login, contas, nuvem ou dependência de Internet no estudo. HTTP local em loopback é permitido.

## Leitura obrigatória e prioridade

Leia `docs/ARCHITECTURE.md`, `docs/CONTENT_FORMAT.md` e `docs/ROADMAP.md` antes de codificar. Leia `docs/AUDIO.md` para tarefas de áudio. Leia `docs/DESIGN.md` antes de qualquer tarefa de tela, template ou CSS; ele é o padrão visual de todos os módulos. Para cada módulo, leia seu arquivo em `docs/modules/`, o schema correspondente e o exemplo. `references/` contém as auditorias de origem; consulte quando precisar de detalhes, sem copiar a arquitetura proprietária. As auditorias têm lacunas e não são requisitos normativos. As decisões fixas prevalecem. Divergências entre schema e documentação devem ser resolvidas explicitamente antes de publicar uma mudança; não altere unilateralmente o contrato.

## Procedimento de trabalho

1. Inspecione ambiente, arquivos existentes e etapa atual de `docs/STATUS.md`. Se não existir, crie-o. Não apague código funcional.
2. Execute só a etapa ou tarefa solicitada. Não amplie escopo sem autorização. Use terminal PowerShell; prefira `.venv` local e o executável explícito `.\.venv\Scripts\python.exe` (sem mudar a política de execução global).
3. Ao instalar ferramentas, verificar versões e PATH antes. Pedir autorização se exigir administrador, reinício, acesso externo ou alterações fora da pasta; nunca contornar permissões. Instalar só o necessário, em ambiente virtual; registrar versões efetivamente testadas. Não instalar frameworks JS, Docker, GPU ou PyTorch.
4. Separe aplicação, dados de entrada, conteúdo publicado, staging, pesos e banco. Toda lógica de exercício, reprodução e correção mora no motor, não em código gerado por lição.
5. Use IDs seguros, UTF-8, paths relativos POSIX nos JSON, `pathlib` no Python, parâmetros SQL, escapes HTML e DOM `textContent`. Não execute código de arquivos de conteúdo. Não exponha pastas arbitrárias nem habilite CORS. Servir só em `127.0.0.1`, debug/reloader desligados.
6. Gere exercícios/frases e mídias apenas para o alvo solicitado, validados pelo schema e regras semânticas. Use o vocabulário de `derived/lexicon.json` (lições já estudadas) mais o da lição ou tópico alvo; o validador lista palavras fora dele como aviso, e cada pacote pode ter no máximo 5 delas, só quando o contexto exigir. Heterônimos em leitura diferente da padrão do espeak-ng (ex.: `read` no passado) exigem `pron` no item de áudio (`docs/AUDIO.md`). Não altere a grade, textos originais dos cartões, outros módulos ou lições sem pedido. Marque exemplos novos como material derivado; não atribua ao livro o que não está nele.
7. Construa em `staging/`, valide o conjunto e gere a playlist de revisão para o usuário ouvir; publique somente depois de passar e, em pacote com vozes ou `pron` novos, depois da aprovação do usuário. Se falhar, mantenha a versão anterior. Nunca sobrescreva fontes. Não mexa em `data/` ou histórico do Anki ao renovar exercícios.
8. Rode testes relevantes, registre comandos, resultados, falhas e etapa em `docs/STATUS.md`. Não declare concluído com placeholders, áudio ausente, botões falsos ou testes não executados. Se houver um bloqueio, informe exatamente qual e como reproduzir.

## Geração por capítulo (fluxo principal de uso)

O conteúdo é gerado sob demanda, um capítulo por vez, no ritmo do estudo do usuário. Nunca gerar o livro inteiro de uma vez: custa horas de síntese neste PC e muito contexto.

Pedido típico: `Hoje vamos estudar o capítulo 5 do W2` ou `Gerar capítulo 5 do W2`.

| Livro | Capítulo N | Lições | Pasta em `sources/books/` |
|---|---|---|---|
| W2 | 1 Food & Drink, 2 Languages & Countries, 3 Personal Information & Routine, 4 Lifestyle & Weekly Planning, 5 Getting Around, 6 Studies - ideas & opinions, 7 Feelings & Professions, 8 Eating Out, 9 Going Shopping, 10 Hobbies & Traveling | 6(N-1)+1 a 6N | `W2/<nome do capítulo>/` |
| W4 | 1 a 10 | 60+6(N-1)+1 a 60+6N | `W4/W4 Cap<N> - <nome>/` |

Cada capítulo tem 3 arquivos `Lessons_XX-YY.txt`. O pedido gera, nesta ordem:

1. **Guided Audio:** 1 aula por arquivo de lições (3 por capítulo). ID `w2-c05-l25-26`.
2. **Interactive Practice:** 1 pacote por arquivo de lições (3 por capítulo). Mesmo padrão de ID.
3. **Flashcards:** 1 baralho com as frases do capítulo, das fontes de `sources/anki/` daquele capítulo (`docs/modules/FLASHCARDS.md`). ID `w2-c05`.

Regras:
- Ler só os arquivos do capítulo alvo, `derived/lexicon.json`, a especificação do módulo e o STATUS. Não abrir outros capítulos nem `references/` sem necessidade.
- Vocabulário permitido: lições até o fim do capítulo alvo (W2 inteiro conta como anterior ao W4). Palavras de capítulos futuros contam como "fora do léxico".
- Pacote já publicado não é refeito, a menos que o usuário peça para regenerar.
- Um único `audio_batch` para os pacotes do capítulo e um único `review.html` do capítulo. Antes de sintetizar, informar quantos clipes novos e a estimativa de tempo (RTF medido no STATUS).
- Publicar os pacotes do capítulo só depois da aprovação do usuário no `review.html` quando houver voz, `pron` ou instrução PT nova; senão, publicar após `validate --ready`.
- Registrar no STATUS a tabela de capítulos gerados (livro, capítulo, data, pacotes, clipes, tempo de síntese).

**Grammar Lab fica fora desse fluxo.** Ele segue a grade, não os capítulos: `Gerar Grammar Lab do tópico 4.2.1`.

## Outros pedidos de geração

- `Gerar Guided Audio para sources/books/W4/Lessons_61-62.txt` → ler especificação e fonte, produzir somente o pacote desse módulo, sintetizar e validar.
- `Gerar Interactive Practice para a mesma lição` → material independente, escopo idêntico, sem duplicar a experiência oral sequencial.
- `Importar este export do Anki e refazer a voz` → mapear campos, manter as frases, gerar os dois áudios, validar, publicar.
- `Renovar exercícios do tópico X de Grammar Lab` → respeitar ordem/limites da grade, gerar novas frases, validar, publicar.

## Critério geral de pronto

Aplicação local abre com os quatro módulos, funciona sem rede e sem carregar o modelo de voz, navegação e correção funcionam, áudios prontos reproduzem corretamente, dados são validados, substituição de uma sessão não rompe outras, arquivos originais permanecem intactos. Os testes precisam comprovar cada etapa antes de avançar.
