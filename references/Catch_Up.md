# Auditoria da plataforma de estudos de inglês — Catch Up Sessions

> Auditoria realizada em 01/12/2026 a partir da sessão aberta em `https://me.wizard.com.br/catchup/`, com navegação, leitura do DOM, do estado carregado no front-end (React) e das requisições de rede. Nenhuma resposta foi enviada para correção no servidor, nenhum áudio foi gravado e nenhum formulário foi submetido. Detalhes de cobertura e de risco residual na seção 19.

---

## 1. Resumo executivo

**Identificação.** A aplicação se apresenta como **"CATCH UP SESSIONS"**, roda em `me.wizard.com.br/catchup/` e se refere a si mesma, dentro das lições, como **Wiz.tab** ("come back to Wiz.tab") [E019, E043]. Ela integra um ecossistema maior: livro impresso do aluno (*book*), *Workbook*, professor em sala, o app **Wiz.me** ("your personal assistant") e a caneta **Wiz.pen** [E021, E022, E025]. O conteúdo é marcado como compartilhado entre produtos (`NEW W4`, `Teens 4`, `Teens 4 HA`) [E042].

**Propósito.** É um player de aulas guiadas por áudio, usado em sala de aula junto do livro. Cada lição é uma sequência linear de blocos; cada bloco usa um *template* de tela; cada tela reproduz instruções gravadas e itens de prática oral. O aluno escuta, repete, traduz oralmente do português para o inglês, faz substituições e transformações de frases, e em pontos definidos pausa o áudio para trabalhar no livro, no caderno ou com o professor.

**Lógica de aprendizagem (síntese).**
- Hierarquia: **Curso/Livro → Batch (unidade temática) → Lição → Bloco (seção) → Item** [E001, E007, E009].
- Dois livros acessíveis: **NEW W2** (Lessons 1–60) e **NEW W4** (Lessons 61–120), cada um com 10 batches de 6 lições + 1 Review, mais uma lição de abertura [E001, E030].
- Quatro tipos de lição declarados no dado (`lType`): **Input**, **Output**, **Review**, **Recall** [E041].
- Input apresenta material novo em quatro seções fixas (Verbs → New Words → Useful Phrases → Grammar) e fecha com aplicação (Real Life, Check it Out!). Output recicla o material com diálogos, perguntas pessoais e drills de transformação. Review consolida o batch inteiro sem consulta ao livro [E010, E025, E023].
- Método dominante, confirmado pelos próprios textos de instrução: **drills orais audiolinguais** (repetição, tradução oral PT→EN, substituição e transformação), com **recuperação ativa** recorrente e **retirada gradual do português** ao longo do curso [E013, E015, E028, E031].
- Não há bloqueio de lições, pré-requisitos impostos, adaptação por desempenho nem repetição espaçada com agendamento no escopo inspecionado [E007, E036].

**Cobertura real.** Estrutura de navegação, catálogo de batches e catálogo de templates do front-end: completos. Conteúdo de lições: 8 de 71 lições do NEW W4 e 2 de 71 do NEW W2 inspecionadas em profundidade (amostra intencional cobrindo os quatro tipos de lição, início e fim do curso). Esta auditoria **não é completa** quanto ao inventário de conteúdo de cada lição (seção 19).

---

## 2. Mapa completo do site

### 2.1. Rotas do front-end (SPA com hash routing)

Extraídas do bundle `static/js/main.6447d73c.chunk.js` [E005]. Prefixo real: `https://me.wizard.com.br/catchup/#/catchup`.

| Rota | Função | Área superior | Status |
|---|---|---|---|
| `/classes/list` | Página inicial: seletor de livro, progresso, cartões de batches | Raiz | Concluído |
| `/lessonsList` | Lista de lições do batch escolhido | Home | Concluído |
| `/catchupId/:catchupId/lesson/:lessonId/:block` | Player da lição (bloco = índice 0-based) | Lições | Concluído (amostra) |
| `/login`, `/new_login`, `/login_callback` | Autenticação | — | Não inspecionado (sessão já autenticada) |
| `/protected` | Rota protegida genérica | — | Não inspecionado |
| `/embeddable/home/:jwt`, `/embeddable/lesson/:jwt`, `/embeddable/catchupId/:catchupId/lesson/:lessonId/:block`, `/embeddable/lessonsList`, `/embeddable/classes/list` | Versões incorporáveis (embed) das mesmas telas, autenticadas por token na URL | — | Não inspecionado (exigiria token) |
| `/error_page` | Página de erro | — | Não inspecionado |

Observação: em todas as lições abertas, `catchupId` foi `1`, tanto no NEW W4 quanto no NEW W2 [E044].

### 2.2. Elementos globais de navegação

| Elemento | Comportamento observado | Evidência |
|---|---|---|
| **Change course** (cabeçalho) | Abre modal "Selecione o curso abaixo" com uma única opção: **Inglês** → "Acessar curso". Troca o *idioma*, não o livro | E003 |
| **FAQ** | Abre em nova aba `franquias.wizard.com.br/wiz-tab` ("Base de Conhecimento - Wiz.tab"): procedimento para bugs no app de tablet | E004 |
| **Logout** | Encerra sessão (não acionado) | — |
| Seletor **NEW W4 ▾** | Dropdown "Courses": NEW W2, NEW W4. Troca o livro ativo | E002 |
| Barra de progresso | "2 lessons completed" (W4); "You haven't finished any lessons" (W2) | E001, E030 |
| Cartões de batch | Capa, título, "Welcome Lesson"/"Useful Language" (só no 1º), "Lessons X to Y", "Review N", **Start Now** | E001 |
| Breadcrumb na lista de lições | `Home > Lessons` | E007 |
| **Back** (no player) | Volta para `/classes/list` | E008 |

### 2.3. Inventário de páginas/estados

| Nome | Caminho | Função | Tipo de conteúdo | Status de inspeção |
|---|---|---|---|---|
| Home NEW W4 | `/classes/list` (livro W4) | Escolher batch | 10 cartões | Concluído |
| Home NEW W2 | `/classes/list` (livro W2) | Escolher batch | 10 cartões | Concluído |
| Lista do batch "My House & My Routine" | `/lessonsList` | Escolher lição | 8 cartões | Concluído |
| Lista do batch "Food & Drink" | `/lessonsList` | Escolher lição | 8 cartões | Concluído |
| Listas dos outros 18 batches | `/lessonsList` | — | — | Não aberto (estrutura idêntica inferida pelos cartões da Home) |
| Player — 10 lições | `/catchupId/1/lesson/{id}/{block}` | Estudo | Blocos | Concluído (ver 19) |
| Player — 132 lições restantes | idem | — | — | Pendente |
| Modal Change course | Home | Trocar idioma | Modal | Concluído |
| Base de conhecimento | externo | Suporte | Texto | Concluído (só leitura) |

---

## 3. Arquitetura pedagógica e hierarquia dos materiais

### 3.1. Árvore real

```
Catch Up Sessions (idioma: Inglês)
├── NEW W2  (bookId 23 · 71 lições)
│   ├── Batch 1  Food & Drink ........................ Useful Language · Lessons 1–6 · Review 1
│   ├── Batch 2  Languages & Countries ............... Lessons 7–12 · Review 2
│   ├── Batch 3  Personal Information & Routine ...... Lessons 13–18 · Review 3
│   ├── Batch 4  Lifestyle & Weekly Planning ......... Lessons 19–24 · Review 4
│   ├── Batch 5  Getting Around ...................... Lessons 25–30 · Review 5
│   ├── Batch 6  Studies, Ideas, & Opinions .......... Lessons 31–36 · Review 6
│   ├── Batch 7  Health, Feelings, & Professions ..... Lessons 37–42 · Review 7
│   ├── Batch 8  Eating Out .......................... Lessons 43–48 · Review 8
│   ├── Batch 9  Going Shopping ...................... Lessons 49–54 · Review 9
│   └── Batch 10 Hobbies & Traveling ................. Lessons 55–60 · Review 10
└── NEW W4  (bookId 30 · 71 lições)
    ├── Batch 1  My House & My Routine ............... Welcome Lesson · Lessons 61–66 · Review 1
    ├── Batch 2  My Story ............................ Lessons 67–72 · Review 2
    ├── Batch 3  Hobbies & Entertainment ............. Lessons 73–78 · Review 3
    ├── Batch 4  My Last Vacation .................... Lessons 79–84 · Review 4
    ├── Batch 5  My Past Experiences ................. Lessons 85–90 · Review 5
    ├── Batch 6  Lifestyle ........................... Lessons 91–96 · Review 6
    ├── Batch 7  Describing People ................... Lessons 97–102 · Review 7
    ├── Batch 8  Choices ............................. Lessons 103–108 · Review 8
    ├── Batch 9  Life Goals .......................... Lessons 109–114 · Review 9
    └── Batch 10 My Future Plans ..................... Lessons 115–120 · Review 10

Lição  (lType: Input | Output | Review | Recall)
└── Bloco  (num · section · subSection · template · complement)
    └── Item  (type: instruction | drill | translation · en · pt · sound · duration)
```

Fontes: [E001, E030, E044]. A contagem 71 = 1 lição de abertura + 60 lições + 10 Reviews, confirmada pelo parâmetro `totalLessons=71` nas requisições de progresso dos dois livros [E044].

### 3.2. Nomenclatura

- **Batch** é o nome interno da unidade temática: aparece nas instruções ("what we've covered so far in this batch") e no texto alternativo das capas ("Batch Cover") [E024, E001].
- A numeração das lições é **contínua entre livros**: W2 vai de 1 a 60, W4 de 61 a 120. Isso indica que W2 e W4 formam uma trilha única de 120 lições [E001, E030]. Livros "W1" e "W3" não aparecem nesta conta; os nomes sugerem que existam no produto, mas isso é **não verificado**.
- **Section** e **subSection** dão nome aos blocos no menu lateral do player ("Verbs / verbs reading", "Drilling practice / Change into negative.") [E008, E010].

### 3.3. Entidades no mesmo nível e dependências

- Lições dentro de um batch são irmãs e listadas em ordem numérica; o Review é a 8ª (ou 7ª) entrada da lista [E007].
- A lição de abertura existe apenas no 1º batch de cada livro (Welcome Lesson no W4; Useful Language no W2) [E001, E030].
- Conteúdo é compartilhado entre lições por **reaparição literal**: frases de Lesson 61 reaparecem em Lesson 64 ("Remember"), em Lesson 63 ("Self-assessment") e no Review 1 ("Pinpoint") [E025, E027, E024]. Não há tabela de vocabulário reutilizável exposta; a reutilização é feita por cópia no conteúdo de cada lição (inferência forte).
- O campo `characters` de cada instrução lista produtos que compartilham aquele áudio/texto (`NEW W4`, `Teens 4`, `Teens 4 HA`), sinal de um repositório de conteúdo multi-produto [E042].

---

## 4. Níveis, fases e etapas de aprendizagem

### 4.1. Tabela comparativa dos tipos de lição

| Tipo (`lType`) | Exemplo inspecionado | Nº de blocos | Função | Seções características |
|---|---|---|---|---|
| **Recall** | Welcome Lesson (W4), Useful Language (W2) | 17 / 11 | Abertura do livro; apresenta os batches e recupera linguagem prévia | Introduction, Conversation Practice, Welcome Game, Class Preparation; Useful Language (W2) |
| **Input** | Lessons 61, 63, 117 (W4); Lesson 1 (W2) | 21 / 20 / 16 / 25 | Apresentar material novo e drilá-lo | Verbs, New Words, Useful Phrases, Grammar, Real Life, Check it Out!, Homework |
| **Output** | Lessons 62, 64 (W4) | 19 / 12 | Reativar e produzir com o material das lições anteriores | Remember, Read & Role-Play / Listen & Number, Drilling practice, Questions / Speak Right Now, There and Around, Unlock, Homework |
| **Review** | Review 1, Review 10 (W4) | 19 / 24 | Consolidar o batch sem o livro | Review Game, Pinpoint, Practice, Self-assessment, Written Part, There and Around (Review), Homework |

[E022, E031, E010, E027, E028, E032, E026, E025, E023, E029]

### 4.2. Alternância Input/Output dentro do batch

| Lição | Tipo | Status |
|---|---|---|
| 61 | Input | Confirmado [E010] |
| 62 | Output | Confirmado [E026] |
| 63 | Input | Confirmado [E027] |
| 64 | Output | Confirmado [E025] |
| 65 | Input | **Hipótese** (padrão alternado) |
| 66 | Output | **Hipótese** |
| 117 | Input | Confirmado [E028] — coerente com o padrão (115 I, 116 O, 117 I) |
| 1 (W2) | Input | Confirmado [E032] |

A alternância ímpar = Input / par = Output é **inferência forte** nas lições 61–64 e compatível com 1 e 117. Não foi verificada em 65, 66 nem nos demais batches.

### 4.3. Descrição de cada tipo

**Recall — Welcome Lesson (W4)** [E022]
- Objetivo: orientar o aluno ao novo livro e reativar linguagem de sala de aula.
- Sequência: instruções de boas-vindas ("watch the W4 Zero Class video"); apresentação dos 10 batches, cada um com título e meta em português ("My Story — Falar sobre você e sua história."); *Conversation Practice* com 16 perguntas de recuperação ("If you don't know how to pronounce a word, how do you ask for help?"), primeiro oralmente, depois por escrito no caderno; *Welcome Game* no livro ("let's roll the die!"); folha "Why is it important to study English?"; teste da Wiz.pen; *Class Preparation* no Wiz.me.
- Conclusão: "This lesson doesn't have Homework, but you may want to look over Lesson 61 to prepare for it."

**Recall — Useful Language (W2)** [E031]
- Instruções **em português** ("Antes de começar a aula você deve assistir ao vídeo de aula zero…").
- 37 expressões de sala de aula em pares EN/PT ("Hi! / Oi!", "Got it! / Entendi.") apresentadas em mosaico EN e depois PT, prática em áudio e 6 blocos de *Listen and Choose*.

**Input** — ver anatomia completa na seção 8.1.

**Output** — ver seção 8.2.

**Review** — ver seção 8.3.

### 4.4. Pré-requisitos, desbloqueio e avanço

| Condição | Comportamento | Resultado | Status |
|---|---|---|---|
| Aluno abre qualquer lição pela lista | Lição carrega normalmente | Nenhuma lição bloqueada | Confirmado [E007] |
| Aluno abre Review 10 via URL sem ter feito o batch | Carrega normalmente | Sem verificação de pré-requisito | Confirmado [E029] |
| Aluno termina o último item do último bloco | `trackUsage` + `checkCompleteness` no front-end | Lição passa a "Completed" (inferência) | Inferência forte [E035] |

A ordem é **sugerida pela numeração e pelas instruções** ("Remember to do your homework… before the next class"), não imposta pelo sistema.

### 4.5. Evolução de dificuldade e correspondência com o CEFR

Não há referência explícita a A1–C2 em nenhuma tela ou dado inspecionado (**não encontrado no escopo inspecionado**).

Evidências de progressão observadas:

| Dimensão | Início (W2 L1 / W4 L61) | Fim (W4 L117 / R10) |
|---|---|---|
| Idioma das instruções | Português (W2) → inglês (W4) | Inglês |
| Verbos | Par EN/PT: "to move / mover, mudar" | Só inglês, com passado: "to arrive, arrived" |
| New Words | Com tradução: "armchair / poltrona" | Sem tradução: "conference / #" |
| Pistas da substituição | Português: "mudar / Você muda. / eles / nós" | Inglês: "When she arrived, I was sleeping. / taking a shower / cleaning my house" |
| Blocos de "speaking" PT→EN estáticos | Presentes para Verbs, New Words, Useful Phrases, Grammar | Ausentes em L117 |
| Gramática | *There is / there are* (L61); pronomes indefinidos *nobody/anybody* (L64) | *going to*, *will*, passado simples vs. contínuo (L117) |

[E031, E032, E012, E028, E013]

**Hipótese** (não oficial): W2 cobre conteúdo típico de A1–A2; W4 avança de A2 para início de B1, considerando os tempos verbais e os temas (experiências passadas, planos futuros, objetivos de vida).

---

## 5. Currículo e inventário dos conteúdos

### 5.1. Temas por batch (ordem original)

**NEW W2** [E030]: Food & Drink · Languages & Countries · Personal Information & Routine · Lifestyle & Weekly Planning · Getting Around · Studies, Ideas, & Opinions · Health, Feelings, & Professions · Eating Out · Going Shopping · Hobbies & Traveling.

**NEW W4** [E001, E022]:

| Batch | Meta declarada (PT, Welcome Lesson) |
|---|---|
| My House & My Routine | Falar sobre sua casa e sua rotina. |
| My Story | Falar sobre você e sua história. |
| Hobbies and Entertainment | Falar sobre seus passatempos e diversões. |
| My Last Vacation | Falar sobre suas últimas viagens e férias. |
| My Past Experiences | Falar sobre suas experiências passadas. |
| Lifestyle | Falar sobre diferentes estilos de vida. |
| Describing People | Descrever pessoas. |
| Choices | Falar sobre escolhas e gostos. |
| Life Goals | Falar sobre seus objetivos de vida. |
| My Future Plans | Falar sobre seus planos futuros. |

### 5.2. Metas comunicativas do batch (exemplo: My House & My Routine) [E011]

"IN THE FOLLOWING LESSONS YOU WILL LEARN HOW TO:" name some furniture · describe some rooms in the house · give some information about directions · describe where you live · say things you have · talk about things you can lose · talk about things you need to find (cada meta seguida da versão em português).

### 5.3. Categorias de conteúdo encontradas

| Categoria | Onde aparece | Apresentação | Prática | Revisão |
|---|---|---|---|---|
| **Verbos** | Seção *Verbs* (Input) | Lista com áudio, EN/PT no início do curso; só EN depois | Tradução oral, conjugação, substituição de sujeito | Pinpoint, Self-assessment, Remember |
| **Vocabulário (New Words)** | Seção *New Words* (Input) | Mosaico de imagens; toque revela palavra e áudio | Mosaico PT→EN, ordenação de palavras, drills de frase | Idem |
| **Chunks / frases úteis** | *Useful Phrases* (Input) | Pares EN/PT ("What a mess! / Que bagunça!") | Tradução oral, substituição, *Read and Match* | Pinpoint |
| **Gramática** | *Grammar* (Input) | Frases-modelo com áudio, sem regra escrita no dado inspecionado | Tradução oral e substituição; em Output, transformação negativa/interrogativa | Written Part, Maze |
| **Pronúncia** | *Pronunciation* (Input), *Pronunciation Practice* (vr) | Palavras/frases isoladas | Repetição; gravação com 3 tentativas (vr) | — |
| **Collocations com lacuna** | *Check it Out!* | "dirty [carpet]", "Is there a [bank] in this station?" | Ouvir e ler logo depois | — |
| **Leitura contextualizada** | *Real Life* | Frases do livro lidas em voz alta | Substituir palavras ao reler; associar frase a imagem | — |
| **Diálogo** | *Read & Role-Play* (Output) | Diálogo de 15+ falas | Repetir; escrever diálogo próprio; encenar com o professor | There and Around (Review) |
| **Compreensão oral** | *Listen & Number*, *Listen and Choose* | Áudio sem texto | Numerar imagens; tocar a imagem correta | Review Game |
| **Perguntas pessoais** | *Questions*, *Unlock*, Practice do Review | Perguntas EN (com PT no Unlock) | Responder oralmente e por escrito | — |
| **Escrita** | Caderno, livro, Workbook | Fora da tela | Responder, redigir diálogos | Written Part (digitação) |
| **Vídeo** | *Pre Video* (início das lições), *There and Around* | `videoId` numérico | Assistir | — |

### 5.4. Quantidades verificadas (itens por bloco)

Lesson 61 (Input, 21 blocos): Verbs 2 verbos; New Words 11 palavras/expressões; Useful Phrases 4 frases; Grammar 8 frases-modelo; *verbs practice* 34 itens; *New words practice* 24; *Useful phrases practice* 16; *grammar practice* 37 [E010]. Cada lista de leitura é repetida duas vezes ("One more time, to reinforce." / "Let's do the sequence one more time.") [E012].

Review 1: Pinpoint com 28 frases cobrindo as Lessons 61–66; 5 frases no Maze; 10 perguntas na Practice; 10 itens no Written Part [E024].

---

## 6. Critérios de seleção e ordenação

| Critério | Status | Evidência |
|---|---|---|
| Agrupamento por **tema comunicativo** (batch) | Confirmado | Títulos e metas dos batches [E001, E022] |
| Ordem fixa de seções dentro do Input: Verbs → New Words → Useful Phrases → Grammar → Real Life → Check it Out! → Homework | Confirmado em 4 lições Input | [E010, E027, E028, E032] |
| Do item isolado para a frase e da frase para o uso pessoal | Inferência forte | Palavra → frase-modelo → substituição → Real Life → perguntas pessoais |
| Alternância Input/Output | Inferência forte | Seção 4.2 |
| Reciclagem cumulativa no batch | Confirmado | Remember (L64), Self-assessment (L63), Pinpoint (Review) [E025, E027, E024] |
| Progressão gramatical do simples ao complexo | Inferência | *there is* → pronomes indefinidos → passado/futuro |
| Frequência lexical, ordem alfabética, desempenho do aluno | Não encontrado | — |

A ordem visual na lista de lições coincide com a numeração; a sequência pedagógica não é exigida pelo sistema [E007].

---

## 7. Metodologias de ensino identificadas

| Método | Mecanismo concreto | Onde | Classificação |
|---|---|---|---|
| **Drill audiolingual (repetição)** | "Listen and say it out loud", cada lista executada 2× | Todas as seções de leitura | Explicitamente declarado [E012] |
| **Drill de substituição** | Frase-base + pistas que substituem uma palavra: "Eu preciso de alguém para dividir o apartamento comigo. / room / studio apartment" | *practice* (Input), *Substitution practice I/II* (Output) | Explicitamente declarado: "Then, you will hear a new word to replace in the sentence" [E015, E025] |
| **Drill de transformação** | Modelo → vez do aluno: "There isn't anybody here." → "There is nobody here."; afirmativa → interrogativa; → negativa | *Drilling practice* (Output) | Explicitamente declarado [E025, E026] |
| **Tradução oral PT→EN** | "I read it in Portuguese and you say it in English"; prática "So, how do you say…" | *speaking* e *practice* | Explicitamente declarado [E012, E013] |
| **Recuperação ativa / prática de recuperação** | Perguntas sobre a lição anterior antes da aula; Review "without consulting your book" | L63 Self-assessment, L64 Remember, Reviews, Welcome | Explicitamente declarado [E027, E024] |
| **Scaffolding com retirada gradual** | PT nas instruções, traduções e pistas some do W2 ao fim do W4 | Comparação de lições | Fortemente evidenciado [seção 4.5] |
| **Abordagem lexical (chunks)** | Useful Phrases; colocações com lacuna em *Check it Out!* | Input | Fortemente evidenciado [E020] |
| **Ensino contextualizado** | Real Life (frases do livro + imagens), diálogos, comic strip | Input/Output | Fortemente evidenciado [E019, E025] |
| **Ensino comunicativo/por tarefas** | *Real Task*, escrever e encenar diálogos, perguntas pessoais | Output, Review | Fortemente evidenciado, mas a tarefa ocorre fora da tela [E025, E029] |
| **Aprendizado indutivo da gramática** | Grammar apresentada só com frases-modelo | Input | Fortemente evidenciado; regra explícita pode estar no livro impresso (não verificado) [E018] |
| **Imitação de pronúncia** | Ouvir e repetir; gravação com 3 tentativas e pontuação | Pronunciation, Pronunciation Practice (vr) | Fortemente evidenciado [E033, E034] |
| **Autoavaliação metacognitiva** | Declarações "can-do" e "How did Lessons 61 to 66 help you…" | Reviews, Check it Out! | Explicitamente declarado [E024, E020] |
| **Prática intercalada** | Pinpoint/Written Part misturam conteúdos das 6 lições | Review | Inferência |
| **Shadowing** | "You listen to it and read right after" é eco (repetição após o modelo), não fala simultânea | Check it Out! | Não confirmado como shadowing |
| **Repetição espaçada** | Nenhum agendamento ou intervalo calculado | — | Não encontrado no escopo |
| **Aprendizagem adaptativa** | Nenhuma alteração por desempenho | — | Não encontrado no escopo |
| **Mastery learning** | Sem bloqueio por domínio | — | Não encontrado no escopo |
| **Gamificação** | Barra de progresso e status "Completed"; jogos ocorrem em sala (Welcome Game com dado) | Home, Welcome | Apenas sugerido |

**Como se combinam.** A apresentação é curta e repetida; a maior parte do tempo vai para drills orais cronometrados (tradução, substituição, transformação). O Output desloca o peso para a produção pessoal e a reutilização do material de lições anteriores; o Review fecha o batch com recuperação sem apoio. O app conduz o ritmo, o livro e o professor recebem a produção escrita e livre.

---

## 8. Anatomia das lições e rotina de estudo

### 8.0. Mecânica comum do player [E008, E014, E038]

- Menu lateral com todos os blocos numerados (0…n), cada um com *section* e *subSection*.
- Cada item mostra uma instrução em balão (avatar genérico + áudio) ou o conteúdo do template.
- Barra inferior: **Auto Play** (liga/desliga), **Tempo de Intervalo** 3x / 2x / 1x (ativo só com Auto Play), botões anterior / play-pausa / próximo.
- Com Auto Play ligado, o player toca o áudio e avança sozinho. Cada item tem um campo `duration` em segundos; a hipótese mais provável é que ele, multiplicado pelo Tempo de Intervalo, define a pausa reservada à resposta oral do aluno (**inferência**, não confirmada no código).
- A configuração de Auto Play volta para ligada a cada recarga (não persiste) [E038].
- Ao reabrir uma lição pela lista, o player retomou no último bloco visitado (Lesson 61 abriu no bloco 20) [E040].
- Instruções frequentes pedem para **pausar o áudio** e trabalhar no livro, no caderno ou com o professor, e depois "come back to Wiz.tab".

### 8.1. Modelo Input — percurso real: Lesson 61 (NEW W4) [E010–E021]

| # | Section / subSection | Template | O que acontece |
|---|---|---|---|
| 0 | Pre Video | prePost_video | Vídeo introdutório |
| 1 | Introduction | image_audio | "Hi! Welcome to W4!…"; "Look at the image. What do you think you will learn…?" |
| 2 | Introduction | image_subtitle | Metas do batch EN/PT (seção 5.2) |
| 3 | Verbs / verbs reading | double_sentence_static_en | "Open your book to Lesson 61." "Listen and say it out loud." *to move / mover, mudar*; *to put / pôr, colocar* ×2 |
| 4 | Verbs / verbs speaking | double_sentence_static_pt | "I read it in Portuguese and you say it in English." PT em cima, EN em destaque embaixo [E039] |
| 5 | Verbs / verbs practice | audio (34 itens) | Só áudio na tela ("Listen to the Audio."). Ciclo: modelo → "One more time, to reinforce." → "So, how do you say…" → pistas em PT com substituição de sujeito ("Ele move. / ela") |
| 6 | New Words / reading | mosaic_2_en | "Touch each word twice and say it out loud." Grade de imagens; toque revela a palavra (*armchair*) e toca o áudio [E016] |
| 7 | New Words / speaking | mosaic_2_pt | "Touch each of them, listen and say what they mean in English." |
| 8 | New Words / Pronunciation | simple_sentence | *tidy, messy, dirty* |
| 9 | New Words / Put in Order Words | put_in_order_words_sentences | Ouvir e arrastar *armchair, carpet, messy* na ordem [E017] |
| 10 | New Words / practice | audio (24) | Substituição: "Meu quarto está bagunçado. / arrumado / sujo" |
| 11–13 | Useful Phrases | static_en / static_pt / audio | "What a mess! / Que bagunça!" etc., mesma tríade ler → falar → praticar |
| 14–16 | Grammar | static_en / static_pt / audio (37) | *There is / There are / Is there…? / How many… are there?* |
| 17 | Real Life | image_subtitle | Olhar as imagens do livro, pausar e descrever; depois ler 11 frases em voz alta |
| 18 | Real Life / Real Task | match | Ler e associar 4 frases às imagens; reler o Real Life trocando palavras |
| 19 | Check it Out! | simple_text_highlighted | Ouvir e ler colocações com lacuna "[the countryside]"; voltar aos *Learning Objectives* do livro e marcar os atingidos |
| 20 | Homework | simple_sentence | "Now open your Workbook." Exercícios 1–3 (desembaralhar, ouvir e completar, circular); praticar no Wiz.me (*Pronunciation Practice*, *Oral Practice*) |

**Ciclo interno de cada seção de apresentação:** ler/ouvir EN (2×) → dizer EN a partir do PT (2×) → drill em áudio sem texto (tradução + substituição). O mesmo trio se repete em Verbs, New Words, Useful Phrases e Grammar.

**Variações do Input observadas**
- Lesson 63 começa com *Self-assessment*: 4 perguntas sobre conteúdo de L61/62 ("How do you say 'mude para a direita' in English?") e inclui *Read and Match* (`match_the_sentences`) [E027].
- Lesson 117 começa com *Pronunciation Practice* gravável (`simple_sentence_vr`), elimina os blocos PT→EN estáticos, usa `sentences_list` para leitura, *Maze Task* para ordenar, e tem 16 blocos [E028].
- Lesson 1 (W2) tem blocos extras de exemplo em `simple_sentence` ("comer / to eat / Eu como. / I eat. / Got it? Entendeu?") e instruções em português [E032].

### 8.2. Modelo Output — percurso real: Lesson 64 (NEW W4) [E025]

| # | Section / subSection | Template | O que acontece |
|---|---|---|---|
| 0 | Pre Video | prePost_video | — |
| 1 | Remember | single_card | Revisão da lição anterior: "The studio apartment is tiny." etc. |
| 2 | Read & Role-Play | image_subtitle | Descrever imagem do livro; repetir diálogo de aluguel de imóvel (16 falas); escrever um diálogo próprio para mostrar ao professor |
| 3 | Drilling practice / Substitution practice I | audio | Frase PT + pistas EN: "Tem alguém em casa agora? / school / university" |
| 4 | Drilling practice / Change according to the model | audio | "Change the sentences using nobody": modelo → vez do aluno (5 frases) |
| 5 | Questions | simple_sentence | Ler 10 perguntas pessoais do livro; responder no caderno |
| 6 | Substitution practice II | audio | — |
| 7 | Change into interrogative | audio | "Everybody pays rent…" → "Does everybody pay rent…?" |
| 8–9 | There and Around | image_audio / image_subtitle | Tirinha do livro; perguntas de interpretação; repetir falas; gravar no *Recording card* do Wiz.me |
| 10 | Unlock | double_sentence_static_en | Perguntas pessoais EN/PT: "Where would you like to own a place?" |
| 11 | Homework | simple_sentence | Fazer a lição de casa no Wiz.me |

**Variações (Lesson 62)** [E026]: *Listen & Number* (ouvir 8 frases 3×: só ouvir, numerar imagens, conferir); 4 blocos *Listen and Choose* (tocar imagens que correspondem ao áudio: 2 corretas, 2 distratoras); *Speak Right Now* (modelo com trecho entre colchetes e "make different sentences using the words in green"); *Change into negative*; *There and Around* com `sentences_list`.

### 8.3. Modelo Review — percurso real: Review 1 (NEW W4) [E023, E024]

| # | Seção | Template | O que acontece |
|---|---|---|---|
| 0 | Pre Video | prePost_video | — |
| 1 | Review Game | match | Ouvir e associar 4 frases a imagens |
| 2 | Pinpoint | sentences_list | Ouvir e ler 28 frases do batch inteiro |
| 3 | Pinpoint | maze | Ordenar blocos de frase "without consulting your book": "There are / two broken / desks / in this room." |
| 4 | Practice | audio | 10 perguntas pessoais; responder por escrito e mostrar ao professor |
| 5–6 | Self-assessment | simple_sentence | Perguntas de recuperação; declarações *can-do* no livro; "How did Lessons 61 to 66 help you…?" |
| 7–16 | Written Part | fill_the_blank | 10 questões de lacuna; opções exibidas em imagem; aluno digita e clica *Check Answer*; "share the number of correct and incorrect answers with your teacher" |
| 17 | There and Around (Review) | simple_sentence | Atividade com o vídeo/livro |
| 18 | Homework | simple_sentence | Workbook |

**Review 10** acrescenta 5 blocos `image_phrase_type` (arrastar palavras para lacunas numeradas em frase com imagem: "Freshmen [1] are going to [2] their first semester") e um bloco *Self-assessment (SB)*; o fecho pede escrever em 10 minutos um diálogo baseado no vídeo *There and Around* e apresentá-lo ao professor [E029].

### 8.4. Rotina de estudo implícita

1. Antes do livro: vídeo "Zero Class" (só na abertura).
2. Em sala, por lição: vídeo inicial → app conduz a sequência de blocos → pausas para livro/caderno/professor.
3. Depois da aula: Workbook e Wiz.me (homework, gravação, prática oral).
4. Antes da próxima aula: revisar respostas; *Class Preparation* no Wiz.me.
5. A cada 6 lições: Review sem livro + autoavaliação.

Fontes: [E021, E022, E025]. A sequência é guiada por instruções; o sistema não a impõe.

---

## 9. Catálogo de exercícios e interações

O front-end registra **54 templates** (lista completa no anexo A) [E006]. Fichas dos observados:

### 9.1. `audio` — drill oral cronometrado
- **Objetivo:** fala automatizada; tradução oral; substituição/transformação.
- **Estímulo:** áudio de instrução + áudio do item; tela mostra apenas "Listen to the Audio." [E014].
- **Dados:** `content[]` com `type` (instruction/drill), `en` (texto do áudio, mesmo quando em português), `sound`/`sound_mp3`, `duration`; `complement {type:"practice", iconType:"listenTalk"}`.
- **Resposta:** oral, não capturada.
- **Correção:** o modelo correto é tocado em seguida (autocorreção auditiva). Sem pontuação.
- **Variações:** com pistas PT (início) ou EN (fim do W4); "Change according to the model", "Change into negative/interrogative".

### 9.2. `double_sentence_static_en` / `_pt` — leitura bilíngue e tradução oral
- EN→ler em voz alta; PT→dizer em inglês. A tela mostra PT acima e EN destacado abaixo [E039]. Não foi verificado se o EN aparece com atraso.

### 9.3. `mosaic_2_en` / `mosaic_2_pt` — mosaico de imagens
- Grade de cartões-foto; toque revela a palavra e toca o áudio [E016]. Na versão PT o aluno ouve em português e diz em inglês. Instrução: tocar cada cartão duas vezes.

### 9.4. `put_in_order_words_sentences` — ordenar palavras
- **Estímulo:** áudio com a ordem correta + fichas embaralhadas (`complement.palavras`).
- **Interação:** arrastar fichas.
- **Correção:** *Check* colore cada ficha (verde na posição certa, vermelho errada); *Try again* reinicia; *Solve* mostra a ordem correta e toca o áudio; *Continue* segue [E017].
- **Persistência:** nenhuma requisição de escrita observada ao verificar [E036].

### 9.5. `match` — associar frase e imagem
- 4 frases com imagem (`illustration`), `pt:"#"` como marcador [E045]. A tela de associação não chegou a ser renderizada durante a inspeção (o botão "próximo" saltou para a instrução seguinte); **interação não verificada**.

### 9.6. `match_the_sentences` — Read and Match
- Frases à esquerda e respostas em `complement.respostas`; instrução: ordenar para que a 1ª da esquerda case com a 1ª da direita [E027]. UI não verificada.

### 9.7. `listen_and_choose` — ouvir e tocar imagens
- `complement.yes[]` (2 imagens corretas) e `complement.no[]` (2 distratoras); um áudio por bloco [E026]. UI não verificada.

### 9.8. `maze` — reconstruir frase em blocos
- Itens com segmentos separados por "/" [E024]. UI não verificada.

### 9.9. `fill_the_blank` — lacuna digitada (Review)
- `complement.frases` com `[]`, `complement.palavras` com a resposta, `complement.image` com as opções; campo "Type here" + **Check Answer** [E046]. **Correção não testada**, para evitar registrar resultado numa Review não concluída.

### 9.10. `image_phrase_type` — arrastar palavras para lacunas numeradas
- `titulo`, `palavras[]`, `frases` com `[1]`, `[2]` [E029]. UI não verificada.

### 9.11. `simple_sentence_vr` — pronúncia com gravação
- Mostra a frase + áudio + **Start Recording**, "0 de 3 tentativas" [E033]. O código envia o áudio para pontuação via SpeechAce, com `score_type` "scoring speech" no bloco *Unlock* e "scoring text" nos demais [E034]. **Gravação não testada.**

### 9.12. Demais templates observados
`prePost_video` (vídeo), `image_audio`/`image_subtitle` (imagem + falas), `simple_sentence` (instruções e frases), `sentences_list` (lista de frases para ler), `simple_text_highlighted` (frases com trecho destacado), `single_card` (cartões de revisão).

---

## 10. Revisão, memorização e retenção

| Mecanismo | Quando | Status |
|---|---|---|
| Repetição imediata de cada lista ("One more time, to reinforce.") | Dentro da seção | Confirmado [E012] |
| Revisão da lição anterior no início (Remember / Self-assessment) | Início de Output e de Input subsequente | Confirmado [E025, E027] |
| Review cumulativo a cada 6 lições, sem o livro | Fim do batch | Confirmado [E024] |
| Autoavaliação *can-do* | Reviews e fim do Input | Confirmado [E024, E020] |
| Lição de casa (Workbook, Wiz.me) | Após cada aula | Confirmado [E021] |
| Recuperação de linguagem de livros anteriores | Welcome / Useful Language | Confirmado [E022, E031] |
| Listas de erros, favoritos, itens difíceis | — | Não encontrado no escopo |
| Intervalos calculados, filas de revisão, vencimento | — | Não encontrado no escopo |

Conclusão: a retenção depende de **reaparição planejada no currículo** (intervalos fixos: lição seguinte, fim do batch, início do livro seguinte), não de algoritmo.

---

## 11. Progressão, avaliação e acompanhamento

### 11.1. Estados observados

| Estado | Onde | Evidência |
|---|---|---|
| "Completed" (por lição) | Lista do batch | E007 |
| "N lessons completed" + barra | Home | E001 |
| Bloco atual destacado (azul-escuro) | Menu lateral do player | E008 |
| Última posição da lição | `sessionStorage['last-accessed-lessons']` (nome da chave) | E037, E040 |
| Bloqueado / dominado / pendente de revisão | — | Não encontrado |

### 11.2. Regras no código (front-end) [E035]

- **Condição:** o aluno passa do último item de um bloco → **comportamento:** `nextBlock()` chama `trackUsage()` → **resultado:** envia o tempo decorrido desde `progress_tracker_start_time` e o bloco atual ao serviço de progresso (`/usage`, `/v1/metrics`).
- **Condição:** fim do último bloco → **comportamento:** `trackUsage()`, `endLesson`, depois `setupUsageProgressTracker()` e `checkCompleteness()` → **resultado:** status de conclusão da lição (inferência forte).
- **Leitura de progresso:** `GET …/v2/progress/{franquia}/book/{bookId}?lessonIds=…` na Home e `?blockIds=…` dentro da lição [E036].
- Pontuação: só existe no front-end para gravações (SpeechAce). O Written Part pede que o aluno informe acertos e erros ao professor, o que sugere que esses resultados não são consolidados no app (**hipótese**).

### 11.3. Personalização

Nenhuma variação de conteúdo, dificuldade ou ordem por desempenho foi encontrada. O único ajuste do aluno é Auto Play e Tempo de Intervalo [E038].

---

## 12. Idiomas, mídias e ferramentas auxiliares

### 12.1. Papel do português e do inglês

| Aspecto | W2 (início) | W4 (início) | W4 (fim) |
|---|---|---|---|
| Interface do app | Inglês ("Start Lesson", "Check Answer") com rótulos PT ("Tempo de Intervalo", "0 de 3 tentativas", modal "Selecione o curso abaixo") | idem | idem |
| Instruções gravadas | Português | Inglês | Inglês |
| Metas do batch | EN + PT | EN + PT | — |
| Traduções de itens | Sempre | Sempre | Removidas em New Words e Verbs |
| Direção da prática | PT→EN | PT→EN | EN→EN (substituição) |
| Unlock | — | EN + PT | — (não inspecionado no fim) |

[E031, E032, E011, E028]

IPA ou transcrição fonética: **não encontrado no escopo**.

### 12.2. Mídias

| Recurso | Uso | Origem observável |
|---|---|---|
| Áudio gravado (`.ogg` + `.mp3`) | Todas as instruções e itens | CDN CloudFront (`media/audios/…`) [E043] |
| Imagens (`.jpg`) | Capas de batch, mosaicos, match, listen & choose | CDN CloudFront (`media/images/…`) |
| Vídeo | Pre Video, There and Around | `videoId` numérico; player com legendas (CC) e velocidade; fornecedor **não confirmado** |
| Gravação + pontuação de fala | `simple_sentence_vr`, Unlock | SpeechAce citado no código [E034] |
| Livro impresso, Workbook, caderno | Leitura, exercícios, respostas | Fora do app |
| Wiz.me | Homework, Recording card, Class Preparation | App externo, não inspecionado |
| Wiz.pen | Citada na Welcome Lesson | Não inspecionada |

Dicionário, busca, anotações: **não encontrados no escopo**.

---

## 13. Experiência do aluno e fluxos de navegação

```mermaid
flowchart TD
    A[Home /classes/list] -->|seletor| B{Livro: NEW W2 / NEW W4}
    B --> C[Cartões de batch]
    C -->|Start Now| D[/lessonsList: abertura, 6 lições, Review/]
    D -->|Start Lesson| E[Player: bloco 0 ou última posição]
    E --> F{Auto Play?}
    F -->|ligado| G[Áudio toca, pausa de resposta, avança sozinho]
    F -->|desligado| H[Aluno usa anterior/play/próximo]
    G --> I[Instrução: pausar e usar livro/caderno/professor]
    H --> I
    I --> J[Exercício com verificação local: Check, Try again, Solve]
    J --> K[Fim do bloco: trackUsage]
    K --> L[Último bloco: Homework → endLesson → checkCompleteness]
    L --> M[Lista marca Completed · Home soma lições]
    M --> N[Fora do app: Workbook e Wiz.me]
```

Pontos de decisão do aluno: livro, batch, lição, bloco (o menu lateral permite saltar para qualquer bloco), Auto Play e intervalo. Os passos K–M foram lidos no código e não executados; ficam marcados como **não verificados por execução**.

---

## 14. Modelo conceitual do conteúdo e regras funcionais

### 14.1. Entidades observadas no estado do front-end

| Entidade | Campos observados | Exemplo real |
|---|---|---|
| **Book** | `lBook`, `lBookId` | `NEW W4`, `30` |
| **Batch** (só na UI) | título, capa, intervalo de lições, Review | "My House & My Routine", Lessons 61–66 |
| **Lesson** | `lessonID`, `lName`, `lType`, `lSilences[]`, `totalTracks`, `preVideoId` | `1527`, "Lesson 61", "Input", 20 |
| **Block** | `block_id`, `num`, `section`, `subSection`, `subSectionId`, `template`, `complement`, `content[]`, `videoId` | `num 5`, "Verbs", "verbs practice", `audio` |
| **Item** | `id`, `type`, `en`, `pt`, `instruction`, `sound`, `sound_mp3`, `duration`, `characters[]`, `illustration`, `picture` | `type translation`, `en " to move"`, `pt "mover, mudar"`, `duration 3` |
| **Complement** (por template) | `img`, `image`, `titulo`, `palavras`, `frases`, `respostas`, `yes[]`, `no[]`, `boximage`, `type`, `iconType` | `{palavras:["armchair ","carpet","messy"]}` |
| **Progress** (servidor) | por livro, por lição, por bloco | `GET …/book/30?lessonIds=…`, `?blockIds=…` |
| **Usage** (servidor) | tempo por bloco/lição | POST/PATCH `/usage`, `/v1/metrics` (código) |

[E009, E013, E035, E036, E045, E046]

### 14.2. Relações e cardinalidade

- Book 1→N Batch (10) — confirmado.
- Batch 1→N Lesson (7 ou 8) — confirmado.
- Lesson 1→N Block (11–25 observados) — confirmado.
- Block 1→N Item (1–38 observados) — confirmado.
- Item N↔N Product (`characters`) — observado; semântica inferida.

### 14.3. Proposta de modelagem (não é o esquema real)

```
Book(id, name, order)
Batch(id, book_id, order, title, goals[{en, pt}], cover_image)
Lesson(id, batch_id, number, name, type ∈ {Recall, Input, Output, Review}, pre_video)
Block(id, lesson_id, order, section, sub_section, template, complement JSON)
Item(id, block_id, order, kind ∈ {instruction, drill, translation},
     text_en, text_pt, audio, response_seconds, image)
Attempt(id, student_id, item_id, answer, correct?, created_at)   ← proposta, não observada
Usage(student_id, block_id, seconds, completed_at)                ← observada no código
```

---

## 15. Síntese da identidade pedagógica

A plataforma é um **condutor de aula oral**. O app dita o passo: toca uma instrução, toca um item, reserva alguns segundos para o aluno falar, toca o modelo e segue. Quase todo o tempo de tela é ocupado por fala do aluno provocada por áudio: repetir, traduzir do português, trocar uma palavra na frase, transformar afirmativa em negativa ou interrogativa. A correção é auditiva e imediata: o aluno compara o que disse com o modelo seguinte. Exercícios de clique e digitação existem, mas são minoria e ficam concentrados nos Reviews e na consolidação de vocabulário [E013, E015, E017, E024].

Cada lição Input entrega um pacote pequeno e fechado (2–3 verbos, ~10 palavras, ~4 frases úteis, 1 estrutura gramatical) que percorre sempre o mesmo trio ler → dizer a partir do português → drilar sem texto, e depois sai do isolamento em frases de *Real Life* e colocações de *Check it Out!*. A lição Output seguinte começa recuperando esse pacote e o empurra para produção pessoal: diálogo, perguntas sobre a vida do aluno, transformações. O Review fecha o batch sem o livro, com recuperação, ordenação e lacunas, e com autoavaliação explícita [E010, E025, E024].

O português funciona como andaime: domina no início do W2 (até nas instruções) e é retirado ao longo do W4, quando verbos e palavras novas aparecem só em inglês e as pistas de substituição passam a ser inglesas [seção 4.5].

O app não é autossuficiente. Ele pressupõe o livro aberto, o caderno, o professor que confere as respostas escritas e um segundo app (Wiz.me) para casa. A organização temática por batches com metas "can-do" e a cadência fixa Input/Output/Review são as decisões que definem a experiência [E019, E021, E022].

---

## 16. Especificação de referência para reconstrução

### 16.1. Requisitos derivados de funcionamento confirmado

| ID | Requisito | Como funciona no original | Condições e resultado esperado | Prioridade proposta | Evidências |
|---|---|---|---|---|---|
| RF-001 | Hierarquia Livro → Batch → Lição → Bloco → Item | 2 livros × 10 batches × (6 lições + Review) | Navegar Home → batch → lição → bloco; numeração contínua de lições entre livros | Essencial | E001, E007, E009 |
| RF-002 | Tipos de lição | `lType` Input, Output, Review, Recall | Cada lição tem um tipo que determina sua estrutura de blocos | Essencial | E041 |
| RF-003 | Estrutura do Input | Verbs → New Words → Useful Phrases → Grammar → Real Life → Check it Out! → Homework | Cada seção de apresentação tem ler(EN) → dizer(PT→EN) → praticar(áudio) | Essencial | E010 |
| RF-004 | Estrutura do Output | Remember → diálogo/listening → drills de substituição e transformação → perguntas → There and Around → Unlock → Homework | Output reutiliza itens do Input anterior | Essencial | E025, E026 |
| RF-005 | Estrutura do Review | Review Game → Pinpoint → Maze → Practice → Self-assessment → Written Part → produção final → Homework | Conteúdo agregado das 6 lições; instrução "sem livro" | Essencial | E023, E024, E029 |
| RF-006 | Player sequencial com Auto Play | Toca instrução e item; avança sozinho | Com Auto Play ligado, cada item espera `duration × fator` e avança; desligado, só avança por comando | Essencial | E008, E038 |
| RF-007 | Tempo de Intervalo 1x/2x/3x | Botões na barra; ativos só com Auto Play | Multiplicador altera a pausa de resposta (verificar empiricamente) | Essencial | E038 |
| RF-008 | Drill em áudio sem texto | Tela "Listen to the Audio." | Texto do item oculto; resposta correta sempre tocada após a pausa | Essencial | E014 |
| RF-009 | Drill de substituição | Frase-base + pistas "/" | Item com lista de pistas; cada pista gera uma nova frase falada pelo aluno, seguida do modelo | Essencial | E013, E015 |
| RF-010 | Drill de transformação | "Listen to the example" → "Now it's your turn" | Par modelo (original → transformada) seguido de frases só originais | Essencial | E025 |
| RF-011 | Retirada gradual do português | PT some ao longo do curso | Configurável por lição: instruções PT/EN; traduções sim/não; pistas PT/EN | Essencial | Seção 4.5 |
| RF-012 | Repetição dupla das listas | "One more time, to reinforce." | Toda lista de leitura roda 2× | Importante | E012 |
| RF-013 | Mosaico de imagens | Toque revela palavra + áudio | Versão EN (repetir) e PT (traduzir) | Importante | E016 |
| RF-014 | Ordenar palavras com feedback por posição | Check / Try again / Solve / Continue | Verde/vermelho por ficha; Solve mostra resposta e toca áudio | Importante | E017 |
| RF-015 | Recuperação no início da lição | Remember / Self-assessment | Perguntas ou frases da lição anterior antes do conteúdo novo | Essencial | E025, E027 |
| RF-016 | Autoavaliação can-do | Lista de metas do batch | Aluno marca o que consegue fazer; pergunta reflexiva sobre as 6 lições | Importante | E024 |
| RF-017 | Metas do batch EN/PT | Introduction da 1ª lição | Exibir metas no início do batch | Importante | E011 |
| RF-018 | Status de conclusão por lição | "Completed" + contador na Home | Lição concluída ao passar do último bloco | Importante | E001, E007, E035 |
| RF-019 | Retomar posição | Abre no último bloco visitado | Guardar lição/bloco atual | Importante | E040 |
| RF-020 | Navegação livre entre blocos | Menu lateral clicável | Saltar para qualquer bloco | Importante | E008 |
| RF-021 | Pronúncia com gravação limitada | 3 tentativas por frase | Gravar, pontuar, mostrar resultado | Complementar | E033, E034 |
| RF-022 | Lacuna digitada | Type here + Check Answer | Comparar com `palavras` | Complementar | E046 |
| RF-023 | Instruções de pausa para atividade externa | "Pause the audio… come back" | Item do tipo instrução que suspende o Auto Play | Importante | E019 |

### 16.2. Elementos inferidos ou dependentes de confirmação

| ID | Requisito | Base | Status |
|---|---|---|---|
| RF-101 | Alternância ímpar Input / par Output | Lições 61–64 | Inferência forte |
| RF-102 | `duration` = segundos de pausa de resposta | Nome do campo e controle de intervalo | Inferência |
| RF-103 | Regra exata de "Completed" | Código lido, não executado | Inferência forte |
| RF-104 | Interação de `match`, `listen_and_choose`, `maze`, `image_phrase_type` | Dados lidos, UI não exercitada | Não verificado |

### 16.3. Critérios de aceitação sugeridos

- Ao abrir uma lição Input nova, os 4 blocos de apresentação seguem a ordem Verbs → New Words → Useful Phrases → Grammar, cada um com leitura, fala PT→EN e prática.
- Num bloco de prática em áudio com Auto Play, nenhum texto do item é exibido e o modelo correto toca após a pausa.
- Na lição Output seguinte, o primeiro bloco reapresenta ao menos 4 frases da lição Input anterior.
- No Review, todas as frases do Pinpoint pertencem às 6 lições do batch.

---

## 17. Pontos fortes, limitações e oportunidades de melhoria

### 17.1. O que vale preservar
- Ciclo ler → dizer a partir do PT → drilar sem texto, curto e repetido.
- Drills de substituição e transformação com resposta-modelo imediata.
- Cadência Input/Output/Review com recuperação explícita no início das lições.
- Retirada programada do português.
- Metas comunicativas por batch e autoavaliação can-do.

### 17.2. Limitações observadas
- O app depende de livro, caderno, professor e Wiz.me; sozinho, não fecha o ciclo de produção escrita nem de fala livre [E019, E021].
- A fala do aluno não é verificada na maior parte dos drills; o feedback depende da autopercepção.
- Respostas e erros não são registrados como dados de aprendizagem (sem histórico de erros nem itens difíceis) [E036].
- Revisão sem espaçamento adaptativo; um item visto na Lesson 61 só reaparece em pontos fixos do currículo.
- Inconsistências de dados: "funiture" na meta do batch [E011]; subSection vazia em Useful Phrases; marcador `"#"` no lugar de tradução; "Useful Langague" (W2) [E031].
- Auto Play não persiste e volta ligado a cada recarga [E038].

### 17.3. Oportunidades para a nova plataforma (uso pessoal)
- Substituir as pausas para o livro por conteúdo na própria tela.
- Gravar a fala nos drills e permitir comparação lado a lado com o modelo.
- Registrar tentativas e alimentar uma fila de repetição espaçada com os itens (palavras, frases, transformações).
- Manter a retirada gradual do português como parâmetro por lição.
- Os textos, áudios e imagens observados pertencem ao material original; uma nova plataforma precisará de conteúdo próprio ou licenciado.

---

## 18. Registro de evidências

Identificadores pessoais (IDs de usuário e de plataforma) foram omitidos.

| ID | Página/URL ou caminho | Elemento ou comportamento observado | O que demonstra | Limitações |
|---|---|---|---|---|
| E001 | `/classes/list` (W4) | "Hello, José"; NEW W4; "2 lessons completed"; 10 cartões com títulos e intervalos 61–120 | Estrutura de batches e progresso | — |
| E002 | Home → NEW W4 ▾ | "Courses": NEW W2, NEW W4 | Livros disponíveis | Só os da conta |
| E003 | Home → Change course | Modal "Selecione o curso abaixo / Inglês / Acessar curso" | Seletor de idioma | — |
| E004 | Home → FAQ | Nova aba `franquias.wizard.com.br/wiz-tab`; procedimento de bug citando tablet, "livro New W2, lição 4 e seção Verbs" | Suporte externo; app de tablet | Externo, só leitura |
| E005 | `static/js/main…chunk.js` | Lista de `path:` das rotas | Mapa de rotas | Código minificado |
| E006 | idem | 54 nomes de `case` de template | Catálogo de templates | Uso real de cada um não verificado |
| E007 | `/lessonsList` (batch 1, W4) | Welcome Lesson, Lesson 61–66, Review 1; "Completed" em Welcome e 61; todos com "Start Lesson" | Sem bloqueio; status por lição | — |
| E008 | Player | Menu lateral numerado; barra Auto Play / Tempo de Intervalo / controles; rótulo "Template: …" no canto | Mecânica do player | — |
| E009 | Estado React, lição 1527 | `lessonContent` {lessonID, totalTracks, lessonInfos, blocks[], preVideoId} | Modelo de dados | Estado do cliente, não esquema do servidor |
| E010 | Lição 1527 (Lesson 61) | 21 blocos com section/subSection/template/contagem | Anatomia Input | — |
| E011 | 1527 blocos 1–2 | Boas-vindas; metas do batch EN/PT (inclui "funiture") | Metas comunicativas | — |
| E012 | 1527 blocos 3–4 | "Listen and say it out loud."; "I read it in Portuguese and you say it in English."; repetição 2× | Repetição e tradução oral | — |
| E013 | 1527 bloco 5 | Ciclo modelo → reforço → "So, how do you say…" → pistas PT; `characters` | Drill audiolingual | — |
| E014 | 1527 bloco 5 (tela) | "Listen to the Audio." sem texto do item | Texto oculto no drill | — |
| E015 | 1527 bloco 10, item 0 | "…Then, you will hear a new word to replace in the sentence…" | Substituição declarada | — |
| E016 | 1527 bloco 6 (tela) | "Tap on the card, listen, and speak."; toque revela "armchair" | Mosaico | — |
| E017 | 1527 bloco 9 (tela) | Arrastar; Check → vermelho/verde; Try again; Solve → ordem correta; Continue | Feedback local | Teste reversível |
| E018 | 1527 bloco 14 | "Listen carefully to each sentence and then read them." + 8 frases | Gramática por exemplos | Livro não verificado |
| E019 | 1527 blocos 17–18 | "Look at the images from this section… come back to Wiz.tab"; match com 4 imagens | Dependência do livro; nome Wiz.tab | — |
| E020 | 1527 bloco 19 | Frases com [colchetes]; "go back to the Learning Objectives… check on your book" | Chunks; autoavaliação | — |
| E021 | 1527 bloco 20 | Workbook ex. 1–3; Wiz.me Speaking Practice | Homework externo | — |
| E022 | Lição 1526 (Welcome) | Recall; 10 batches com metas PT; Conversation Practice; Welcome Game; Wiz.pen; Class Preparation | Lição de abertura | — |
| E023 | Lição 1534 (Review 1) | 19 blocos | Anatomia Review | — |
| E024 | 1534 blocos 1–6 | Review Game; Pinpoint 28 frases; Maze "without consulting your book"; Practice; can-do | Recuperação cumulativa | — |
| E025 | Lição 1530 (Lesson 64) | Output; Remember; Read & Role-Play; substituição EN; "Change… using nobody"; interrogativa; There and Around; Wiz.me Recording; Unlock | Anatomia Output | — |
| E026 | Lição 1528 (Lesson 62) | Output; Listen & Number; listen_and_choose yes/no; Speak Right Now; negativa | Variação Output | UI parcialmente vista |
| E027 | Lição 1529 (Lesson 63) | Input; abre com Self-assessment sobre lições anteriores; match_the_sentences | Recuperação no Input | — |
| E028 | Lição 1593 (Lesson 117) | Input; 16 blocos; verbos sem PT; pistas EN; "conference / #"; Pronunciation Practice vr | Fim do curso; L1 reduzido | — |
| E029 | Lição 1597 (Review 10) | image_phrase_type; Self-assessment (SB); diálogo em 10 min | Variação Review | — |
| E030 | `/classes/list` (W2) | 10 batches, Lessons 1–60; "You haven't finished any lessons" | Livro W2 | — |
| E031 | Lição 1295 (Useful Language, W2) | Recall; instruções em PT; 37 expressões; "Useful Langague" | Início do curso em PT | — |
| E032 | Lição 1288 (Lesson 1, W2) | Input; 25 blocos; instruções PT; exemplos "comer / to eat / Eu como. / I eat." | Input inicial | — |
| E033 | 1288 bloco 1 (tela) | "Start Recording"; "0 de 3 tentativas" | Pronúncia gravada | Não gravado |
| E034 | Bundle JS | Envio de áudio para "SpeechAce"; `score_type` "scoring speech" se section = Unlock, senão "scoring text" | Pontuação de fala | Código lido, não executado |
| E035 | Bundle JS | `nextBlock` → `trackUsage`; fim → `trackUsage`, `setupUsageProgressTracker`, `checkCompleteness`; POST/PATCH `/usage`, `/v1/metrics` | Regras de progresso | Não executado |
| E036 | Rede | GETs de progresso por `lessonIds` e `blockIds`; nenhuma escrita nos intervalos monitorados | Leitura de progresso; inspeção sem escrita | Monitoramento reinicia a cada recarga |
| E037 | Storage | Chaves `currentBookId`, `currentBookName`, `blockName`, `progress_tracker_start_time`; sessão `last-accessed-lessons` | Estado do cliente | Só nomes de chaves lidos |
| E038 | Player | Auto Play desligado → intervalos cinza; volta ligado após recarga | Persistência do Auto Play | — |
| E039 | 1527 bloco 4 (tela) | "mover, mudar" acima; "to move" em destaque | Template static_pt | Temporização não verificada |
| E040 | Lista → Lesson 61 | Abriu em `/lesson/1527/20` | Retomada de posição | — |
| E041 | Estado React | `lType`: Input, Output, Review, Recall | Tipologia de lições | — |
| E042 | Itens de instrução | `characters`: NEW W4, Teens 4, Teens 4 HA | Conteúdo compartilhado | Semântica inferida |
| E043 | Rede | `wiztab-integration-service…/api/books/30/lessons?content=backbone`; `catchup-progress…/v2/progress/…`; CDN CloudFront para imagens e áudios | Serviços envolvidos | — |
| E044 | Rede | Book 30 e book 23, 71 IDs de lição cada; `totalLessons=71`; `catchupId 1` | Inventário de lições | — |
| E045 | 1527 blocos 9 e 18 | `complement.palavras`; `pt:"#"` em match | Dados de templates | — |
| E046 | 1534 blocos 7–16 (tela + dado) | `frases` com `[]`, `palavras`; opções em imagem; "Type here"; Check Answer | Lacuna do Review | Correção não testada |

---

## 19. Cobertura da investigação, lacunas e pendências

### 19.1. Números

| Universo | Total conhecido | Inspecionado | Observação |
|---|---|---|---|
| Rotas do front-end | 14 | 3 abertas; 11 identificadas no código | Login/embed exigem token |
| Livros na conta | 2 | 2 | — |
| Batches | 20 | 20 (títulos e intervalos); 2 listas de lições abertas | — |
| Lições NEW W4 | 71 | 8 (1526, 1527, 1528, 1529, 1530, 1534, 1593, 1597) = 11% | Amostra intencional |
| Lições NEW W2 | 71 | 2 (1295, 1288) = 3% | Amostra intencional |
| Tipos de lição | 4 | 4 | — |
| Templates no código | 54 | 20 vistos em dados; 8 vistos na tela | — |

**Critério de amostragem:** cobrir os quatro tipos de lição, início e fim de cada livro, Input e Output consecutivos do mesmo batch, primeiro e último Review.

### 19.2. Áreas pendentes ou não verificadas
- 132 lições não abertas, incluindo todos os batches intermediários e todos os Reviews do W2.
- Lessons 65 e 66 (alternância Input/Output não confirmada nelas).
- UI de `match`, `match_the_sentences`, `listen_and_choose`, `maze`, `image_phrase_type`, `sentences_list`, `single_card`, `simple_text_highlighted`.
- Correção do `fill_the_blank`, gravação de voz, conteúdo dos vídeos.
- Função exata de `duration` e do multiplicador de intervalo.
- Regra precisa de conclusão (lida no código, não executada).
- Rotas de login e embed; apps Wiz.me e Wiz.pen; livro impresso e Workbook.

### 19.3. Risco residual de alteração de dados
Durante a inspeção, a lição **Useful Language (W2)** ficou aberta alguns instantes com Auto Play ligado (padrão do player) antes de eu desligá-lo. Pela regra do código, se o primeiro bloco terminou, um registro de tempo de uso desse bloco pode ter sido enviado. A Home do W2 continuou exibindo "You haven't finished any lessons" e o W4 manteve "2 lessons completed" após a inspeção, então o status de conclusão não mudou. Nenhuma outra ação de escrita foi executada intencionalmente.

### 19.4. Conclusões que exigem confirmação
RF-101 a RF-104; hipótese de CEFR (4.5); hipótese de que resultados do Written Part não são consolidados (11.2).

---

## 20. Anexos

### A. Templates registrados no front-end (54)

instruction, femalemale, malefemale, femaleCouple, double_sentence_en, double_sentence_static_en, double_sentence_static_pt, double_sentence_pt, simple_sentence, simple_sentence_vr, double_sentence_highlighted_en, simple_text_highlighted, sentences_list, speak_right_single, linking_sounds, words_in_context_single, words_in_context_double, web_talk, conversation_in_trio, conversation_in_two, text_dialogues_illustrated, fluency_in_pairs, image_audio, image_subtitle, text_pages_illustrated, mosaic_pt, mosaic_en, irregular_verbs, read_and_match, listen_and_match, match, image_carousel, single_card, irregular_verbs_test_yourself, speak_right_double, text_pages_highlighted, audio, prePost_video, text_pages_scrambled, workbook, dialog_and_role_play, listen_and_drag_to_put_in_order, put_in_order_word_sentences, put_in_order_words_sentences, listen_and_choose, maze, song, text_dialogue_drag_drop, lead_in_text, match_the_sentences, choose_correct_answer, image_phrase_type, video_subtitle, fill_the_blank.

Observação: os dados usam `mosaic_2_en` e `mosaic_2_pt`, nomes que não aparecem nesta lista de `case`; o tratamento deles ocorre em outro ponto do código (não localizado).

Templates presentes em dados inspecionados (20): prePost_video, image_audio, image_subtitle, double_sentence_static_en, double_sentence_static_pt, audio, mosaic_2_en, mosaic_2_pt, simple_sentence, simple_sentence_vr, put_in_order_words_sentences, match, match_the_sentences, simple_text_highlighted, single_card, listen_and_choose, sentences_list, maze, fill_the_blank, image_phrase_type.

### B. Mapeamento de IDs de lição (NEW W4, book 30)

Ordem retornada pela requisição de progresso: 1526 (Welcome), 1527–1532 (Lessons 61–66), 1534 (Review 1), 1535–1540 (67–72), 1541 (Review 2) … 1591–1596 (115–120), 1597 (Review 10). O par 1579/1578 aparece invertido na lista. Verificados diretamente: 1526, 1527, 1528, 1529, 1530, 1534, 1593 (= Lesson 117), 1597. O restante é **inferência** pela contagem.

### C. Mapeamento de IDs de lição (NEW W2, book 23)

Ordem retornada: 1295, 1288, 1289, 1296, 1297, 1298, 1299, 1294, 1300 … 1362. Verificados: 1295 = Useful Language; 1288 = Lesson 1. A posição de 1294 sugere Review 1 (**hipótese**).

### D. Exemplo de item de dado (Lesson 61, bloco 3)

```json
{
  "id": 317233,
  "type": "translation",
  "en": " to move",
  "pt": "mover, mudar",
  "sound": "408025.ogg",
  "sound_mp3": "408024.mp3",
  "duration": 3,
  "illustration": null,
  "picture": null
}
```

### E. Exemplo de sequência de drill (Lesson 61, bloco 5, itens 0–13)

```
instruction  "Excellent. Now listen to the example:"
drill        "mover"
drill        "to move"
instruction  "So, how do you say..."
drill        "mover"
drill        "to move"
instruction  "Got it?"
instruction  "Great! Now listen carefully and speak."
drill        "I move."
instruction  "One more time, to reinforce."
drill        "I move."
instruction  "So, how do you say..."
drill        "Eu movo. / mudo"
drill        "pôr, colocar"
```
