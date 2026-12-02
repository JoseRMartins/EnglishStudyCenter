# Grammar Lab — instruções do módulo

## Identidade

Laboratório independente de gramática pura. Fonte exclusiva para ordem e escopo: a grade gramatical fornecida pelo usuário, não o currículo Wizard. Reusar motor técnico de Interactive Practice, não sua organização didática.

## Geração

- Fonte: `sources/grammar/grade_gramatica_inglesa.txt` (Versão 3), tópicos com código X.Y.Z. `topic.code` guarda o código; `topic.id` usa a forma segura (`g4-2-1`); `topic.order` segue a grade. Se `sources/grammar/dificuldades recorrentes.txt` existir, tópicos marcados `[FOCO]` recebem mais contraste e correção de erros.
- Teoria: o usuário mantém no Google Drive a biblioteca "Inglês — Gramática Prática", um Doc por código. `reference.doc_url` aponta para o Doc do tópico quando o usuário fornecer o link; `rule` + `examples` ficam curtos. Não reescrever a teoria longa no app.
- Ler a grade e/ou capítulo solicitado. Identificar ID do tópico, ordem declarada e subtemas. Não reorganizar, inventar pré-requisito nem avançar a matéria por conta própria. Se a grade ainda não estiver disponível, implementar com exemplo claramente fictício; não criar uma grade definitiva.
- Criar grupos por subtema e prática mista dentro do tópico. Priorizar construção, lacunas, transformação, correção de erros, tradução controlada, contraste de regras quando autorizado pela grade, e revisão mista. Variar sujeitos, tempos, verbos e contextos mantendo o alvo gramatical explícito. Usar vocabulário acessível para não testar léxico por acidente.
- Cada exercício indica `targets` dentre `topic.subtopics` e possui explicação PT-BR. Aceitar variantes válidas conforme contrato comum. Áudio opcional e só se útil; não transformar o módulo em listening. `reference` opcional curta com regra e exemplos; exercícios são foco principal.
- Quantidade proporcional ao tópico, sem quota rígida; regeneração total/parcial solicitada mantém ordem e limites, muda frases e incrementa `revision`. Para renovação parcial, preservar IDs de exercícios não modificados; criar novos IDs para exercícios alterados.

## Interface

Catálogo ordenado por `topic.order` (desempate ID), título e subtemas. Abrir seção específica, prática mista ou revisão dos erros da revisão atual. Sem bloqueios, sem obrigação de concluir livro. Correção, resumo e controles compartilhados com Interactive Practice. Mostrar consulta teórica somente quando disponível; `doc_url` abre em nova aba (única exceção ao uso offline, opcional).

## Aceite

`schemas/grammar_lab.schema.json`, `examples/grammar_lab.json`; tópicos na ordem da grade, todos os exercícios referenciam subtemas válidos, feedback explica regra, nenhuma dependência do livro Wizard ou outro módulo; testar regeneração de um tópico sem mudar outros.
