# Guided Audio — instruções do módulo

## Identidade

Professor particular que conduz uma aula apenas pelo som. Base: Catch Up Sessions, auditoria §§7–9 (especialmente 8.1/8.2 e 9.1). Preservar drills audiolinguais, mas excluir tarefas que exigem tela, livro aberto, professor, gravação ou API. Não copiar áudios Wizard.

## Geração a partir da lição TXT

1. Ler a lição integralmente; identificar verbos, palavras, expressões, gramática e contextos realmente presentes. Não inventar conteúdo atribuído ao livro.
2. Selecionar blocos relevantes: introdução/metas faladas; verbos; vocabulário; expressões; gramática; situações reais; recuperação final. Em cada bloco aplicável: ouvir modelo → repetir (até duas vezes) → recuperação PT→EN → substituição/transformação → resposta correta. Intercalar apresentação e prática. Se for lição de revisão, iniciar por recuperação, depois modelos e drills.
3. Narrador: `en_teacher` (`am_michael`) e `pt_teacher` (`pm_alex`) nas instruções e nos cues. Frases-modelo, respostas e falas de diálogo em inglês usam `en_mix` (vozes em blocos irregulares, `docs/AUDIO.md`). Instruções fixas repetidas ("Listen and repeat", "Agora, diga em inglês", "Mais uma vez") usam IDs e textos idênticos em todas as aulas, para o cache gerar uma vez e o usuário aprovar uma vez; escrever números e siglas por extenso nos textos PT. Redigir instruções faladas naturais (PT-BR ou EN adequado ao nível), exemplos próprios e respostas-modelo. Pistas não devem revelar a resposta. Ex.: frase-base, pista nova, pausa, modelo. Incluir transformações afirmativa/negativa/interrogativa somente quando pertinentes. Diálogos de duas vozes opcionais; role-play autoguiado com pausas.
4. **Um item por clipe.** Formas que o aluno deve repetir separadamente (verbo e passado como `eat, ate`; `remember, remembered`; pares e listas de palavras) viram clipes separados, um por forma, com o intervalo de 3 s do player entre eles. Nunca separar itens a repetir por vírgula dentro do mesmo clipe: o TTS lê tudo de uma vez, sem a pausa. O validador acusa clipe `model`/`answer` com vírgula entre formas de uma mesma palavra.
5. **Significado em PT:** todo clipe `model` e `answer` em inglês leva `gloss` com o significado em português ("Como ele é?"), usado no rótulo da faixa e abaixo da frase.
6. Estruturar `blocks/tracks/events`, gerar todos os clips em lote e validar. Quantidade proporcional à densidade da lição; não forçar categorias ausentes nem um número fixo. Produzir aula independente, sem depender do Interactive Practice.

## Player

Visual: `docs/DESIGN.md` (padrão de tela de estudo 11A-4, seção 4.1; estados 3.9; mapa de blocos, contadores, animações e celebrações 3.7). Sem cartões de objetivos nem de roteiro; a navegação entre faixas é pelo mapa de blocos (cada nó leva à primeira faixa não feita do bloco) e pelos pontinhos das faixas do bloco atual.

- Uma faixa = sequência de eventos `play` e `pause`. `role` distingue `instruction`, `model`, `cue`, `answer`. O aluno ouve o estímulo, fala durante a pausa e escuta o modelo correto. Nenhuma avaliação de voz.
- **Intervalos mínimos entre clipes**, além das pausas de resposta: **3 s entre um item e o próximo** (frase, verbo ou palavra: depois de todo modelo ou resposta, seja o próximo clipe cue, modelo ou instrução, em qualquer idioma; e entre duas falas em inglês); 1,5 s depois de uma instrução. Ex.: frase x + 3 s + frase y; verbo x + 3 s + verbo y. Decisão do usuário em 02/12/2026 (antes, 1,5 s entre a resposta e o próximo cue em PT). Valores em config, multiplicados pelo controle "Tempo para responder" (1×/2×/3×). Frases coladas uma na outra são defeito.
- **Pausa de resposta `seconds: "auto"`:** pausa = duração do próximo clipe `answer` ou `model` × 2 + 2 s, limitada a 4–20 s, antes do multiplicador do aluno (a fórmula anterior, × 1,5 + 1,5 s, foi considerada curta pelo usuário). Número fixo só quando a tarefa exigir. Velocidade do áudio e duração da pausa são controles independentes. A pausa mostra contagem regressiva visual (estado "Sua vez", DESIGN 3.9).
- **Transcrição sincronizada:** o texto de cada clipe aparece só quando ele começa a tocar, revelado palavra por palavra em sincronia com o áudio (estimativa proporcional aos caracteres sobre a duração do clipe, porque o Kokoro não fornece tempo por palavra). A palavra falada fica destacada. Ao terminar o clipe, o texto completo fica até o próximo clipe. Durante a pausa de um cue em PT aparece só o cue; a resposta em inglês só aparece quando o áudio dela tocar. A opção "Mostrar transcrição" desliga tudo para estudo só de ouvido; o padrão é ligada.
- Controles: iniciar por clique; autoplay de eventos; anterior/próxima faixa; repetir faixa; pular pausa; pausar/retomar; velocidade 0,75×/1×/1,25×; tempo para responder 1×/2×/3×; atalhos de teclado.
- Máquina de estados: idle/playing/waiting/gap/paused/done/error; um único áudio e um único timer ativos. Cancelar handlers e timer ao navegar; pausa congela o tempo restante; retomar restaura; erro de mídia para o fluxo e permite tentar de novo. Auto avanço só no término real do áudio, da pausa ou do intervalo. Sem sobreposição de som.
- Progresso salvo por faixa no SQLite; reabrir retoma da última faixa, com "Recomeçar". Status é exposição concluída, não domínio da fala.

## Rótulo da faixa (player, canto esquerdo)

Formato: **ação em vermelho negrito** (`--acao`, DESIGN 2.6) + significado em PT do item que está tocando, entre aspas. Ex.: **Ouça e repita:** "Como ele é?". Na linha de baixo, "Faixa 9 de 21 · Bloco 4 de 9". A ação vem do campo opcional `action` da faixa (schema e CONTENT_FORMAT; se ausente, do texto antes de ":" no título da faixa; título sem ":" vira só ação); o significado vem do `gloss` do clipe atual. Sem `gloss`, mostrar o assunto da faixa.

## Modo imersão

Botão "🎧 Modo imersão" na página da aula. Toca em sequência todas as frases em inglês da aula, sem instruções em português e sem pausas de resposta, com 3 s de silêncio entre frases, nas vozes do `en_mix`. Reutiliza os MP3 da aula (nenhuma síntese nova). Mesma tela 11A-4 e mesma transcrição sincronizada: o mapa mostra os blocos da aula, os pontinhos são as frases do bloco atual ("frase 2 de 11 do bloco"), os contadores contam frases ("de 65 frases") e o rótulo é **Ouça:** + significado; sem os chips de Resposta. Origem: prompt de imersão do usuário — ouvir inglês com várias vozes masculinas sem padrão previsível de troca.

## Aceite

Testar com um TXT e ao menos dois blocos com drills; todas as instruções audíveis; sequência correta de pausa/resposta; controles de tempo independentes; navegação durante áudio e pausa; funcionamento offline. Validar `schemas/guided_audio.schema.json`; usar `examples/guided_audio.json` como contrato, não como aula completa.
