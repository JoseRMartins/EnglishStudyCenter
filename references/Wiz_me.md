# Auditoria da plataforma de estudos de inglês — Wiz.me (curso NEW W4)

> Engenharia reversa documental, pedagógica e funcional.
> Data da inspeção: 01/12/2026 · Sessão autenticada do aluno · Ponto de entrada: `https://app.newwizme.com.br/learning`
> Modo de trabalho: somente leitura. Nenhuma resposta foi enviada, nenhum item foi pulado, nenhuma configuração foi salva. A abertura dos players gerou apenas requisições `GET` (verificado, [E033]).

---

## 1. Resumo executivo

**O que é.** O Wiz.me (rodapé: "Copyright 2026 © Wizard by Pearson") é o ambiente digital de prática que acompanha o livro impresso da escola. A sessão inspecionada está matriculada no curso **NEW W4**, que se declara equivalente a **GSE 30–42** na Escala Global de Inglês da Pearson [E026]. O curso faz parte de uma escada de cursos W2 → W4 → W6 → W8 → W10 → W12 [E026].

**Lógica de aprendizagem em uma frase.** O livro é dividido em 10 **Blocos**; cada Bloco tem 6 **Lessons** numeradas (61–120) e 1 **Review**; as Lessons alternam dois modelos: a lição **ímpar apresenta** (2–3 verbos-âncora, vocabulário, frases úteis, um ponto gramatical, frases de "vida real") e a lição **par converte** o mesmo conteúdo em produção oral guiada (fluency drills, role-plays, perguntas pessoais, gravação de diálogo) e avança um episódio de uma história seriada ("There and Around"). A Review recicla o Bloco inteiro com teste sorteado, autoavaliação "I can…", flashcards de imagem e vídeo com dublagem [E006–E008, E030, E031].

**Métodos identificados (por força da evidência).**
- *Confirmados pelo funcionamento:* prática de recuperação com feedback imediato (Class Prep, Extra Activities, Homework Online, Let's Check), drills de transformação estrutural (afirmativa ↔ negativa ↔ interrogativa; presente → passado → futuro), **drill de substituição com tradução PT → EN falado** (Oral Practice), repetição de modelo com **reconhecimento de voz e nota de inteligibilidade** (Pronunciation Practice), exposição auditiva ao conteúdo do livro (Audio Pack), autoavaliação por descritores "can-do", teste diagnóstico idêntico no início e no fim (Diagnosis Pre/Post), gamificação por estrelas/medalhas e meta diária de minutos [E009–E025].
- *Não encontrados:* repetição espaçada com agendamento, desbloqueio condicionado a desempenho, adaptação de conteúdo ao desempenho, explicação gramatical em texto dentro do app.

**O que caracteriza o sistema.** É um **sistema de prática complementar à aula presencial**, não um curso autônomo: não há telas de explicação teórica; a gramática é apresentada por frases-modelo em áudio e praticada por manipulação. Tudo fica desbloqueado desde a matrícula (`unlockedAt` idêntico para todos os itens) — a sequência é sugerida pela interface, não imposta [E004].

**Cobertura real.** Estrutura completa do curso (1 curso, 12 seções de topo, 71 nós de lição (60 Lessons, 10 Reviews e a Welcome Lesson)) inventariada via dados carregados pelo próprio app. O Student's Book audio — que expõe a espinha curricular de cada lição — foi lido para **70 de 70** Lessons/Reviews. Foram identificados 18 tipos de atividade em uso (mais 1 que só existe no código): 15 tiveram os itens lidos em pelo menos uma amostra, 2 (vídeo e dublagem) foram vistos só pela interface e 1 (resultado do diagnóstico) não carregou. Não foram observados ao vivo: tela de correção após resposta, tela final de atividade, resultado de pronúncia e resultado do diagnóstico, porque exigiriam enviar respostas (ver §19).

---

## 2. Mapa completo do site

### 2.1 Navegação global
- **Barra lateral fixa:** Início (`/`), Curso (`/learning`), Progresso (`/progress`), Conta (`/account`).
- **Cabeçalho:** sino de notificações; menu ☰ com troca de curso (Inglês NEW W2 / Inglês NEW W4), idioma da interface (EN / ES / PT), Configurações da conta, FAQ & Suporte, Termos e Condições, Políticas de privacidade, Fechar sessão, links sociais (Spotify, TikTok, Facebook, Instagram, Twitter) [E029].

### 2.2 Tabela de páginas e rotas

| Nome | Rota | Função | Área superior | Conteúdo | Status |
|---|---|---|---|---|---|
| Início | `/` | Painel: banners, curso atual, meta diária, contagem de aulas, medalhas, playlists | — | Painel | Concluído [E027] |
| Curso | `/learning` | Mapa do curso: card de progresso + cards de Intro, Blocos 1–10, Final | — | Índice | Concluído [E001] |
| Seção/Unidade | `/units/[unit-id]/resources` | Lista de recursos de uma seção sem lições (Intro) | Curso | Índice | Concluído |
| Lição | `/units/[unit-id]/book-lesson/[lesson-id]` | Abas com as lições do Bloco + grade de cards de atividade | Curso › Bloco | Índice | Concluído (71/71 carregadas) |
| Recurso-seção | `/units/[unit-id]/resources/[resource-id]` | Subcards de uma atividade composta (Speaking Practice, Audio Pack, Video) | Lição | Índice | Concluído |
| Player | `/resources/[id]/exercises?returnTo=…` | Execução de qualquer atividade (exercícios, áudio, vídeo, gravação) | Lição | Atividade | Parcial — itens lidos, respostas não enviadas |
| Progresso | `/progress` | Atividade semanal, aulas online, nível do curso/GSE, medalhas | — | Indicadores | Concluído [E025, E026] |
| Conta | `/account` | Abas Perfil, Avatares, Temas, Senha, Seus objetivos | — | Configuração | Parcial (só "Seus objetivos" aberto) [E028] |
| Notificações | painel do sino | Lista de notificações (ex.: medalha obtida) | — | Painel | Concluído [E035] |

### 2.3 Serviços de dados observados (somente leitura)
O front-end (Next.js) consome um BFF em `bff-prd.newwizme.com.br/bff/` com quatro serviços visíveis: `content-management` (árvore de conteúdo e slides), `progress-tracking` (progresso, último caminho visto, progresso de slides), `notifications` e `profiles`/`courses` (cursos do perfil, conquistas não vistas). Imagens via imgix e áudios/vídeos em CDN/S3 [E002, E013]. Isso descreve o que a página carrega, não o esquema do servidor.

---

## 3. Arquitetura pedagógica e hierarquia dos materiais

### 3.1 Entidade única e recursiva
Todo nó do curso é um `learning-resource` com `learningResourceType`, `category` (`section` = contém filhos; `slide` = contém itens executáveis), `order`, `name`, `descendants` e `assets` [E002]. A hierarquia nasce da composição desses nós.

### 3.2 Árvore real (nomes e ordem originais)

```
NEW W4  (course, code NEW_W4)
├── Intro  (intro)
│   ├── Zero Class            (zero_class · vídeo de boas-vindas)
│   └── Diagnosis Pre         (diagnosis_pre · 25 itens)
├── Bloco 1  (unit)
│   ├── Welcome Lesson        (welcome_lesson) └── Speaking Practice (pronunciation_practice · 5)
│   ├── Lesson 61  ─ modelo A (apresentação)
│   ├── Lesson 62  ─ modelo B (prática/comunicação)
│   ├── Lesson 63  ─ A
│   ├── Lesson 64  ─ B
│   ├── Lesson 65  ─ A
│   ├── Lesson 66  ─ B
│   └── Review 1   ─ modelo R (revisão)
├── Bloco 2 … Bloco 10   (mesma forma: 6 Lessons A/B alternadas + Review n)
│       Bloco 2: 67–72 · Bloco 3: 73–78 · Bloco 4: 79–84 · Bloco 5: 85–90
│       Bloco 6: 91–96 · Bloco 7: 97–102 · Bloco 8: 103–108 · Bloco 9: 109–114 · Bloco 10: 115–120
└── Final  (final)
    ├── Diagnosis Post                    (diagnosis_post · 25 itens)
    └── Diagnosis pre and post results    (diagnosis_pre_and_post_result)
```

### 3.3 Composição de cada modelo de lição

```
Modelo A — Lesson ímpar (61, 63, … 119)
├── Class Prep            (class_prep · 7–16 itens)
├── Extra Activities      (extra_activity · 7–17 itens)
├── Speaking Practice     (section)
│   ├── Pronunciation Practice (5 itens, voz)
│   └── Oral Practice          (12 itens, voz + tradução/substituição)
└── Audio Pack            (section)
    ├── Workbook              (faixa(s) do workbook impresso)
    └── Student's Book        (6 seções: Verbs · New Words · Useful Phrases · Grammar · Real Life · Check it out!)

Modelo B — Lesson par (62, 64, … 120)
├── Homework Online       (online_exercise · sempre 20 itens sorteados)
├── Recording             (recording · 1 diálogo para gravar e enviar)
├── Speaking Practice     (pronunciation_practice · 5 itens)
└── Audio Pack            (studentbook_audio · 2–5 seções de prática oral + There and Around)

Modelo R — Review n
├── Let's Check           (lets_check · 25 itens sorteados)
├── Speaking Practice     (pronunciation_practice · 5–6 falas da história)
├── Audio Pack            (Workbook + Student's Book "Pinpoint": 22–35 frases do Bloco)
├── Self-assessment       (5–7 descritores "I can…")
├── Pictionary            (17–39 cartões imagem → palavra)
└── Video                 (section: There and Around + Dubbing)
```
Fonte: inventário das 72 lições [E006–E008, E030]. Os números `order` dentro da lição A são 1, 3, 5, 6 — os valores 2 e 4 não aparecem para o aluno (hipótese: posições reservadas a recursos de professor ou removidos).

### 3.4 Relações
- Lesson A e a Lesson B seguinte formam **um par sobre o mesmo ponto gramatical** (ex.: 61 apresenta *There is/are*; 62 pratica *There is/are* oralmente) [E030].
- A história **There and Around** atravessa as três Lessons B de um Bloco, acumulando falas, e reaparece na Review como vídeo, dublagem e pronúncia [E031].
- **Review** recicla todo o Bloco; **Diagnosis Pre/Post** cobre o livro inteiro com o mesmo teste [E022].
- Não há conteúdo compartilhado entre Blocos; a reciclagem ocorre por reaparecimento de vocabulário em frases novas (ex.: *tidy/messy* de L61 voltam em L71 e R2).

---

## 4. Níveis, fases e etapas de aprendizagem

### 4.1 Tabela comparativa

| Etapa | Posição | Objetivo pedagógico | Conteúdo | Critério de avanço observado |
|---|---|---|---|---|
| Intro | 1ª | Orientar o aluno e medir o ponto de partida | Zero Class (vídeo PT/EN), Diagnosis Pre (25 itens de toda a gramática do livro) | Nenhum bloqueio [E004] |
| Bloco 1–10 | 2ª–11ª | Ensinar 3 pontos gramaticais e ~3 campos lexicais por Bloco | 3 pares A/B + Review | Nenhum bloqueio; card muda para "Concluído" [E001] |
| Welcome Lesson | só no Bloco 1 | Fórmulas de cortesia | 5 frases para pronunciar | — |
| Review n | fim de cada Bloco | Reciclar e autoavaliar o Bloco | Let's Check, Pinpoint, Self-assessment, Pictionary, Video | — |
| Final | 12ª | Medir ganho | Diagnosis Post (= Pre) + resultados comparados | — |

### 4.2 Nível e correspondência com CEFR
- **Confirmado:** W4 "se compara ao seguinte nível de GSE: GSE 30–42" [E026].
- **Inferência forte:** na tabela pública da Pearson, GSE 30–35 corresponde a A2 e 36–42 a A2+; logo W4 ≈ **A2/A2+** do CEFR. A tela não menciona CEFR.
- **Hipótese:** a numeração 61–120 continua o livro anterior (Lessons 1–60), o que sugere que cada W tem 60 lições e que W2 cobre 1–60. O NEW W2 aparece no perfil com `childrenCount: 0` e não foi aberto.

### 4.3 Como a dificuldade evolui
A complexidade cresce pela gramática, não pelo formato das atividades (os formatos são idênticos do Bloco 1 ao 10 [E034]). Sequência verificada:

1. B1 *There is/are* → pronomes indefinidos *-body* → pronomes objeto + *can't find*
2. B2 *was/were* afirmativa → perguntas → *wh-questions*
3. B3 *whose* + possessivos → *past continuous* → perguntas no *past continuous*
4. B4 *simple past* afirmativo (irregulares) → *there was/were* → regulares
5. B5 *simple past* negativo → interrogativo → *-where* + discurso indireto elementar (*told me*)
6. B6 *can/can't* → *could* → *would like*
7. B7 *How + adjetivo* → comparativo (*more/as…as*) → comparativo *-er/-ier*
8. B8 superlativo *the most* → *-est*/irregulares → *far/much* + comparativo
9. B9 futuro *will* → *won't*/perguntas → *Will you…?* + usos de *get*
10. B10 *going to* afirmativo → negativo/interrogativo → *going to* em compras

Há reciclagem explícita: B6 L96 retoma a pronúncia do *-ed* (passado regular dos B4–B5); B10 L115 Oral mistura passado (*I finished*) com *going to*.

---

## 5. Currículo e inventário dos conteúdos

### 5.1 Tipos de conteúdo encontrados

| Categoria | Onde aparece | Como é apresentada | Como é praticada | Onde é revisada |
|---|---|---|---|---|
| Verbos-âncora (2–3 por lição A, com passado a partir do B4) | SB › Verbs | Áudio + texto | Oral Practice (substituição), Class Prep | Pinpoint, Let's Check |
| Vocabulário temático (10–16 por lição A) | SB › New Words | Áudio palavra a palavra | Class Prep (definição + imagem), Extra (anagrama com áudio), Pictionary | Pictionary, Let's Check |
| Chunks / expressões idiomáticas / phrasal verbs (3–4) | SB › Useful Phrases | Frases em áudio (ex.: *What a mess!*, *get along*, *turn down*, *go for it*) | Pronunciation, Oral Practice | Pinpoint |
| Gramática | SB › Grammar (6–10 frases-modelo) e Check it out! (quadros) | Somente exemplos em áudio; sem regra escrita | Extra (transformação), Homework (transformação), Fluency/Speak Right Now (oral) | Let's Check, Diagnosis |
| Frases contextualizadas | SB › Real Life (8–14) | Áudio | Oral Practice | Pinpoint |
| Listening | Lição B: Listen and number/answer/write/mark/complete; Workbook audio | Faixa longa ligada ao exercício do livro impresso | Resposta no livro (não no app) | — |
| Speaking | Pronunciation, Oral Practice, Recording, Dubbing, Fluency, Role-play, Questions | Áudio-modelo, voz do aluno | Reconhecimento de voz; upload de gravação | Review |
| Reading | Lição B: Read and talk (texto curto) + Take a look (glossário palavra \| definição) | Texto | Discussão em aula | — |
| Pronúncia segmental | L72 (where/were/we're, -ear, -ir), L96 (-ed /ɪd/ /d/ /t/) | Listas de contraste | Listen and mark / choose | — |
| Narrativa seriada | There and Around | Diálogo acumulado em áudio, depois vídeo | Recording, Pronunciation (Review), Dubbing | Review › Video |
| Autoavaliação | Review › Self-assessment | Descritores "can-do" | Escolha I can / I'm not sure | — |

### 5.2 Inventário por Bloco (resumo; tabela lição a lição no Anexo A)

| Bloco | Lessons | Gramática | Campos lexicais | Enredo There and Around |
|---|---|---|---|---|
| 1 | 61–66 | There is/are; somebody/anybody/nobody; object pronouns | móveis e arrumação; tipos de moradia; objetos perdidos | mudança para um *studio apartment* |
| 2 | 67–72 | was/were (+, –, ?, wh-) | emoções; estações; clima; caráter; relacionamentos | encontro romântico ("Can I walk you home?") |
| 3 | 73–78 | whose/possessivos; past continuous | TV e séries; gêneros de filme/música; redes sociais | entrega de pizza atrasada + spoiler |
| 4 | 79–84 | simple past afirmativo; there was/were | comida e bebida; lugares da cidade; viagem e aeroporto | cancelamento de viagem |
| 5 | 85–90 | simple past negativo e interrogativo; somewhere/anywhere; told | trabalho; escola; casamento e família | Lina na academia |
| 6 | 91–96 | can; could; would like | habilidades linguísticas; natureza e movimento; fitness | programa de intercâmbio |
| 7 | 97–102 | How + adj; comparativos | aparência física; personalidade | anúncio/inscrição |
| 8 | 103–108 | superlativos; far/much + comparativo | pagamento e serviço; adjetivos; material escolar/escritório | compras no shopping |
| 9 | 109–114 | will / won't / Will you…? | telefone e tecnologia; comunicação; atenção e permissão | reencontro, celular quebrado |
| 10 | 115–120 | going to | universidade; eventos; compras | dividir um bagel |

### 5.3 Quantidades verificadas
- 10 Blocos × (6 Lessons + 1 Review) = 70 + Welcome Lesson = **71 nós de lição**, + Intro (2) + Final (2).
- O painel conta **70 aulas** (Lessons + Reviews) [E027].
- Itens por atividade (de `childrenCount`): Class Prep 7–16; Extra 7–17; Oral Practice 12; Pronunciation 5 (6 em algumas Reviews); Homework Online 20; Recording 1; Let's Check 25; Self-assessment 5–7; Pictionary 17–39; Diagnosis 25.

---

## 6. Critérios de seleção e ordenação

| Critério | Status | Evidência |
|---|---|---|
| Ordem numérica fixa das Lessons (61→120) e dos Blocos (`order` 1–10) | Confirmado | [E002, E003] |
| Alternância apresentação (ímpar) / prática (par) | Confirmado em 30/30 pares | [E006, E007, E030] |
| Progressão gramatical do simples ao complexo, com cada tempo verbal em 3 passos (afirmativa → negativa → interrogativa/wh-) | Inferência forte | sequência dos Blocos 2, 5, 9, 10 [E030] |
| Vocabulário escolhido por **campo semântico** ligado a situações do dia a dia | Inferência forte | New Words de todas as lições A |
| Verbos-âncora em pares semânticos ou opostos (*lose/find*, *lend/borrow*, *buy/sell*, *arrive/leave*) | Inferência forte | Verbs de B1, B8, B10 |
| Introdução de irregulares do passado acompanhando o tema (*drink/drank, eat/ate* em comida) | Inferência forte | B4 |
| Reciclagem em espiral: vocabulário reaparece em atividades de Blocos posteriores e nas Reviews | Confirmado em amostras | L61 → L62 Homework → R1 Pinpoint/Let's Check |
| Frequência de uso na língua | Não verificado | nenhuma marcação de frequência |
| Ordem por desempenho do aluno | Não encontrado | nenhum conteúdo muda com acertos |
| Ordem dos itens dentro de Homework Online e Let's Check | Sorteio de um banco maior (inferência forte) | posições 2…52 com 20 itens; 1…53 com 25 itens e repetições [E015, E016] |
| Ordem das alternativas | Embaralhada na renderização (inferência forte) | mesma questão exibida em ordens diferentes no Pre e no Post [E022] |

**Ordem visual × ordem exigida.** A interface mostra lições em abas da esquerda para a direita e cards em grade; o botão "Continuar aprendendo" leva ao último caminho visto. Nada impede abrir a Lesson 120 antes da 61: todos os nós têm o mesmo `unlockedAt` (27/03/2024) [E004]. A sequência é **sugerida**, não obrigatória.

---

## 7. Metodologias de ensino identificadas

Classificação: **Declarado** (texto da plataforma) · **Forte** (funcionamento observado) · **Sugerido** · **Não verificado/encontrado**.

| Método | Mecanismo concreto no site | Onde | Grau |
|---|---|---|---|
| Prática de recuperação (*retrieval practice*) | O aluno escolhe, digita, ordena ou associa antes de ver a correção; Let's Check e Homework retomam itens do Bloco | Class Prep, Extra, Homework, Let's Check | Forte [E009, E010, E015, E016] |
| Recuperação ativa (*active recall*) | Pictionary mostra só a imagem; a palavra aparece ao tocar | Review › Pictionary | Forte [E019] |
| Drill de substituição (audiolingual) | Frase-modelo + palavras de substituição: "I Want To Move To The U.S. / … / Itália / Alemanha" → o aluno diz a frase e as variantes | Oral Practice | Forte [E012] |
| Tradução e retrotradução oral (PT → EN) | Instrução "Translate and record the phrase."; parte dos itens só em português ("O Quarto Dela Está Arrumado. / Bagunçado / Sujo") | Oral Practice | Forte [E012] |
| Drills de transformação estrutural | "Change into negative. Use contractions.", "Change into affirmative.", "Change into interrogative form.", Fluency presente → passado → futuro | Extra, Homework, Diagnosis, SB das lições B | Forte |
| Imitação de modelo com reconhecimento de voz | "Repita a frase abaixo.", áudio a 0,5×/1×/1,5×, botão de microfone; nota em 5 faixas (Excellent … Poor) e feedback por palavra sublinhada | Pronunciation Practice | Forte (nota observada no código, não na tela) [E011, E023] |
| Ensino de gramática **implícito/indutivo por frases-modelo** | Grammar e Check it out! são listas de exemplos e quadros (ex.: "as big as / more intelligent than"), sem regra escrita | SB de toda lição A | Forte [E013] |
| Abordagem lexical (chunks) | Seção Useful Phrases sempre presente com expressões fixas (*What a mess!*, *Let's make a toast*, *go for it*, *get along*) | SB lição A | Forte |
| Ensino baseado em contexto / narrativa | Real Life (frases situacionais) + história seriada There and Around | SB, Recording, Video | Forte [E031] |
| Ensino comunicativo | Role-play, Questions about you, Questions in trios, Talk to your friend — tarefas para aula com colegas; o app só fornece o áudio | SB lição B | Sugerido (a interação real ocorre fora do app) |
| Scaffolding | Opções de múltipla escolha antes de digitação; áudio em velocidade reduzida; word bank; anagrama com áudio | vários | Sugerido |
| Autoavaliação metacognitiva | "I can…" / "I'm not sure if I can…" | Review › Self-assessment | Forte [E018] |
| Avaliação diagnóstica pré/pós | Mesmo teste de 25 itens no início e no fim, com "Não sei" para não chutar | Intro e Final | Forte [E022] |
| Gamificação | Estrelas por Bloco → medalhas em 6 categorias → troca por avatares; meta diária de minutos e sequência | Progresso, Início | Declarado [E025, E027] |
| Repetição espaçada | Nenhuma fila, data de vencimento ou intervalo | — | Não encontrado |
| Mastery learning | Nada é bloqueado por desempenho | — | Não encontrado [E004] |
| Aprendizagem adaptativa | Itens sorteados não dependem de acertos observáveis | — | Não encontrado |
| Shadowing | Há áudio com velocidade ajustável e repetição, mas é repetição após o modelo, não simultânea | Pronunciation | Não verificado |
| Interleaving | Let's Check e Homework misturam formatos e pontos do Bloco em ordem sorteada | Review, Homework | Sugerido |

**Como os métodos se combinam.** O ciclo é *exposição a modelos em áudio → reconhecimento (escolher) → produção controlada escrita (digitar/ordenar) → produção controlada oral (repetir, traduzir, substituir) → produção semiaberta em aula (role-play, perguntas) → reciclagem no fim do Bloco → medição no fim do livro*. É uma herança clara do método audiolingual com camada comunicativa e gamificada.

---

## 8. Anatomia das lições e rotina de estudo

### 8.1 Chegada à lição
`/learning` → card do Bloco (estado: "Concluído", "Continuar" ou "Comece agora") → página do Bloco com abas das lições (Welcome Lesson, Lesson 61 … Review 1) → grade de cards da lição selecionada, cada um com estado ("Concluído", "Comece agora" ou fração como "1/2") [E001, E036]. O botão "Continuar aprendendo" do topo salta direto ao último recurso aberto (`last-learning-path-seen`) [E005].

### 8.2 Percurso real — Lesson 61 (modelo A)

1. **Class Prep** (11 itens) — 1/11 "Match to form full sentences." (associar 5 inícios a 5 finais: *When you clean up a place,* ↔ *you make it clean and tidy.*); 2–6 "Choose the correct option to fill in the blanks according to the picture." (*An ___ is a comfortable chair with side supports for a person's arms.* → *armchair* / *chair* / *dresser*); 7–11 "Choose the correct option according to the picture." (três frases quase iguais, só muda o adjetivo: *tidy/messy/broken*). Função: **pré-ensinar o vocabulário antes da aula** (nome "Class Prep") [E009].
2. **Extra Activities** (17 itens) — maze com perguntas *Is there…/Are there…*; 5 × "Change into negative. Use contractions." (*There are some broken desks… / ___ broken desks…* → *There aren't any*); 5 lacunas com imagem; 5 × "Put in order to form the correct sentence." (*mess! a What* → *What a mess!*). Função: **prática da gramática da lição + reciclagem do vocabulário** [E010].
3. **Speaking Practice › Pronunciation Practice** (5 itens) — "Repita a frase abaixo." com frases de Useful Phrases/Real Life (*What a mess!*, *Put away these clothes in the closet, please.*) [E011].
4. **Speaking Practice › Oral Practice** (12 itens) — "Translate and record the phrase.": progressão de verbo isolado (*I Move. / Eu Movo. / Mudo*) para frases com a gramática da lição (*There Aren't Any Coffee Tables At This Store. / … / Sapatos / Camisetas*) [E012].
5. **Audio Pack › Workbook** — faixa "2. Listen And Complete." do workbook impresso [E014].
6. **Audio Pack › Student's Book** — player com Autoplay e seis seções: Verbs (*to move / to put*), New Words (11 itens), Useful Phrases (4), Grammar (8), Real Life (11), Check it out! (6) [E013].

### 8.3 Percurso real — Lesson 62 (modelo B)
1. **Homework Online** (20 itens sorteados) — maze "Match the sentences." (*That is a messy kitchen.* ↔ *We can't cook there.*), 10 × "Change into affirmative." (*Your kitchen isn't dirty. / Your kitchen ___ dirty.* → *is*), múltipla escolha, lacunas, *put in order* [E015].
2. **Recording** — "Read and record." com imagem e as duas falas do episódio 1 de There and Around; botão "Carregar diálogo" [E017].
3. **Speaking Practice** (5 itens de pronúncia).
4. **Audio Pack › Student's Book** — Listen and number (faixa para exercício do livro), Speak Right Now (*Is there a coffee table in the living room? / Yes, there is.*), There and Around (2 falas).

### 8.4 Percurso real — Review 1 (modelo R)
Let's Check (25 itens sorteados de ~53: maze 4, type in the blank 9, order sentence 4, fill in the blank 4, multiple choice 3, put in order 1) → Speaking Practice (6 falas da história) → Audio Pack (Pinpoint: 28 frases que reciclam L61–66) → Self-assessment (7 descritores: *name some furniture*, *describe some rooms in the house*, … *talk about things we need to find*) → Pictionary (39 cartões) → Video (There and Around "Moving to a new place" + Dubbing) [E016, E018–E020].

### 8.5 Rotina implícita
A divisão sugere uma rotina por aula presencial: **antes** da aula de uma lição A, Class Prep; **depois**, Extra Activities, Speaking e Audio Pack; na lição B, Homework Online (o nome "homework") e Recording para entregar. A plataforma não declara essa rotina; ela é inferida dos nomes (*Class Prep*, *Homework Online*, banner "Faça a lição de casa do seu livro direto na plataforma") [E027]. **Inferência forte.**

### 8.6 Conclusão de atividade
O código prevê uma tela final por tipo ("You finished Class Prep!", "You finished Online Exercises!" etc.) com "Right answers", "Wrong answers" e "Words learned", e um aviso de saída: o progresso é salvo até o último exercício concluído [E024]. Não foi exibida nesta auditoria.

---

## 9. Catálogo de exercícios e interações

Todos os itens têm `skipable: true` e são executados no mesmo player: título da atividade, contador "n/N", barra de progresso, botão de fechar (×), ícone de ajuda (i), rodapé com **Pular** e **Continuar**/**Confirmar resposta** (desabilitado até haver resposta) [E009].

| # | Tipo (`category`) | Estímulo | Resposta | Correção (dados) | Onde |
|---|---|---|---|---|---|
| 1 | **maze** | 5 fragmentos na coluna 1, 5 na coluna 2 | Ligar pares | Cada item da coluna 2 aponta para o par correto (`choiceId`); número limitado de tentativas ("Attempts left:"); esgotadas, mostra a solução ("The correct match… is the one we placed above") | Class Prep, Extra, Homework, Let's Check |
| 2 | **fill_in_the_blank** | Frase com lacuna (`{{id}}` no texto), muitas vezes com imagem; ou word bank de 5 opções ("Use the words below…") | Escolher a opção | `correct: true` em uma alternativa | todos os conjuntos de exercícios, Diagnosis |
| 3 | **multiple_choice** | Imagem + 3 frases quase idênticas, ou pergunta + 3 respostas | Escolher | `correct: true` | Class Prep, Homework, Let's Check, Diagnosis |
| 4 | **type_in_the_blank** | Frase-fonte "/" frase-alvo com lacuna | Digitar | Resposta única exata (ex.: *There aren't any*; *Did he visit them last year?*); no Diagnosis, digitar "?" quando não souber | Extra, Homework, Let's Check, Diagnosis |
| 5 | **order_sentence** | Palavras embaralhadas | Ordenar | Frase correta armazenada | Extra, Homework, Let's Check |
| 6 | **put_in_order** | Letras embaralhadas + áudio da palavra (0,5×/1,5×) | Ordenar letras (ditado de soletração) | Palavra correta (*rnedugrda* → *undergrad*) | Extra (fim do curso), Homework, Let's Check |
| 7 | **pronunciation_practice** | Frase + áudio-modelo com 3 velocidades | Gravar ("Clique para falar" / "Click to finish") | Reconhecimento de voz no servidor ("Checking your response"); faixas Excellent / Very Good / Good / Fair / Poor ("must be reattempted"); palavras sublinhadas com dica; até 3 tentativas "to accumulate a better score" | Speaking Practice, Welcome, Review |
| 8 | **oral_practice** | Frase EN e/ou PT + palavras de substituição + áudio | Traduzir e gravar | Mesmo mecanismo de voz (inferido; usa o mesmo botão) | Speaking Practice (lição A) |
| 9 | **recording** | Imagem + falas do diálogo | Gravar o diálogo e enviar ("Carregar diálogo", "Upload again", "Listen to your dialogue!!") | Não automática no que foi observado (hipótese: revisão pelo professor) | Lição B |
| 10 | **studentbook_audio** | Seções com lista de faixas | Ouvir (Autoplay) | Sem correção | Audio Pack |
| 11 | **workbook_audio** | Faixa do exercício do workbook | Ouvir | Sem correção (resposta no livro impresso) | Audio Pack |
| 12 | **self_assessment** | Descritor "can-do" | "I can…" / "I'm not sure if I can…" | Uma opção marcada `correct` (sem efeito pedagógico visível) | Review |
| 13 | **pictionary** | Imagem ("Touch the image.") | Tocar para revelar a palavra e seguir | Sem gabarito (`correct: false`) — cartão de recordação | Review |
| 14 | **there_and_around** (video) | Vídeo do episódio | Assistir ("Terminar") | — | Review › Video |
| 15 | **dubbing** | Vídeo | Dublar com microfone ("Watch and dub the video.") | Voz (mecanismo não observado) | Review › Video |
| 16 | **zero_class** | Vídeo + texto de boas-vindas | Assistir | — | Intro |
| 17 | **diagnosis_pre / diagnosis_post** | 25 itens (tipos 2, 3, 4) com opção "Não sei" | Responder / declarar não saber | Gabarito por item | Intro / Final |
| 18 | **diagnosis_pre_and_post_result** | Comparativo | Visualizar | Não carregou itens | Final |
| 19 | **test_time** | — | — | Existe no código, ausente no NEW W4 | — |

Também há no código um jogo "Who am I" ("the riddle is in Portuguese, but the answer is in English!") e um botão "I don't know" com exibição de "Right answer:" / "Your Answer:" após o erro [E023]; não apareceram no NEW W4.

**Feedback.** Mensagens previstas: "Correct answer 🎉" / "Wrong answer 😢"; no maze, "Wrong answer 😢 You no longer have attempts"; nos exercícios de voz, "No speech was detected, please repeat the recording" [E023]. Nenhuma explicação gramatical acompanha a correção: o feedback é certo/errado + resposta certa.

---

## 10. Revisão, memorização e retenção

| Mecanismo | Status | Regra observada |
|---|---|---|
| Review ao fim de cada Bloco | Confirmado | Posição fixa após a Lesson 6 do Bloco [E003] |
| Teste cumulativo sorteado (Let's Check) | Confirmado | 25 itens de um banco ≥53; parâmetro `attempt` na requisição sugere sorteio por tentativa [E016] |
| Homework Online sorteado | Confirmado | 20 itens de um banco ≥52 [E015] |
| Reaparição de vocabulário em frases novas | Confirmado | Pinpoint, Let's Check, Homework |
| Recordação imagem → palavra | Confirmado | Pictionary (vocabulário do Bloco) [E019] |
| Reaparição da história em múltiplas modalidades | Confirmado | áudio (lições B) → gravação → pronúncia → vídeo → dublagem [E031] |
| Repetição espaçada com intervalos | Não encontrado | nenhuma data de vencimento, fila ou revisão diária |
| Lista de erros / favoritos / itens difíceis | Não encontrado | — |
| Novas tentativas | Confirmado (código) | pronúncia: até 3 tentativas para melhorar a nota; maze: tentativas limitadas; registros de progresso têm campo `attempt` [E023] |

A retenção depende do **ciclo fixo do Bloco** (pré-aula → pós-aula → Review), não de um algoritmo.

---

## 11. Progressão, avaliação e acompanhamento

### 11.1 Estados
- Por nó: `unlockedAt`, `startedAt`, `finishedAt`, `childrenCount`, `completedChildrenCount`, `correctCount`, `wrongCount`, `skippedCount`, `attempt` [E004].
- Na interface: **Comece agora** (sem `startedAt`), **Continuar** (iniciado), **Concluído**, e fração (ex.: "1/2") em atividades compostas [E001, E036].

### 11.2 Regras confirmadas (condição → comportamento → resultado)
- Matrícula → todos os nós recebem o mesmo `unlockedAt` → **nada fica bloqueado**.
- Abrir qualquer recurso → registra o caminho em `last-learning-path-seen` → botão "Continuar aprendendo" aponta para ele [E005].
- Concluir filhos de um nó → `completedChildrenCount` sobe → card do Bloco vira "Concluído" quando `completed = children` (ex.: Curso 4/12 = Intro + Blocos 1–3) [E001].
- Pular item → `skippedCount` sobe (ex.: Extra Activities L61: 17 pulados) [E030].
- Sair do player → progresso salvo até o último exercício concluído [E024].

### 11.3 Inconsistências observadas
- Intro aparece "Concluído 2/2", mas seus filhos têm `completedChildrenCount 0` e `finishedAt null`.
- Lesson 61 consta como concluída (4/4), mas Extra Activities tem 17 itens pulados e 0 concluídos; várias lições B "concluídas" têm Homework Online com 0 itens feitos.
- Achiever of the Class mostra 1/70 estrelas, enquanto o painel conta 26/70 lições concluídas [E025, E027].
**Hipótese:** a conclusão de lição/atividade composta é marcada por visita ou por conclusão de *algum* filho, e as estrelas exigem critério mais rígido. Não verificável sem enviar respostas [E032].

### 11.4 Indicadores
- Curso: "33% concluída · 4/12 Blocos" [E001].
- Aulas Online: 26 concluídas / 20 em andamento / 24 a iniciar (de 70) [E027].
- Atividade Semanal: gráfico meta × realizado em minutos por dia, "Alterar Meta" [E025].
- Meta diária: "Pratique por 10 minutos para manter sua sequência" [E027]; configurável em Conta › Seus objetivos (dias da semana + minutos/dia) [E028].
- Medalhas (Progresso): Registro 1/1; Achiever of the Class 1/10 (1/70 estrelas); Ace of Initiative 0/10 (0/40); Super Speaker 0/10 (0/30); Stellar Listener 0/10 (0/40); Stand out Student 0/10 (0/40); "Trocar medalhas!" por avatares [E025].

### 11.5 Diagnóstico e personalização
Diagnosis Pre e Post são o mesmo teste de 25 itens; o resultado comparado fica no Final [E022]. Há no código um onboarding "Have you studied English before?" → "According to your test, you are at %s level." [E023], não exibido nesta conta. **Não foi encontrada** nenhuma alteração de conteúdo, ordem ou dificuldade com base em desempenho.

---

## 12. Idiomas, mídias e ferramentas auxiliares

### 12.1 Papel de cada idioma
- **Interface:** português (selecionável EN/ES/PT) [E029].
- **Instruções dos exercícios:** inglês ("Match to form full sentences.", "Change into negative…"), exceto Pronunciation Practice, em português ("Repita a frase abaixo.") [E009, E011].
- **Conteúdo:** inglês. O campo `translations.pt` dos itens repete o texto em inglês — não há tradução por item [E009].
- **Português como conteúdo:** só no Oral Practice (tradução PT → EN falada) e no Zero Class. A dependência do português **diminui** ao longo do curso: na L61 os itens trazem EN e PT; na L115 só EN + palavras de substituição [E012, E034].
- **Definições:** em inglês (Class Prep: *A ___ is a piece of furniture at which one can study…*; Take a look: *palavra | definição*).
- **IPA/transcrição:** não encontrado. Pronúncia ensinada por áudio e, pontualmente, por símbolos de terminação (/ɪd/ /d/ /t/ na L96).

### 12.2 Mídias e ferramentas
| Recurso | Função | Obrigatório? |
|---|---|---|
| Áudio-modelo com 0,5× / 1× / 1,5× | escuta e imitação | essencial nos itens de voz e put_in_order |
| Microfone + reconhecimento de voz | nota de pronúncia | essencial em Pronunciation/Oral/Dubbing |
| Upload de gravação | entrega de diálogo | essencial em Recording |
| Player de áudio com Autoplay e seções | ouvir o livro | Audio Pack |
| Imagens | ancorar significado de palavras | Class Prep, Pictionary, Diagnosis |
| Vídeo | história e dublagem | Review, Zero Class |
| Playlists externas (YouTube, Spotify) | input extra livre | opcional, fora do app [E027] |
| Livro impresso (Student's Book, Workbook) | onde estão os exercícios de listening e o texto completo | pressuposto pelo app |

Fornecedor do reconhecimento de voz: **não verificado**.

---

## 13. Experiência do aluno e fluxos de navegação

```mermaid
flowchart TD
    A[Início /] -->|Comece a aprender / Continuar aprendendo| B[Curso /learning]
    B --> C{Card}
    C -->|Intro| I[Zero Class + Diagnosis Pre]
    C -->|Bloco n| D[Página do Bloco: abas Lesson / Review]
    C -->|Final| F[Diagnosis Post + Results]
    D --> E{Modelo da aba}
    E -->|Lesson ímpar| A1[Class Prep → Extra → Speaking: Pron + Oral → Audio Pack: WB + SB]
    E -->|Lesson par| B1[Homework Online → Recording → Speaking → Audio Pack SB]
    E -->|Review| R1[Let's Check → Speaking → Pinpoint → Self-assessment → Pictionary → Video: T&A + Dubbing]
    A1 & B1 & R1 --> P[Player /resources/id/exercises]
    P --> Q{Item}
    Q -->|Responder| K[Feedback certo/errado]
    Q -->|Pular| S[skippedCount++]
    K & S --> N[Próximo item]
    N -->|último| Z[Tela final: acertos, erros, palavras aprendidas*]
    Z --> D
    P -->|× fechar| X[Confirmação de saída; progresso salvo]
```
`*` Tela final e feedback: previstos no código, não observados ao vivo.

**Pontos de decisão:** qual Bloco abrir (livre), qual aba (livre), qual card (livre), pular ou responder cada item. **Caminhos alternativos:** "Continuar aprendendo" (retomada direta), Progresso → medalhas, Conta → metas.

**Facilidades e obstáculos observados.** A mesma grade de 4 cards por lição reduz a carga de decisão. Por outro lado, o estado "Concluído" não reflete o que foi realmente feito (§11.3), o player não mostra a que ponto gramatical o item se refere, e não há como consultar o Student's Book em texto durante um exercício.

---

## 14. Modelo conceitual do conteúdo e regras funcionais

> **Observado** = campos vistos nas respostas carregadas pela página. **Proposto** = modelagem do auditor para uma reconstrução. Não é o esquema real do banco.

### 14.1 Entidades

| Entidade | Finalidade | Campos observados | Relações | Exemplo real |
|---|---|---|---|---|
| **LearningResource** (observado) | Qualquer nó da árvore | `id`, `order`, `learningResourceType`, `category` (section\|slide), `name`, `description`, `code`, `language`, `bookType`, `assets[]`, `descendants[]`, `updatedAt` | pai 1—N filhos (section); slide 1—N Slide | `{type: "class_prep", category: "slide", name: "Class Prep", order: 1}` |
| **Slide** (observado) | Um item executável | `position`, `contentType: "exercise"`, `exercise` | N—1 LearningResource(slide) | posição 1 de Class Prep L61 |
| **Exercise** (observado) | Conteúdo do item | `title` (instrução), `instructions`, `exerciseType{category,name}`, `content` (com marcador `{{choiceId}}` de lacuna), `skipable`, `asset`, `settings`, `choices[]` | 1—N Choice; 0..1 Asset | `content: "A ___ kitchen is a kitchen that is not clean."` |
| **Choice** (observado) | Alternativa, fragmento, resposta ou frase-alvo | `name`, `correct`, `column` (maze), `choiceId` (par no maze), `order`, `asset`, `translations{en,es,pt}` | N—1 Exercise | `{name: "armchair", correct: true}` |
| **Asset** (observado) | Mídia | `fileType`, `type`/`assetType` (image\|audio\|video), `category`, nome codificado (ex.: `WZ_W4_EE_BL1_L61_E1_ARMCHAIR`) | anexado a Resource, Exercise ou Choice | imagem de *armchair* |
| **Progress** (observado) | Estado do aluno por nó | `learningResourceId`, `attempt`, `correctCount`, `wrongCount`, `skippedCount`, `childrenCount`, `completedChildrenCount`, `unlockedAt`, `startedAt`, `finishedAt` | 1—1 por (aluno, nó, tentativa) | Class Prep L61: attempt 0, 8 certos, 3 errados |
| **SlideProgress** (observado, vazio nas amostras) | Resposta por item | não visível | N—1 Progress | `[]` |
| **LastPath** (observado) | Retomada | `currentPath[]` do recurso até o curso | — | studentbook_audio → Lesson 96 → Bloco 6 → NEW W4 |
| **Achievement/Medal** (observado na UI) | Gamificação | categoria, estrelas obtidas/total, medalhas obtidas/total | por Bloco | Achiever of the Class 1/10 |
| **Goal** (observado na UI) | Meta | dias da semana, minutos/dia | por aluno | 7 dias, 10 min |
| **Notification** (observado) | Aviso | `title`, `content`, `type` (badge_obtained), `publishDate`, `readDate`, `seenDate` | por aluno | "You got a new medal!" |

### 14.2 Dicionário de tipos de nó (`learningResourceType`)
`course`, `intro`, `unit`, `final`, `welcome_lesson`, `book_lesson`, `zero_class`, `diagnosis_pre`, `diagnosis_post`, `diagnosis_pre_and_post_result`, `class_prep`, `extra_activity`, `speaking_practice`, `pronunciation_practice`, `oral_practice`, `audio_pack`, `workbook_audio`, `studentbook_audio`, `online_exercise`, `recording`, `lets_check`, `self_assessment`, `pictionary`, `video`, `there_and_around`, `dubbing` (+ `test_time` só no código).

### 14.3 Dicionário de tipos de exercício (`exerciseType.category`)
`maze`, `fill_in_the_blank`, `multiple_choice`, `type_in_the_blank`, `order_sentence`, `put_in_order`, `pronunciation_practice`, `oral_practice`, `recording`, `studentbook_audio`, `workbook_audio`, `self_assessment`, `pictionary`, `zero_class` (+ vídeo/dubbing, cujo slide não foi lido).

### 14.4 Convenções de conteúdo observadas
- Lacuna: o texto contém `{{id-da-alternativa-correta}}`.
- Transformação: `"frase-fonte / frase-alvo com lacuna"` no mesmo `content`.
- Oral Practice: `"Frase EN / Frase PT / substituto 1 / substituto 2"` em um único `choice.name`, em Title Case.
- Student's Book: cada seção é um slide cujo `title` é o nome da seção e cujas `choices` são as faixas (texto + áudio).
- Nomes de assets codificam livro, bloco, lição e exercício (`W4 … BL1_L61_E3`).

### 14.5 Regras funcionais
1. Navegação livre: `unlockedAt` comum a todos os nós.
2. Conclusão hierárquica: `completedChildrenCount` agrega filhos.
3. Sorteio: Homework Online (20) e Let's Check (25) servem subconjunto do banco a cada tentativa (`slides?attempt=n`).
4. Itens sempre puláveis (`skipable: true`).
5. Tentativas limitadas em maze e pronúncia; a melhor nota acumula.
6. Retomada pelo último caminho visto.

---

## 15. Síntese da identidade pedagógica do site

O Wiz.me é a extensão digital de um curso presencial com livro, e toda a sua organização decorre dessa função. O aluno não aprende regras na plataforma; ele recebe **modelos prontos** — verbos, palavras, chunks e frases-exemplo gravadas — e os manipula até que se tornem automáticos. O conteúdo novo entra pela lição ímpar em quatro camadas que vão do reconhecimento à produção: escolher a palavra certa diante de uma imagem (Class Prep), transformar e ordenar frases com a gramática nova (Extra Activities), repetir em voz alta e ser avaliado pelo reconhecimento de voz (Pronunciation), e finalmente **dizer em inglês o que está escrito em português, trocando peças da frase** (Oral Practice) — o núcleo audiolingual do método [E009–E012].

A lição par desloca o peso para a comunicação: os mesmos pontos voltam como role-plays, perguntas pessoais e diálogos para gravar, enquanto uma história em capítulos dá contexto contínuo e motivo para ouvir de novo [E015, E017, E031]. A Review fecha o Bloco com um teste sorteado, cartões de recordação e uma autoavaliação em primeira pessoa ("I can…"), e o par Diagnosis Pre/Post mede o ganho do livro inteiro com o mesmo instrumento [E016, E018, E019, E022].

A plataforma confia na sequência do livro, não em algoritmos: nada é bloqueado, nada se adapta, nada é agendado. A motivação vem de fora do conteúdo — metas de minutos, sequência diária, estrelas e medalhas trocáveis por avatares [E025, E027]. A identidade é, portanto, **audiolingual-comunicativa, centrada em frases e em fala, organizada em ciclos fixos de Bloco, com prática digital como preparação e reforço da aula**.

---

## 16. Especificação de referência para reconstrução

Prioridade proposta pelo auditor: **E** = essencial para preservar a metodologia · **I** = importante para a experiência · **C** = complementar.

### 16.1 Requisitos derivados de funcionamento confirmado

| ID | Requisito | Como funciona no original | Condições e resultado esperado (critério de aceitação) | Prioridade | Evidências |
|---|---|---|---|---|---|
| RF-001 | Árvore de conteúdo recursiva | Nó único com tipo, categoria section/slide e ordem | Curso → Intro/Blocos/Final → Lições → Atividades → Itens; reordenar por `order` muda a exibição | E | E002, E003 |
| RF-002 | Blocos com 6 lições + 1 Review | 10 Blocos; lições numeradas continuamente | Cada Bloco exibe abas na ordem 1ª…6ª lição, Review | E | E003 |
| RF-003 | Dois modelos de lição alternados | Ímpar = apresentação; par = prática oral | Ao criar lição, escolher modelo A ou B; cada modelo gera seu conjunto fixo de atividades | E | E006, E007 |
| RF-004 | Espinha curricular da lição A | 6 seções: Verbs, New Words, Useful Phrases, Grammar, Real Life, Check it out! | Cada lição A tem as 6 seções, cada frase com áudio próprio | E | E013, E030 |
| RF-005 | Class Prep | Vocabulário da lição: maze de definições + lacuna com imagem + múltipla escolha com imagem | 7–16 itens; usa só palavras de New Words | E | E009, E034 |
| RF-006 | Extra Activities | Gramática da lição: transformação digitada, ordenar frase, anagrama com áudio, lacuna | 7–17 itens; correção por resposta exata | E | E010, E034 |
| RF-007 | Pronunciation Practice | Repetir frase-modelo; áudio 0,5×/1×/1,5×; nota por reconhecimento de voz | Nota em 5 faixas; destaque de palavras problemáticas; até 3 tentativas; "Poor" exige refazer | E | E011, E023 |
| RF-008 | Oral Practice (substituição + tradução) | "Frase EN / Frase PT / substitutos" → aluno traduz e grava cada variação | 12 itens; começa no verbo isolado e chega à gramática da lição; proporção de PT diminui ao longo do curso | E | E012, E034 |
| RF-009 | Audio Pack | Player com seções e Autoplay; faixas do Workbook | Tocar seção inteira ou faixa isolada | E | E013, E014 |
| RF-010 | Homework Online com sorteio | 20 itens de banco maior por tentativa | Duas tentativas podem trazer conjuntos diferentes; mistura formatos | I | E015 |
| RF-011 | Recording | Ler e gravar o diálogo do episódio e enviar | Upload, reenvio e escuta da própria gravação | I | E017 |
| RF-012 | História seriada | Diálogo cresce 2 falas por lição B; vira vídeo na Review | Episódio n da lição B contém as falas dos episódios anteriores do Bloco | I | E031 |
| RF-013 | Review | Let's Check (25 sorteados) + Pinpoint + Self-assessment + Pictionary + Video/Dubbing | Itens da Review só usam conteúdo do Bloco | E | E008, E016, E018–E020 |
| RF-014 | Self-assessment can-do | "I can…" / "I'm not sure if I can…" por descritor | 5–7 descritores por Bloco; resultado armazenado | I | E018 |
| RF-015 | Pictionary | Imagem → tocar → palavra | Cartões do vocabulário do Bloco; sem nota | I | E019 |
| RF-016 | Diagnóstico pré/pós | Mesmo teste de 25 itens no início e no fim; opção "Não sei"/"?" | Tela de comparação Pre × Post | I | E022 |
| RF-017 | Player unificado | Contador n/N, barra, ×, ajuda, Pular, Confirmar/Continuar | Continuar desabilitado sem resposta; todo item pulável | E | E009 |
| RF-018 | Feedback imediato | Certo/errado + resposta certa | Mensagem após confirmar; maze mostra solução ao esgotar tentativas | E | E023 |
| RF-019 | Progresso por nó | attempt, certos, errados, pulados, filhos concluídos, datas | Card mostra Comece agora / Continuar / Concluído / fração | E | E004, E036 |
| RF-020 | Retomada | Último caminho visto | Botão "Continuar aprendendo" abre o último recurso | I | E005 |
| RF-021 | Navegação livre | Tudo desbloqueado | Qualquer lição abre a qualquer momento | I | E004 |
| RF-022 | Metas e sequência | Dias da semana + minutos/dia; gráfico semanal | Meta padrão 10 min/dia | C | E025, E027, E028 |
| RF-023 | Medalhas | Estrelas por Bloco em categorias (conclusão de lições, Class Prep, voz, Audio Pack…) → medalha → avatar | Total por categoria visível | C | E025 |
| RF-024 | Embaralhamento de alternativas | Ordem varia na renderização | Mesma questão, ordens diferentes em exibições diferentes | C | E022 |

### 16.2 Requisitos inferidos ou dependentes de confirmação

| ID | Requisito | Base | Prioridade |
|---|---|---|---|
| RF-101 | Correção de "Recording" por professor | Só há upload; sem nota automática visível | I |
| RF-102 | Regra de conclusão de lição | UI marca "Concluído" com itens pulados/não feitos — definir regra explícita na nova versão | E |
| RF-103 | Tela final por atividade com acertos, erros e "palavras aprendidas" | Strings no código | I |
| RF-104 | Avaliação do Oral Practice e do Dubbing por voz | Mesmo botão de fala; critério não exposto | I |
| RF-105 | Listening do livro impresso | Workbook audio e "Listen and number" pressupõem exercício em papel | E (para preservar) ou substituir por versão digital |

---

## 17. Pontos fortes, limitações e oportunidades de melhoria

### 17.1 O que existe e vale preservar
- O **ciclo de Bloco** (apresentação → prática oral → revisão sorteada → autoavaliação) é simples, previsível e cobre recepção e produção.
- A **espinha de 6 seções** da lição A é um formato de conteúdo reaproveitável para qualquer ponto gramatical.
- O **Oral Practice** força produção sem apoio visual da resposta e com variação controlada — é o exercício de maior exigência cognitiva da plataforma.
- **Pronúncia com nota por faixa e palavra destacada** dá feedback acionável.
- **Diagnóstico idêntico no início e no fim** permite medir ganho real.
- **História seriada** dá motivo para reouvir e conecta as lições B.

### 17.2 O que existe, mas apresenta limitações
- **Estados de conclusão enganosos:** lições e Intro aparecem concluídas com atividades puladas ou intactas (§11.3).
- **Sem explicação gramatical** no app: quem estuda sem a aula não tem onde consultar a regra.
- **Listening depende do livro impresso** (Workbook, "Listen and number").
- **Feedback binário:** não diz por que a resposta está errada.
- **Nenhuma repetição espaçada:** o vocabulário volta só na Review do mesmo Bloco; não há reencontro planejado semanas depois.
- **Instruções inconsistentes de idioma** (PT em Pronunciation, EN nas demais) e erros de digitação no conteúdo (*movie theather*, *Lesson 74 * com espaço, *weight* por *weigh* no Pinpoint R6).
- **Traduções vazias:** `translations.pt` copia o inglês.

### 17.3 O que poderia ser acrescentado numa nova plataforma
- Fila de revisão espaçada alimentada pelos itens errados e pelo vocabulário de New Words.
- Explicação curta da regra após o erro, ligada ao ponto gramatical da lição.
- Versão digital dos exercícios de listening do livro.
- Regras de conclusão explícitas (ex.: concluído = ≥ 80 % dos itens respondidos).
- Modo "estudar sem professor" substituindo Role-play/Questions por respostas gravadas e comparadas com modelos.

---

## 18. Registro de evidências

| ID | Página/URL ou caminho | Elemento observado | O que demonstra | Limitações |
|---|---|---|---|---|
| E001 | `/learning` | Card "NEW W4 · 33% concluída · 4/12 Blocos"; cards Intro, Bloco 1–10, Final com Concluído/Continuar/Comece agora | Estrutura de topo e estados | — |
| E002 | `/learning` → dados `learning-resources/{curso}` | Curso NEW W4, `code NEW_W4`, 12 descendentes ordenados | Hierarquia real | Resposta carregada pela página |
| E003 | idem `/learning-resources` | Cada Bloco: 6 Lessons + Review; Bloco 1 com Welcome Lesson | Composição dos Blocos | — |
| E004 | dados `progress-tracking` | `unlockedAt` 2024-03-27T03:08:28Z em todos os nós; campos de progresso | Ausência de bloqueio; modelo de progresso | — |
| E005 | `last-learning-path-seen` | Caminho studentbook_audio → Lesson 96 → Bloco 6 → curso; link "Continuar aprendendo" | Retomada | — |
| E006 | Bloco 1 › Lesson 61 | Cards Class Prep, Extra Activities, Speaking Practice, Audio Pack (order 1,3,5,6) | Modelo A | — |
| E007 | Bloco 1 › Lesson 62 | Cards Homework Online, Recording, Speaking Practice, Audio Pack | Modelo B | — |
| E008 | Bloco 1 › Review 1 | Let's Check, Speaking Practice, Audio Pack, Self-assessment, Pictionary, Video | Modelo R | — |
| E009 | Lesson 61 › Class Prep (player) | 11 itens: maze, 5 lacunas c/ imagem, 5 múltipla escolha; Pular/Continuar | Formatos e conteúdo pré-aula | Respostas não enviadas |
| E010 | Lesson 61 › Extra Activities | 17 itens: maze, type_in_the_blank, fill, order_sentence | Prática gramatical | idem |
| E011 | Lesson 61 › Speaking › Pronunciation | "Repita a frase abaixo.", 0,5×/1,5×, "Clique para falar.", 5 frases | Imitação com voz | Nota não exibida |
| E012 | Lesson 61 › Speaking › Oral Practice | 12 itens "Translate and record the phrase." EN/PT/substitutos | Substituição + tradução | idem |
| E013 | Lesson 61 › Audio Pack › Student's Book | Seções Verbs…Check it out! com faixas | Espinha curricular | — |
| E014 | Lesson 61 › Audio Pack › Workbook | Faixa "2. Listen And Complete." | Dependência do workbook | — |
| E015 | Lesson 62 › Homework Online | 20 itens, posições 2…52, requisição `slides?attempt=1` | Sorteio de banco | Banco total não visível |
| E016 | Review 1 › Let's Check | 25 itens, posições 1…53 com repetições | Sorteio de banco | idem |
| E017 | Lesson 62 › Recording | "Read and record.", falas do episódio, "Carregar diálogo" | Entrega de gravação | Upload não testado |
| E018 | Review 1 › Self-assessment | 7 descritores, "I can…"/"I'm not sure if I can…" | Autoavaliação | — |
| E019 | Review 2 › Pictionary | 34 cartões imagem+palavra, "Touch the image." | Recordação ativa | Toque não executado |
| E020 | Review 1 › Video | "Moving to a new place" + "Terminar"; Dubbing "Watch and dub the video." | Vídeo e dublagem | Vídeo não reproduzido |
| E021 | Intro › Zero Class | Vídeo mp4 + "Olá! Aqui você terá todas as informações…" | Orientação inicial | — |
| E022 | Intro › Diagnosis Pre; Final › Diagnosis Post | Mesmos 25 itens; "Não sei"/"?"; opções em ordem diferente | Teste pré/pós; embaralhamento | Resultado não visto |
| E023 | Bundle JS público (strings i18n) | Tentativas, faixas de pronúncia, mensagens de feedback, "Who am I", onboarding | Regras do player | Código, não comportamento observado |
| E024 | idem | "You finished %s!", Right/Wrong answers, Words learned; progresso salvo ao sair | Fim de atividade | idem |
| E025 | `/progress` | Atividade Semanal, medalhas por categoria com estrelas, "Trocar medalhas!" | Gamificação | — |
| E026 | `/progress` › Seu Curso | W2 W4 W6 W8 W10 W12; "GSE 30-42" | Nível declarado | CEFR não declarado |
| E027 | `/` | Banners, "Pratique por 10 minutos…", Aulas Online 26/20/24 de 70, medalhas, playlists | Painel e metas | — |
| E028 | `/account` › Seus objetivos | Dias da semana, 10 minutos/dia, "Salvar alterações" | Metas configuráveis | Não salvo |
| E029 | Menu ☰ | Troca de curso NEW W2/W4, idioma EN/ES/PT, FAQ, termos | Configurações globais | Links externos não seguidos |
| E030 | Audio Pack › Student's Book de 70 lições | Verbs, New Words, Grammar etc. de L61–L120 e Pinpoint R1–R10 | Currículo completo | Lido via player |
| E031 | Lições B › Audio Pack › There and Around | Falas acumulam 2 por lição; novo enredo por Bloco | Narrativa seriada | — |
| E032 | Progresso de L61, L62, Intro, medalhas | Concluído com itens pulados; 1/70 estrelas × 26/70 aulas | Inconsistências | Regra real desconhecida |
| E033 | Interceptação de requisições do próprio app | Somente GET ao abrir players | Auditoria sem escrita | — |
| E034 | Bloco 10 › Lesson 115 | Class Prep com word bank; Extra com anagramas + áudio; Oral só EN | Estabilidade dos formatos; menos PT | — |
| E035 | Sino | Notificação "You got a new medal!" (Register) | Notificações de conquista | — |
| E036 | Bloco 6 › Lesson 91 | Card "Audio Pack 1/2" | Estado fracionário | — |

---

## 19. Cobertura da investigação, lacunas e pendências

| Universo | Identificados | Inspecionados | Observação |
|---|---|---|---|
| Rotas de página do front-end | 8 | 8 | Conta: apenas a aba "Seus objetivos" |
| Seções de topo do curso | 12 | 12 | — |
| Nós de lição (60 Lessons + 10 Reviews + Welcome) | 71 | 71 (lista de atividades) | 100 % |
| Student's Book audio por lição/review | 70 | 70 | Espinha curricular completa |
| Tipos de nó (`learningResourceType`) | 26 | 25 com conteúdo ou UI vistos | `diagnosis_pre_and_post_result` não carregou itens |
| Tipos de exercício em uso | 14 + vídeo/dubbing | todos com ao menos 1 item lido, exceto slides de vídeo/dubbing (só UI) | — |
| Conjuntos de exercícios com itens lidos | ~400 conjuntos no curso | Amostra: Class Prep (L61, L115), Extra (L61, L115), Oral (L61, L115), Pronunciation (L61, Welcome, R1), Homework (L62), Recording (L62), Let's Check (R1), Self-assessment (R1), Pictionary (R2), Zero Class, Diagnosis Pre/Post | Amostragem por tipo e por posição no curso (início e fim) |

**Não verificado (exigiria alterar dados):** tela de feedback após responder; tela final de atividade; nota de pronúncia real; envio de gravação; resultado do diagnóstico; efeito de "Pular" na conclusão; troca de medalhas; salvamento de metas; abas Perfil, Avatares, Temas, Senha.

**Inacessível:** curso NEW W2 (no perfil, sem filhos); banco completo de itens de Homework/Let's Check (só o sorteio servido); critério do reconhecimento de voz.

**Conclusões que pedem confirmação:** regra de conclusão (§11.3); correção humana do Recording; correspondência W4 ↔ A2/A2+; numeração 1–60 no livro anterior.

**Nota sobre o original.** O rodapé, o Zero Class ("Welcome to Wizard by Pearson!") e os domínios indicam que esta é a plataforma oficial Wiz.me da Wizard by Pearson. O conteúdo do livro é material didático deles; este relatório inventaria estrutura e dá exemplos curtos, sem transcrever o conteúdo integral.

---

## 20. Anexos — inventário detalhado e exemplos

### Anexo A — Currículo lição a lição (NEW W4)

Lições ímpares: verbos-âncora (forma base / passado quando presente), foco gramatical e campo lexical extraídos do Student's Book audio. Lições pares: seções do Student's Book audio (todas terminam em *There and Around*). Fonte: [E030].

| Bloco | Lição | Verbs | Gramática | Léxico / seções |
|---|---|---|---|---|
| 1 | Welcome | — | — | You're welcome · Thank you · Sorry · Excuse me · See you! |
| 1 | 61 | move, put | There is/are (+, –, ?), How many…are there? | móveis, tidy/messy/dirty/broken, to the left/right, next to |
| 1 | 62 | — | — | Listen and number · Speak Right Now |
| 1 | 63 | share, rent | somebody/anybody/nobody/everybody | tipos de moradia, andares, elevator, roommate, plenty of |
| 1 | 64 | — | — | Role-play (aluguel) · Questions |
| 1 | 65 | lose, find | object pronouns; can/can't find | ID, driver's license, charger, key, name tag; lose temper/patience/hope |
| 1 | 66 | — | — | Listen and Answer · Talk to your friend (it/them + preposições) |
| 1 | R1 | — | Pinpoint (28) | — |
| 2 | 67 | be | was/were (+, –) | emoções, estações, yesterday/last/ago |
| 2 | 68 | — | — | Listen and write · Fluency (presente → passado) |
| 2 | 69 | be | was/were (?) | clima, polite/rude/reliable, get + adj |
| 2 | 70 | — | — | Talk to your friend (+/–/?) · Questions |
| 2 | 71 | be | wh- + was/were | estado civil, relacionamento, get along, break up, turn down |
| 2 | 72 | — | — | Listen and mark (where/were/we're…) · Ask questions |
| 2 | R2 | — | Pinpoint (27) | — |
| 3 | 73 | begin, choose | whose; 's / s'; possessivos | TV, season, episode, spoiler, binge-watching, be into |
| 3 | 74 | — | — | Speak Right Now · Questions in trios |
| 3 | 75 | listen, watch | past continuous (+, –), while | gêneros de filme/música, subtitle, dubbed, turn on/off |
| 3 | 76 | — | — | Listen and complete (festival) |
| 3 | 77 | post, follow | past continuous (?) | redes sociais, go viral, unfriend, subscribe |
| 3 | 78 | — | — | Read and talk · Take a look · Fluency |
| 3 | R3 | — | Pinpoint (29) | — |
| 4 | 79 | drink/drank, eat/ate, want/wanted | simple past (+) | bebidas, pratos, street food, make a toast |
| 4 | 80 | — | — | Listen and number · Fluency |
| 4 | 81 | go/went, have/had, visit/visited | simple past + there was/were | lugares da cidade, go for it, get going |
| 4 | 82 | — | — | Role-play (férias) · Fluency |
| 4 | 83 | travel, stay, need (-ed) | simple past regular | viagem, aeroporto, hospedagem, customs, insurance |
| 4 | 84 | — | — | Listen and Answer · Speak Right Now (when/while) |
| 4 | R4 | — | Pinpoint (25) | — |
| 5 | 85 | know/knew, work, live | simple past (–) didn't | trabalho, salário, career, résumé |
| 5 | 86 | — | — | Listen and complete · Talk to your friend |
| 5 | 87 | study, understand/understood, learn | simple past (?) Did…? | disciplinas escolares, skip class, drop out, pass/fail |
| 5 | 88 | — | — | Listen and number · Questions |
| 5 | 89 | tell/told, talk, invite | somewhere/anywhere/nowhere; told me (that) | casamento, parentesco, in-laws, step-, half- |
| 5 | 90 | — | — | Role-play · Take a look · Speak Right Now |
| 5 | R5 | — | Pinpoint (31) | — |
| 6 | 91 | take/took, speak/spoke, improve | can / can't; Can you…? Can I…? | habilidades (reading, writing, listening, speaking), speech, fluently, exchange program |
| 6 | 92 | — | — | Tell the story · Questions in trios |
| 6 | 93 | walk, run/ran, swim/swam | could / couldn't; Could you…? (formal) | ocean, river, lake, waterfall; away, along, toward, through, across, into |
| 6 | 94 | — | — | Read and talk (Internet detox) · Take a look · Fluency |
| 6 | 95 | do/did, play, practice | would like; Would you…? | fitness, diet, weight, indoor/outdoor activities, lbs ↔ kg |
| 6 | 96 | — | — | Pronunciation (-ed /ɪd/ /d/ /t/) · Questions |
| 6 | R6 | — | Pinpoint (26) | — |
| 7 | 97 | remember, like | How + adj?; What does he look like? | aparência física, cabelo, rosto |
| 7 | 98 | — | — | Talk to your friend · Match and talk |
| 7 | 99 | behave, notice, describe | more…than; as…as | personalidade (annoying, naive, outgoing, stubborn…) |
| 7 | 100 | — | — | Role-play · Take a look · Useful Phrases · Fluency |
| 7 | 101 | meet/met, introduce, become/became | -er / -ier / better | personalidade (anxious, confident, moody…) |
| 7 | 102 | — | — | Listen and Answer · Take a look · Talk to your friend |
| 7 | R7 | — | Pinpoint (34) | — |
| 8 | 103 | wait, pay/paid, order | the most… | pagamento, check, patient/impatient, honest/dishonest |
| 8 | 104 | — | — | Role-play (delivery) · Take a look · Talk to your friend |
| 8 | 105 | love, hate, prefer | -est; best/worst/furthest | adjetivos (wise, brave, calm, harsh, huge…) |
| 8 | 106 | — | — | Listen and number · Questions in trios |
| 8 | 107 | lend/lent, borrow, bring/brought | far/much + comparativo | material escolar e de escritório |
| 8 | 108 | — | — | Listen and number · Speak Right Now |
| 8 | R8 | — | Pinpoint (26) | — |
| 9 | 109 | call, change, decide | will (+), contrações | telefone, conference call, signal, hang up, call in sick |
| 9 | 110 | — | — | Listen and Answer · Fluency (passado → futuro) |
| 9 | 111 | think/thought, send/sent, receive | will not / won't; Will…? | greeting card, newsletter, spam, approval, award |
| 9 | 112 | — | — | Ask questions · Talk to your friend |
| 9 | 113 | ask, look, get/got | Will you…? (pedidos); usos de get | attention, warning, permission, stressed out |
| 9 | 114 | — | — | Read and talk (aquecimento global) · Take a look · Speak Right Now |
| 9 | R9 | — | Pinpoint (22) | — |
| 10 | 115 | finish, start, graduate | going to (+) | universidade (degree, undergrad, freshman…senior) |
| 10 | 116 | — | — | Listen and complete · Fluency |
| 10 | 117 | arrive, leave/left, attend | going to (–, ?); in time / on time | conference, lecture, exhibition, crowded, available |
| 10 | 118 | — | — | Read and talk · Questions in trios |
| 10 | 119 | buy/bought, sell/sold, try/tried | going to + will (contraste) | outlet, brand, receipt, gift card, discount |
| 10 | 120 | — | — | Tell the story · Questions |
| 10 | R10 | — | Pinpoint (35) | — |

### Anexo B — Contagem de itens por atividade (`childrenCount`)

| Atividade | Mínimo | Máximo | Constante? |
|---|---|---|---|
| Class Prep | 7 | 16 | não |
| Extra Activities | 7 | 17 | não |
| Pronunciation (lição A e B) | 5 | 5 | sim |
| Oral Practice | 12 | 12 | sim (amostras L61, L115) |
| Homework Online | 20 | 20 | sim |
| Recording | 1 | 1 | sim |
| Let's Check | 25 | 25 | sim |
| Review Speaking | 5 | 6 | — |
| Self-assessment | 5 | 7 | — |
| Pictionary | 17 | 39 | não |
| Diagnosis Pre / Post | 25 | 25 | sim |

### Anexo C — Exemplos de estrutura de item (dados reais, abreviados)

**fill_in_the_blank (Class Prep L61, item 3)**
```json
{ "position": 3, "exercise": {
  "title": "Choose the correct option to fill in the blanks according to the picture.",
  "exerciseType": { "category": "fill_in_the_blank" },
  "content": "A {{<id-de-dirty>}} kitchen is a kitchen that is not clean.",
  "asset": { "assetType": "image", "name": "WZ_W4_EE_BL1_L61_E3_DIRTY" },
  "choices": [ {"name":"dirty","correct":true}, {"name":"broken"}, {"name":"tidy"} ] } }
```

**type_in_the_blank (Extra Activities L61)**
```
title:   Change into negative. Use contractions.
content: There is a big closet in her bedroom. / ___ a big closet in her bedroom.
answer:  There isn't
```

**maze (Class Prep L61, item 1)** — coluna 1: *When you clean up a place,* · *If a place is in a mess,* · … ; coluna 2: *you make it clean and tidy.* (→ par 1) · *it is dirty and not organized.* (→ par 2) · …

**oral_practice (L61)** — `"Let's Move The Closet To The Right. / Vamos Mover O Guarda-Roupa Para A Direita. / Para A Esquerda"`

**self_assessment (Review 1)** — título `name some furniture.`; opções `I can ...` / `I'm not sure if I can ...`

**pictionary (Review 2)** — título `Touch the image.`; uma escolha `{ "name": "snowy", "asset": {"type": "image"} }`

### Anexo D — Enredos de *There and Around* por Bloco (primeira fala do episódio 1)

| Bloco | Abertura | Tema |
|---|---|---|
| 1 | "Today I got the keys to my studio apartment…" | mudança de casa |
| 2 | "Can I walk you home?" | encontro romântico |
| 3 | "50 minutes for a pizza delivery!" | séries e spoiler |
| 4 | "I'd like to cancel a flight and a B&B reservation…" | viagem cancelada |
| 5 | "Lina? I didn't know you worked out at this gym." | academia, noivado |
| 6 | "But you can in no way skip classes or fail your tests." | intercâmbio |
| 7 | "…before you register take a look at this other ad." | inscrição em curso |
| 8 | "Come here to see what I brought from the mall." | compras |
| 9 | "So good to see you again! … my cellphone is broken." | reencontro |
| 10 | "Would you like to share a bagel with me?" | vida universitária |

Cada lição par acrescenta duas falas; a Lesson 6 do Bloco contém o diálogo completo (6 falas) que vira vídeo, pronúncia e dublagem na Review [E031].
