# FamilySearch: lançar com prova

A árvore é uma só para todo mundo. O que você muda, muda para todos.

## Vivos e falecidos
- Ficha de pessoa viva só aparece para quem criou. Por isso a mãe pode existir duas vezes: na conta dela e na sua.
- Falecido é público. Se o avô já faleceu e um parente criou a ficha, ligue pelo código em vez de criar outra.
- Nunca marque vivo como falecido para a ficha aparecer.
- **Para uma tia entrar:** ela cria a conta dela, põe a si mesma e liga o pai ou a mãe falecidos pelo código da ficha. A linha para cima aparece pronta.

## Ligar um falecido como pai ou mãe
1. Ficha do filho, Detalhes, "Acrescentar pai ou mãe", "Por número de ID".
2. Confira nome, datas e pais na tela, depois confirme.
3. Se já havia o outro genitor sozinho, ficam dois quadros. Junte com "Acrescentar o cônjuge" no quadro dele, com o mesmo código.
4. Sobrou vínculo repetido? Remova pelo lápis do quadro repetido.
5. **Tradução perigosa:** "Excluir pessoa" ali é só o vínculo ("Remove Person"). Na dúvida, troque `/pt/` por `/en/` no endereço e releia.

## Começar uma família que ainda não se liga a ninguém
Serve quando um documento prova um casal e os filhos, mas nenhum deles está ligado à sua linha.

1. Procure antes se já existem.
2. No menu da árvore, abra **Recentes** e, no fim da caixa, **Acrescentar pessoa não conectada**.
3. Preencha e olhe as sugestões antes de criar.
4. A partir dessa ficha, acrescente o cônjuge e os filhos.
5. Ao conferir, abra os grupos **Filhos (n)**: eles podem vir recolhidos, mostrando só a contagem. Confira o **nome junto do código** antes de anexar fonte.

Exemplo inventado: um inventário dá Bento Jatobá, a viúva Rita e três filhos. Crie Bento como pessoa não conectada, depois Rita como cônjuge, depois os filhos.

Testado em 28/12/2026. O grupo recolhido fez uma fonte parar na ficha do irmão; o conserto foi abrir a fonte e usar **Desanexar**, com o motivo. Dica de [virgiliojr94](https://github.com/virgiliojr94), no [PR 190](https://github.com/jotage0410/genealogia-brasil/pull/190).

## Fontes
- Uma para cada papel. Título: "Batismo de Fulano, cidade, 12/05/1880". Link do registro. Na citação: livro, folha, e o que o papel diz daquela pessoa.
- Marque o que ela prova. Sem o marcador, o dado continua com "0 fonte".
- Anexe também aos outros citados: pais, cônjuge.
- Papel lido só no índice entra com esse aviso.
- **A data da fonte só grava se você escolher a sugestão.** Sem data, a lista de fontes e a linha do tempo desarrumam. No campo “Data do evento”, digite a data, clique na sugestão que aparece embaixo e só então em “Salvar”; depois confira a coluna “Data” na aba Fontes. Exemplo inventado: na fonte de Bento Jatobá, digite “1850” e clique na sugestão “1850”. Salvar direto parece dar certo, mas a data não fica. Testado em várias fontes, em 28/12/2026. Dica de [uaijoaopaulo](https://github.com/uaijoaopaulo), no [PR 126](https://github.com/jotage0410/genealogia-brasil/pull/126).
- **No modo navegador, releia o campo antes de salvar.** O texto posto por script pode aparecer na tela e voltar vazio, por causa do próprio formulário ou de extensão de correção, como o Grammarly.
  1. Preencha o campo e leia o valor de novo.
  2. Sumiu? Ponha o foco no campo, selecione tudo e insira com `document.execCommand('insertText', false, texto)`.
  3. Leia outra vez, salve e reabra a ficha para ver se o texto ficou.

  Exemplo inventado: o motivo "Batismo de Rita Curió, 1850" some do campo; com o passo 2, fica. *Engana:* `execCommand` é antigo e um navegador novo pode deixar de aceitar; não testei fora do Chrome. Testado em 29/12/2026, criando fontes e anotações, com as fichas reabertas depois. Dica de [marcosteixeira](https://github.com/marcosteixeira).

### Uma fonte para a família inteira
Lista de navio, de hospedaria ou de censo nomeia a família toda. Criar a mesma fonte em cada ficha espalha cópias, e um conserto depois teria de ser feito em todas. Crie uma vez e anexe a cada pessoa:

1. Na ficha de um deles, aba Fontes, "Acrescentar fonte", "Acrescentar nova fonte". Preencha e deixe marcado "Acrescentar a fonte à minha caixa de fontes".
2. Abra a caixa de fontes, em `familysearch.org/pt/tree/sources/`. Na linha da fonte, toque em "Anexar".
3. Escolha "Pelo número de ID", cole o código da outra pessoa e toque em "Procurar".
4. **Confira o nome e as datas que o site mostra.** Escreva o motivo, com o que o papel diz daquela pessoa, e toque em "Anexar".
5. Repita os passos 2 a 4 para cada um.

Exemplo: a lista da hospedaria traz Bento Jatobá, a mulher Rita Curió e quatro filhos. Uma fonte, seis fichas. No motivo de cada uma vai a linha dela: "Rita, mulher, 36 anos".

Testado em 27/12/2026, com uma página de hospedaria e dez pessoas. **Quando engana:** código colado errado anexa à pessoa errada, por isso o passo 4. E a fonte não marca nenhum dado: o evento de chegada continua com "0 fonte" até você marcar em cada ficha. Dica de [almeidafb](https://github.com/almeidafb), no [PR 57](https://github.com/jotage0410/genealogia-brasil/pull/57).

### Antes de anexar: o papel já está na ficha?
Serve para não anexar em dobro e para achar os pais e avós citados no papel que ficaram sem ele. O título da fonte não basta, porque o mesmo registro pode ter títulos diferentes.

1. Abra `familysearch.org/pt/tree/person/sources/CÓDIGO-DA-FICHA` e ligue "Visualização detalhada". Cada fonte passa a mostrar a data e o endereço.
2. Compare o endereço. O seu tem `3:1`, que é a imagem, e o da ficha tem `1:1`, que é o índice? Eles nunca serão iguais, mesmo sendo o mesmo papel. Compare então o **dia** do registro e o nome que vem depois de "in entry for", na citação.
3. Repita na ficha de cada pessoa citada no papel. O índice costuma ligar só o noivo e a noiva, ou a criança e os pais.

Exemplo inventado: o batismo de Rosa Jatobá, de 1883, está na ficha dela e na dos pais. Nas dos quatro avós, citados no mesmo termo, não está.

Testado em 87 fichas, em 29/12/2026. **Quando engana:** no mesmo ano pode haver o registro de um irmão. O índice às vezes erra o dia. Fonte sem data pede abrir o registro para comparar. Dica de [bruschu](https://github.com/bruschu), no [PR 233](https://github.com/jotage0410/genealogia-brasil/pull/233).

### O que falta na ficha: o "índice de qualidade"
Embaixo do nome, a ficha tem uma etiqueta: "Índice de qualidade", com "Médio" ou "Alta". Ela serve para achar dado sem prova e para completar a ficha sem adivinhar.

1. Clique na etiqueta. Abrem quatro partes: integridade dos dados, marcação da fonte, consistência da fonte e dados sem conflitos.
2. Abra cada uma. O site diz o que falta: "está faltando o local do casamento", "não há fontes marcadas para o falecimento".
3. Volte aos papéis que já estão na ficha e preencha só o que eles dizem. O óbito costuma dar o lugar da morte e o cemitério, e muita gente não põe isso.
4. Marque a fonte em cada dado: "Marcar fontes", "Selecionar a fonte", a caixinha, "Salvar". O dado é novo? Salve o dado primeiro e marque depois. Marcada antes, a fonte não fica.
5. O nome escrito de outro jeito, num papel lido, entra como nome alternativo.

Exemplo inventado: a ficha de Rita Curió tem 7 fontes e nota "Médio". Faltam o lugar do casamento, o lugar da morte e o enterro, e os três estão nos papéis já anexados.

*Engana* porque a nota mede ficha preenchida, e não ficha certa: uma ficha com os pais errados também chega a "Alta". Papel de família que ninguém leu conta ponto do mesmo jeito, então escreva na fonte que ele não foi lido. O site também reclama de grafia diferente quando a pessoa é a mesma. Testado em 29/12/2026, em duas fichas: as duas foram de "Médio" para "Alta". Dica de [rodrigoleonessa](https://github.com/rodrigoleonessa).

## Datas, nomes e lugares
- Todo dado leva **motivo**: o que o papel mostra e o que é dedução.
- "Antes de", "por volta de" e "entre" só valem se você escolher a opção que aparece na lista. Confira na ficha depois.
- Freguesia não é cidade. Uma freguesia pode ter o mesmo santo de um município distante.
- Lugar sem prova pode ser apagado sozinho, mantendo "Falecido(a)".
- O nome principal da mulher é o de solteira. O de casada entra como outro nome.
- Título militar ou religioso tem campo próprio.

## Eventos e história
- Cada cargo, posto, casa, viagem e aposentadoria com data e lugar. Cargo entra como "Ocupação".
- "Breve história de vida": dois ou três parágrafos e as fontes. Qualquer pessoa lê.
- Não entram: nome de gente viva, acusação, lembrança dolorosa sem o ok da família.

## Alertas
"Provável" vira anotação de alerta na ficha, com o que falta para provar. Pista boa sem prova vira alerta na ficha do último antepassado provado. Quem chegar depois não toma por certo.

## Diário
Uma linha por mudança salva: número, dia, ficha, mudança, **valor de antes**, fonte. É o que permite desfazer. "Últimas alterações" no site também mostra quem mudou e deixa restaurar.

## Conferência
Reabra as fichas no fim, com nome, datas e número de fontes, e compare com o diário. "Ver parentesco" mostra o caminho inteiro até você: é o jeito mais rápido de saber se a linha está ligada.
