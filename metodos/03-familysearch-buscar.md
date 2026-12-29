# FamilySearch: buscar

Conta gratuita. É a maior coleção aberta de registros do Brasil.

## Antes: os termos do site
Lido em 26/12/2026 ([termos](https://www.familysearch.org/en/legal/terms), versão de 01/09/2023):
- uso pessoal e não comercial;
- sem autorização por escrito, não se pode usar programa para baixar em lote, raspar ou colher conteúdo;
- não republicar conteúdo do site em outro lugar sem permissão;
- eles não falam de assistente de IA.

O [robots.txt](https://www.familysearch.org/robots.txt) pede que robôs não abram páginas de registro nem fichas de pessoa.

Por isso o kit tem dois modos (a pessoa escolhe na primeira conversa). Nos dois: uma página por vez, sem baixar em massa, parar em qualquer aviso, não contornar bloqueio nem código. O risco é da conta de quem usa.

## As quatro buscas

| Busca | Para quê | Endereço |
|---|---|---|
| Registros | O índice, por nome | `familysearch.org/pt/search/record/results?q.givenName=NOME&q.surname=SOBRENOME&q.anyPlace=LUGAR` |
| Texto completo | Acha padrinho, testemunha e quem o índice esqueceu | `familysearch.org/pt/search/full-text` |
| Imagens | Folhear o livro pelo lugar e pela data | `familysearch.org/pt/records/images/` |
| Árvore | Ver se alguém já fez a pessoa | `familysearch.org/pt/search/tree/results` |

Na busca de registros também existem `q.fatherGivenName`, `q.fatherSurname`, `q.motherGivenName`, `q.motherSurname`, `q.spouseGivenName`, `q.birthLikeDate.from` e `.to`, e `q.filmNumber` para ficar dentro de um livro.

**Filtros do texto completo.** Ele também aceita filtro escrito no endereço, depois de `familysearch.org/pt/search/full-text/results?`. Junte com `&`:

| Filtro | Para quê |
|---|---|
| `q.text=` | as palavras, como em `"Belmiro Curió" "Vila do Cedro"` |
| `q.surname=` | o sobrenome. Sem ele, a página pode responder "Inclua o sobrenome" |
| `q.anyPlace=Cidade%2C%20Estado%2C%20Brasil` | ficar num lugar só. Com sobrenome comum, a lista cai de milhares para dezenas |
| `q.groupName=` | ficar num filme só, pelo número de nove algarismos, como `000000000`. **Quando usar `q.groupName=`, tire `q.anyPlace=`:** num filme de 18 livros (1780 a 1877), os itens mais antigos estavam catalogados só com o estado e sumiam com a cidade preenchida; sem o lugar, vieram os livros de 1780 a 1837 (28/12/2026). Como o mesmo filme pode juntar duas paróquias, confira a igreja no texto. Dica de [davimaciel1](https://github.com/davimaciel1), no [PR 187](https://github.com/jotage0410/genealogia-brasil/pull/187). O código de um livro só, com letras e hífen (`groupId=`), deu zero no teste de 28/12/2026. Dica de [Keenshin1](https://github.com/Keenshin1), no [PR 128](https://github.com/jotage0410/genealogia-brasil/pull/128) |
| `c.collectionId=on&f.collectionId=` | ficar numa coleção só, como `2177298` (Sergipe, igreja católica). O número está no endereço da página da coleção: `familysearch.org/pt/search/collection/2177298`. **Serve quando o filtro por filme dá zero falso:** em 26/12/2026, num município de Sergipe, `q.groupName=` deu zero, e o filtro pela coleção trouxe os batismos dali. A lista também encurta: duas ou três palavras, cada uma com `+`, deram 6, 20 e 29 páginas no estado inteiro, e dá para ler todas. Exemplo inventado: `+Bento +Rita` na coleção de Sergipe. *Engana:* a coleção junta todas as cidades do estado, então confira a paróquia em cada página. Livro que a máquina não leu continua de fora. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 304](https://github.com/jotage0410/genealogia-brasil/pull/304). |

Achou a folha? Ponha `?view=fullText` no fim do endereço da imagem: a transcrição abre ao lado, e dá para ler o processo folha por folha. Leia sempre a imagem junto, porque a transcrição é automática. Testado em 27/12/2026. Dica de [rodrigoleonessa](https://github.com/rodrigoleonessa), no [PR 64](https://github.com/jotage0410/genealogia-brasil/pull/64).

## O que mais rende
- **Um filme só.** Buscar pelo número do filme deixa a lista curta e vale mesmo quando o rótulo do livro está errado.
- **Nome exato no mais raro**, nunca no sobrenome comum.
- **Exato também no lugar e nos pais.** `.exact=on` serve também para o lugar e para o nome do pai e da mãe: `q.anyPlace.exact=on`, `q.fatherGivenName.exact=on`. Sem isso o site mistura outros lugares. Exemplo: filhos de Belmiro e `Ed*rge*` Curió, tudo exato, dá uma lista que cabe na tela. *Engana* porque o que foi indexado errado some: não veio? Tire um "exato" por vez.
- **Todos de um sobrenome numa cidade só.** Quando a busca comum devolve o estado inteiro, prenda o lugar **do evento**, com "exato", na busca de registros:
  1. Comece por `familysearch.org/pt/search/record/results?q.surname=SOBRENOME&q.surname.exact=on`.
  2. Para óbito, junte `&q.deathLikePlace=Cidade, Cidade, Estado, Brasil&q.deathLikePlace.exact=on`. O nome da cidade vai **duas vezes**: distrito e município.
  3. Para casamento, troque `deathLikePlace` por `marriageLikePlace`. Para nascimento, por `birthLikePlace`.

  Exemplo inventado: sobrenome Curió, com óbito em `Jatobá, Jatobá, São Paulo, Brasil`, traz só os Curió daquela cidade. *Engana* porque o registro com a cidade mal lida pelo índice fica de fora: zero aqui não prova ausência. Testado em 28/12/2026, em várias cidades de São Paulo: de milhares de resultados, a lista caiu para menos de dez. Dica de [rckmath](https://github.com/rckmath).
- **Ligue a "Visualização de fatos"**, o interruptor no alto dos resultados do texto completo. Desligado, cada resultado mostra três ou quatro pedaços de linha. Ligado, mostra as pessoas, os lugares e os anos que o programa leu na página. Ler vinte listas dessas gasta menos que abrir dois documentos. Ele desliga quando você recarrega. Exemplo inventado: um resultado que parecia mais um traz, com a lista ligada, Bento Jatobá, a esposa, dez filhos e os genros. *Engana* porque os nomes saem errados: serve para achar a página, e o nome se confere na imagem. Testado em 28/12/2026, com um inventário. Dica de [FellipeMAF](https://github.com/FellipeMAF), na issue [194](https://github.com/jotage0410/genealogia-brasil/issues/194).
- **O lugar do texto completo é o do filme**, e não sempre o do fato. Rode a busca três vezes: com a cidade do fato, com a sede da comarca ou do arquivo, e sem lugar. Compare os totais. Exemplo inventado: o inventário de uma vila só aparece com a cidade vizinha, onde os papéis foram fotografados. Testado em 28/12/2026: o documento procurado só veio com a sede do acervo. Dica de [FellipeMAF](https://github.com/FellipeMAF), na issue [194](https://github.com/jotage0410/genealogia-brasil/issues/194).
- **Filtros que quebram:** na busca de registros, `f.recordState=` deu "Algo deu errado", e `q.recordType=death` zerou o resultado. Para prender ao país, use `f.recordCountry=Brazil`. Visto em 28/12/2026. Dica de [FellipeMAF](https://github.com/FellipeMAF), na issue [193](https://github.com/jotage0410/genealogia-brasil/issues/193).
- **Curinga:** `?` vale uma letra, `*` várias. No texto completo não funciona como primeira letra.
- **Texto completo:** uma frase entre aspas e **uma** palavra, as duas com `+`: `+"Bento da Silva" +Rita`. Sem o `+` na frase, ela não é obrigatória e vem de tudo: numa busca de 27/12/2026, um `+` só trouxe 1,5 milhão de resultados, e os dois trouxeram um punhado. Com três obrigatórias quase sempre dá erro.
- **Casamento no texto completo:** use o noivo entre aspas e, como palavra, o sobrenome de solteira da **mãe da noiva**: `+"Bento Jatobá" +Sabiá`. O assento costuma trazer os pais dos dois, e juntar os dois nomes deixa a lista curta. Serve também ao contrário: a noiva com o sobrenome da mãe do noivo. *Engana* quando o assento não traz os pais, quando a mãe aparece só com o primeiro nome ou com o sobrenome do marido, e quando a transcrição erra o sobrenome: teste outras grafias. Testado em 28/12/2026, uma vez: voltou o casamento procurado, e a imagem confirmou os pais dos dois. O caminho ao contrário não foi testado. Dica de [gfbengel](https://github.com/gfbengel), no [PR 145](https://github.com/jotage0410/genealogia-brasil/pull/145).
- **Só pelos pais**, sem o nome do filho, acha criança indexada sem sobrenome.
- **Mulher como titular não veio?** Inverta: o marido como titular, ela como cônjuge.
- **Óbito que não aparece? Procure pelo viúvo, pela viúva ou por um filho.** O índice pode ter errado o nome **e** o ano de quem morreu. Os outros nomes do papel podem estar certos.
  1. Ponha como titular quem deve estar citado no óbito, com o nome inteiro, e o estado como lugar.
  2. Na lista, não olhe só as linhas "Principal". Veja também "Child", "Spouse" e "Other": ali a pessoa aparece dentro do registro de outra.
  3. Leia os pais e irmãos dessas linhas sem confiar no parentesco. O índice troca os papéis: o marido pode sair como filho, e a mãe da falecida como irmã dele.
  4. Um nome raro da família está ali? Abra a imagem e leia nome, data e parentesco.

  Exemplo inventado: o óbito de Rita Curió, de 1986, está no índice como "Fita", de 1810. A busca pelo marido, Bento Jatobá, mostra o registro, com ele como filho dela. *Engana* porque nome comum traz muitos homônimos: sem um segundo nome que bata, é outra família. O papel também pode citar filhos vivos: não use os dados deles. Testado em um óbito do Rio Grande do Sul, em 29/12/2026: várias buscas pelo nome da falecida, lendo só a primeira página de cada, não o mostraram, e a busca pelo marido mostrou. Dica de [bruschu](https://github.com/bruschu), no [PR 232](https://github.com/jotage0410/genealogia-brasil/pull/232).
- **Óbito de imigrante com o sobrenome pela metade? Busque só o começo, com curinga.** O cartório escrevia o que ouvia, e às vezes parava no meio do sobrenome.
  1. Junte os jeitos em que o sobrenome já apareceu nos papéis. Pegue as primeiras letras de cada um e ponha `*` no fim. Faça uma busca para cada começo.
  2. No nome, use o pedaço que vale nas duas línguas: `franc*` pega Francesco e Francisco. Quando o nome muda todo, como Giuseppe e José, faça duas buscas.
  3. O endereço fica assim: `familysearch.org/pt/search/record/results?q.givenName=franc*&q.surname=petir*&q.surname.exact=on`. Junte o lugar se vier gente demais.
  4. Na lista, não descarte pelo ano nem porque os pais estão sem sobrenome certo. Compare o primeiro nome do pai e da mãe, já traduzido.
  5. Abra a imagem e compare a rua e o número com os do óbito dos filhos. Mesma casa é prova forte.

  Exemplo inventado: Francesco Pettirosso, filho de Pietro e Caterina, está no óbito como "Francisco Petiros", filho de "Pedro Petiros" e "Catarina Petiros". A casa é a mesma em que a filha dele morreu oito anos depois. *Engana:* o índice pode errar também o ano; no caso testado, errou por seis. Confira pelos anos do livro. Nome comum sem outro dado que bata não basta. Zero aqui não prova nada, porque curinga com "exato" às vezes falha: tire um dos dois e refaça. Testado em 29/12/2026, em um óbito da Baixada Fluminense: com o sobrenome certo não vinha nada, e com o começo ele veio na primeira linha. Dica de [rodrigoleonessa](https://github.com/rodrigoleonessa).
- **Avós no nascimento civil** ficam como "outra pessoa citada". Busque no filme do cartório só pelo primeiro nome do avô, com "exato". Os maternos podem sair com o parentesco trocado: veja [os avós no lugar errado do índice](#nascimento-com-a-imagem-fechada-os-avós-podem-estar-no-lugar-errado-do-índice).
- **Partículas contam:** com "dos" e sem "dos" dão listas diferentes. Com sobrenome **exato**, escreva como está no índice: "Silva" exato deu zero, e "Da Silva" exato trouxe os registros (27/12/2026). Há registro indexado sem a partícula, então tente dos dois jeitos.
- **Lugar:** o registro pode estar indexado só como "Brasil". Deu zero? Tire o lugar.
- **Varrer um resultado grande de uma vez: `&count=100`.** O texto completo mostra 20 resultados por página. Acrescentando `&count=100` ao fim do endereço dos resultados, ele carrega até cem de uma vez. Um resultado de 76 itens, que vinha em quatro páginas, vira uma leitura só, e some o risco de pular uma página sem perceber. Para passar de cem, vá de `&offset=100`, `&offset=200`. *Engana:* acima de cem ele não passa, e a página fica pesada — espere o carregamento acabar antes de ler, senão você lê um zero falso. Testado em 29/12/2026, num resultado de 76 itens. Dica de [araujogbs](https://github.com/araujogbs), no [PR 200](https://github.com/jotage0410/genealogia-brasil/pull/200).

### Criança sem nome no índice

Em alguns livros antigos de batismo o índice guarda a criança como `UNKNOWN`, às vezes com o ano errado, e o pai só pelo sobrenome. A busca pelo nome da criança não acha, e a ficha dela fica sem fonte.

1. No texto completo, busque o nome do pai entre aspas e abra a página do batismo.
2. Leia o assento e anote o dia e o mês em que a criança nasceu.
3. Volte à visão normal da imagem. No **Índice de imagens**, procure a linha com o mesmo dia e mês, mesmo que o ano não bata.
4. Clique em **Anexar** nessa linha e confira os pais antes de ligar à ficha.

Exemplo inventado: "Bento Jatobá" no texto completo leva a uma página de 1870. No índice há uma criança sem nome, nascida em "5 March 1706": é o filho Curió, nascido em 5 de março de 1870.

*Engana* quando duas crianças nasceram no mesmo dia e mês: confira os pais na imagem. Testado em 29/12/2026, com três batismos do mesmo livro. Dica de [uaijoaopaulo](https://github.com/uaijoaopaulo), no [PR 241](https://github.com/jotage0410/genealogia-brasil/pull/241).

### Nascimento com a imagem fechada: os avós podem estar no lugar errado do índice
O nascimento no cartório costuma dizer os quatro avós. Quando a imagem não abre, o índice pode ter guardado os nomes, mas com o parentesco trocado.

1. Abra o registro do nascimento de um filho do casal e leia a página até o fim.
2. Olhe **Pais e irmãos** do pai da criança. Os avós maternos podem aparecer ali, como se fossem pais dele. Um sinal: a mãe da criança sai como "irmã" do próprio marido.
3. Olhe **Outras pessoas neste registro**. Os avós paternos podem estar soltos ali, no meio das testemunhas e do escrivão.
4. Repita com outro filho do mesmo casal. Os mesmos dois nomes de novo são uma boa pista.
5. Procure o batismo ou o casamento do pai com esses dois nomes como pais.

**Exemplo inventado:** no nascimento de Rita, filha de Bento Jatobá e Ana Curió, o índice dá Gaspar Curió e Joana Ipê como pais de Bento. São os sogros dele. Em "Outras pessoas" estão Simão Jatobá e Maria Sabiá, e os dois voltam no nascimento de um irmão de Rita. A busca pelo batismo de Bento, com Simão e Maria como pais, acha o assento.

*Engana:* testemunha, declarante e escrivão também caem em "Outras pessoas", e o índice não diz quem é avô. Sem ver a imagem, fica como **provável**, no máximo. Peça a certidão ou veja a imagem num centro do FamilySearch.

*Testado em 29/12/2026*, na coleção "Brasil, São Paulo, Registro Civil, 1925-2023", em três nascimentos das primeiras décadas do século 20, só no índice, porque as imagens estavam fechadas. Nos três, o pai da criança saiu com os pais da mulher como se fossem dele. Em dois, de irmãos, o batismo da mãe, lido na imagem, confirmou que o casal era o dela; no terceiro, só o sobrenome indica isso. Nesses dois, o outro casal estava em "Outras pessoas" (num deles, só pelos sobrenomes) e levou a um batismo com os mesmos pais, também lido na imagem. Dica de [fabfagundes10](https://github.com/fabfagundes10), no [PR 326](https://github.com/jotage0410/genealogia-brasil/pull/326).

## Texto completo: a sintaxe que o site documenta

O próprio FamilySearch publica a sintaxe da busca de texto completo, no botão **"DICAS DE PESQUISA"**, no alto da página de resultados. Vale a leitura:

| Símbolo | O que faz | Exemplo |
|---|---|---|
| `"..."` | frase exata | `"Bento Jatobá"` |
| espaço | **OU**, não E | `Bento Rita Belmiro` traz quem tiver qualquer um dos três |
| `+palavra` | **E**: obriga a palavra a estar na página | `+Rita` |
| `-palavra` | exclui a palavra | `-Bento` |
| `?` | curinga de uma letra | `Jat?bá` |
| `*` | curinga de raiz | `Curi*` acha Curió, Curiós, Curioso |

**O espaço ser OU explica um fracasso comum:** procurar três irmãos de uma vez devolve a soma dos três, não a folha onde os três estão juntos. A lista vem enorme e parece que a busca não presta.

### Dois irmãos de nome raro levam aos pais

Quando não se sabe o nome do pai e da mãe, mas a família lembra de dois irmãos de **nome pouco comum**, procure os dois ao mesmo tempo, cada um com `+`. Dois nomes raros na mesma folha costumam ser da mesma casa, e o registro de um deles pode dizer quem são os pais.

Exemplo inventado: a família lembra dos irmãos Belmiro e Sabiá, mas ninguém sabe o nome dos pais. `Belmiro Sabiá`, com espaço, devolve milhares. `+Belmiro +Sabiá` devolve um punhado, e um deles é um batismo em que os dois aparecem, um batizado e o outro como padrinho, com o nome do pai e da mãe.

*Engana:* as duas palavras podem cair em pessoas diferentes da mesma folha, e a transcrição automática erra nomes raros justamente por serem raros. Confira sempre na imagem.

Testado em 28/12/2026, num estado do Nordeste: dois primeiros nomes incomuns de irmãos, buscados com espaço, deram 2.299 resultados; com `+` nos dois, deram 8. Dica de [feliperfranca](https://github.com/feliperfranca), no [PR 184](https://github.com/jotage0410/genealogia-brasil/pull/184).

### Nome que também é palavra de reza

Alguns primeiros nomes são, ao mesmo tempo, palavras do texto litúrgico: **Hosana, Glória, Conceição, Assunção, Natividade, Salve**. No texto completo eles aparecem em livros de batismo por causa do **rito**, não por causa de uma pessoa, e enchem a lista de falso positivo.

Exemplo inventado: procurar a tia-avó Hosana num estado devolve centenas de folhas em que "hosana" é a palavra cantada na missa, e nenhuma é gente.

O que fazer: nunca busque esse nome sozinho. Junte com `+` um sobrenome da família, ou um segundo nome raro, e conte com uma lista ainda suja. Se der, prefira buscar pelos irmãos de nome comum e achar a pessoa pelo assento deles.

Testado em 28/12/2026, com um desses nomes: sozinho, 290 resultados num estado; somado a um sobrenome, 20, e vários ainda eram a palavra da reza. Dica de [feliperfranca](https://github.com/feliperfranca), no [PR 184](https://github.com/jotage0410/genealogia-brasil/pull/184).

**A mesma armadilha vale fora da igreja.** Muito prenome brasileiro é palavra do dicionário: **Divino, Aparecida, Natal, Rosa, Amparo, Luz**. Aqui o remédio é outro: **busque o nome inteiro como uma frase só**, não o nome curto. `+"Divino Jatobá da Mata"`, nunca `+"Divino Jatobá"`. Se o nome inteiro der zero, aí sim volte ao curto, lendo os trechos, e não a contagem. Cuidado redobrado em acervo de língua espanhola, onde palavras como "días", "luz" e "rosa" estão em toda folha de cartório e o buscador não separa os idiomas. Testado em 29/12/2026: um prenome que é palavra comum, somado a um sobrenome frequente, devolveu **1.124 resultados**, e na primeira página **nenhum era gente**: a palavra aparecia solta no meio de outra frase, metade em espanhol. O nome inteiro deu **zero**. *Engana:* a contagem alta faz parecer que o nome é comum, mas comum é a palavra. Dica de [araujogbs](https://github.com/araujogbs), no [PR 256](https://github.com/jotage0410/genealogia-brasil/pull/256).

### Lugar que também é palavra comum

Irmão do caso de cima, e mais traiçoeiro, porque o resultado parece legítimo. Muito topônimo brasileiro é também palavra do dia a dia: **Coluna, Palmas, Lavras, Barra, Cruz, Capela, Sobral, Boa Vista**. Em livro de óbito, a **causa da morte** usa essas mesmas palavras, e a busca devolve página atrás de página de medicina.

O que fazer: busque pelo **nome por extenso e antigo** da localidade, nunca pela palavra curta. Não `+"Coluna"`, e sim `+"Santo Antonio da Coluna"`. Se precisar mesmo da forma curta, case com outra expressão que só apareça em registro de gente — um sobrenome composto, nunca um termo médico.

Exemplo inventado: `+"Barra"` num livro de óbitos traz "barra de ferro", "Barra Funda" e "barra do rio"; `+"Barra do Ipê"` traz a cidade.

Testado em 29/12/2026: a palavra curta somada a um sobrenome devolveu oito resultados, e **os oito** eram a coluna vertebral — "neoplasia coluna", "coluna cervical", "fratura de coluna". Com o nome por extenso, a mesma busca deu zero, que era a resposta verdadeira. Dica de [araujogbs](https://github.com/araujogbs), no [PR 200](https://github.com/jotage0410/genealogia-brasil/pull/200).

### O nome antigo do distrito: onde achá-lo, e o que mais ele entrega

A regra de cima manda buscar pelo nome antigo. Veja como descobrir esse nome e o que mais ele mostra.

Muita cidade brasileira nasceu como distrito de outro município. Enquanto era distrito, o nome podia ser outro, muitas vezes o santo padroeiro mais o nome do lugar. Os livros de cartório e os papéis do fórum trazem **o nome antigo**. Os desmembramentos estão explicados em [toponímia](19-toponimia-e-desmembramentos.md).

1. **Ache o nome.** A página da cidade no **IBGE Cidades**, em "Histórico", traz o ano da emancipação, o nome de distrito e o município-mãe. A Wikipédia costuma repetir os três.
2. **Busque o nome antigo sozinho**, como frase única, sem sobrenome nenhum: `+"Santo Antonio do Passarinho"`. Esse é o **teste de cobertura**: se vierem documentos, há papel daquele lugar na busca, e o zero com sobrenome passa a dizer alguma coisa.
3. **Olhe sob que cidade os documentos estão catalogados.** Podem estar no **município-mãe**, e não na cidade de hoje. A cidade nova pode dar zero no catálogo e em Imagens, e o próprio site responde "procure no município que cerca este lugar".
4. Só então acrescente o sobrenome: `+"Santo Antonio do Passarinho" +"Jatobá"`.

**De quebra, essa lista mostra para onde a família foi.** Parte do que volta não é papel da região: são **óbitos de outros estados**, de gente registrada como "natural de" lá. Quando um ramo some de uma cidade, essa é uma boa pista de para onde ele foi.

Testado em 29/12/2026, num município de Minas emancipado em 1971: o nome de hoje deu zero no catálogo e zero em Imagens; o nome antigo, entre aspas, no texto completo, trouxe **76 documentos** do município-mãe, de 1890 a 1921, e também óbitos em **três outros estados**, de 1958 a 2011, de gente nascida no distrito. *Engana:* o nome antigo tem grafias ("Santo Antonio", "Sto. Antonio", "S. Antonio"), dois lugares podem ter o mesmo santo, e o que há do município-mãe pode **parar nos anos 1920**. Dica de [araujogbs](https://github.com/araujogbs), no [PR 256](https://github.com/jotage0410/genealogia-brasil/pull/256).

## Imagens: os lugares ao redor
O livro da sua cidade pode estar guardado com o nome de um distrito ou da cidade ao lado. Conferido em 27/12/2026:

1. Em Imagens, escreva a cidade e **escolha na lista** que abre. O site separa município, distrito e povoado com o mesmo nome, e troca de um para outro muda tudo.
   - **A lista não abriu?** São dois motivos, e os dois são silenciosos. Primeiro: o menu só aparece quando uma tecla **apaga**. Digite o nome com uma letra sobrando e aperte **Backspace**. Segundo: o nome precisa do **acento e da cedilha**. "Peçanha" abre a lista; "Pecanha" não abre nada, e a busca fica em zero resultados sem dizer por quê. Testado em 29/12/2026: duas tentativas sem cedilha não abriram menu nenhum; com a cedilha, a sugestão veio na hora, com o período que o município cobre ao lado. Dica de [araujogbs](https://github.com/araujogbs), no [PR 200](https://github.com/jotage0410/genealogia-brasil/pull/200).
2. No painel "Refinar pesquisa", veja "Lugares ao redor". Cada lugar vem com o número de livros. Toque em um para ver só os dele.
3. Deu zero? Suba um nível, pelo caminho em cima do nome (estado, município, distrito).
4. Para ver no mapa: "Opções", depois "Mostrar mapa em Refinar pesquisa".
5. No mesmo painel dá para filtrar por data e por tipo, como casamento ou falecimento. O filtro **"Life Event"** ("Evento") já diz, **antes de você abrir qualquer coisa**, quantos grupos de imagens há de cada tipo: Legal, Property, Marriage, Divorce. Num acervo de centenas de grupos, descobrir que só meia dúzia é de casamento, e de que anos são, leva um clique. *Engana:* o rótulo vem do catálogo, então livro mal classificado fica no tipo errado, e um acervo todo judicial pode marcar "casamento" em papéis que são só habilitação e licença para casar, não o assento. Testado em 29/12/2026, num município de Minas Gerais. Dica de [araujogbs](https://github.com/araujogbs), no [PR 200](https://github.com/jotage0410/genealogia-brasil/pull/200).
6. Quer um dia ou um período exato? Escolha o lugar e acrescente ao fim do endereço `&startDate=AAAA-MM-DD&endDate=AAAA-MM-DD`. O endereço fica assim: `familysearch.org/pt/records/images/search-results?place=NÚMERO&startDate=1915-01-01&endDate=1918-12-31`. O número do lugar aparece no endereço depois que você o escolhe na lista. Serve para ver, por bairro ou distrito e por ano, que livros estão on-line, e para achar volumes organizados por dia, como declarações de óbito. Exemplo inventado: Rita Curió morreu em 03/05/2021; com o município e as datas de 03 a 05/05/2021 aparecem os volumes desses dias. Testado em 28/12/2026 em dois bairros de uma capital. *Engana:* livro com cadeado aparece na lista, e a falta de um tipo de livro no período pode ser só a falta de filme, não de registro.

Número baixo não quer dizer que não há livro: ele pode estar indexado só como "Brasil" ou no nome antigo do lugar.

### Quem guarda o livro: o filtro por guardião
Cada livro em Imagens tem um **guardião**, o arquivo que tem o original: uma diocese, um cartório, um arquivo público. A busca de Imagens aceita esse nome como filtro. Assim você vê de uma vez o que aquele arquivo tem digitalizado num lugar, mesmo sem saber o nome da paróquia.

1. Faça a busca em Imagens pelo lugar, como no passo de cima.
2. Para ficar só com os livros de um arquivo, acrescente ao endereço da página `&custodian=` e o nome do guardião, com `%20` no lugar dos espaços. Exemplo: `&custodian=Arquivo%20Diocesano%20de%20Pouso%20Alegre`.
3. Tire o lugar do endereço (`place=`) para ver os livros desse arquivo em todos os lugares.

**Para que serve:** quando a paróquia mudou de nome, de padroeiro ou de diocese, a lista pelo nome da paróquia pode vir curta. Pelo guardião podem aparecer também os livros das capelas e dos distritos que ficaram no mesmo arquivo.

**Exemplo inventado:** Bento Jatobá foi batizado numa capela que virou paróquia em 1920. Os livros da capela estão no FamilySearch com outro nome, mas com o mesmo guardião, o arquivo da diocese. Filtrando pelo guardião, os dois aparecem juntos.

**Quando engana:** o nome do guardião precisa estar escrito igual ao do site, com acento e tudo. Copie de um endereço que o próprio site gerou, e não escreva de cabeça. Filtro com nome errado pode dar zero sem aviso. Testado em 28/12/2026 por uma pessoa logada, num município do sul de Minas, com o guardião "Arquivo Diocesano de Pouso Alegre": o site gerou o endereço com esse filtro. Não contei quantos livros voltaram, e não testei tirar o lugar. Dica de [felipera11](https://github.com/felipera11), no [PR 150](https://github.com/jotage0410/genealogia-brasil/pull/150).

## Não se engane
- Espere a página carregar: 6 a 10 segundos no registro, até 30 no texto completo. Ler cedo dá zero falso.
- **"Faça sua busca novamente" é erro do site, e é intermitente.** A mesma busca que falha volta a funcionar sozinha. Antes de anotar como não pesquisado, **recarregue a mesma URL**, sem mudar nada: em 28/12/2026, uma busca de texto completo que recusou com "Inclua o sobrenome" devolveu os resultados na segunda carga, com os mesmos termos. Só anote como não pesquisado se falhar duas ou três vezes seguidas.
- As palavras com `+` podem ser de pessoas diferentes da mesma folha. **E isso corta para os dois lados.** Um resultado é mais fraco do que parece: antes de escrever "achei fulano em tal lugar", abra a transcrição e leia o **assento inteiro**, não o trecho destacado, para ver se as duas expressões caem no mesmo registro. Já um **zero** pesa mais: com o teste de cobertura feito, ele indica que as duas palavras não foram lidas juntas em folha nenhuma dali. Anote no diário. Ainda não é prova: a transcrição pode ter lido errado um dos nomes. Testado em 29/12/2026: uma busca de sobrenome composto mais nome de cidade trouxe uma folha com quatro assentos seguidos — o sobrenome estava no assento de uma pessoa, e o nome da cidade no assento de outra, três linhas abaixo, como naturalidade de uma senhora sem parentesco nenhum com a primeira. Dica de [araujogbs](https://github.com/araujogbs), no [PR 200](https://github.com/jotage0410/genealogia-brasil/pull/200).
- A coleção "Brasil, Registros de Cemitérios" pode trazer a mesma pessoa duas vezes, com cidades de estados diferentes. Vimos isso em dois casos, em dezembro de 2026. Não use o lugar dela sem conferir no óbito.
- **Um sepultamento achado não quer dizer que a cidade está coberta.** A coleção "Brasil, Registros de Cemitérios, 1799-2024" é do país todo, mas muito desigual: num estado, pode ser quase só o grande cemitério da capital, com um ou outro registro do interior. Antes de confiar num zero, meça:
  1. Na busca de registros, abra "Collection", escreva `Cemetery`, marque "Brazil, Cemetery Records, 1799-2024" e aplique. O endereço passa a ter `f.collectionId=2137269`, e daí é só trocar o nome nele.
  2. Procure um **sobrenome muito comum** com o nome do município no campo de lugar.
  3. Veja de onde vêm os resultados. Quase todos da capital? O seu município não está coberto, e o zero ali não quer dizer nada.

  Exemplo inventado: a busca por Jatobá num distrito traz um sepultamento de 2009, com pai e mãe, e parece que o lugar está no índice. Com um sobrenome muito comum e o mesmo distrito, tudo volta da capital. Era um registro solto.

  *Engana:* o campo de lugar só muda a ordem, e resultado de outra cidade continua vindo: leia a cidade de cada um. Refaça o teste em cada município. Testado em 29/12/2026, num estado do Sudeste: sete sobrenomes de uma família deram zero, e o teste mostrou que ali a coleção é quase só o cemitério da capital. Dica de [araujogbs](https://github.com/araujogbs), no [PR 365](https://github.com/jotage0410/genealogia-brasil/pull/365).
- **No índice de cemitério, ano e idade podem estar trocados.** Vimos um assento numa pasta rotulada "set.–dez." de um ano dos anos 1930 indexado com o ano de oito anos antes e com a idade errada em quase vinte anos. A imagem dizia o ano da pasta. Se o ano do índice não bate com o rótulo da pasta, releia a imagem. Número por extenso em letra corrida se confunde: "sessenta" e "quarenta" parecem iguais. Testado em 28/12/2026, num livro de cemitério da capital paulista.
- **Data impossível no índice? Veja os vizinhos da mesma imagem.** Um casamento de "1900" de um noivo nascido em 1891 pode ser datado pelos outros registros da mesma imagem.
  1. Na ficha do índice, abra "Informações do documento" e anote o número do filme (DGS) e o "Image Number".
  2. Busque no mesmo filme: `https://www.familysearch.org/search/record/results?q.filmNumber=FILME&q.surname=SOBRENOME`, ou, para casamento, `&q.marriageLikePlace=CIDADE&q.marriageLikeDate.from=ANO&q.marriageLikeDate.to=ANO`. Só o filme não basta: o site pede algum termo a mais.
  3. Abra os resultados e procure o mesmo Image Number. A data deles é a data daquela folha.

  Exemplo inventado: "Bento Jatobá casou em 1900", com 34 anos e nascido em 1891. Outro casamento da mesma imagem 120 está indexado em 1925. O casamento é de 1925; "1900" era o primeiro ano do livro no catálogo. *Engana:* a imagem pode ter duas folhas, de datas diferentes, e o índice pode trocar gente entre assentos vizinhos. Testado em 28/12/2026, num livro de casamentos de um cartório do interior da Bahia, com imagem de cadeado: deu certo só com o índice. Dica de [helommr](https://github.com/helommr), no [PR 165](https://github.com/jotage0410/genealogia-brasil/pull/165).
- **Ano impossível, imagem fechada e vizinhos com o mesmo erro? O catálogo diz o ano do livro.** Serve para datar o registro e para saber que livro pedir ao cartório.
  1. Na ficha do índice, abra "Informações do documento" e copie o número do filme (DGS).
  2. Abra `https://www.familysearch.org/pt/search/catalog/results?q.filmNumber=DGS`, com o número no lugar de DGS, e entre no resultado.
  3. Em "Informações sobre microfilme/imagem digital", escreva o mesmo número no filtro. A coluna "Nota" mostra o tipo, o número do livro, a zona e os meses.

  Exemplo inventado: o índice diz que Bento Jatobá nasceu em "4 de março de 1810". A nota do filme diz "Nascimentos, 210 (1ª Zona), 1947 fev-mar". O livro é de 1947. *Engana:* a nota dá o período do livro, não o dia, e o registro pode ser tardio, de alguém nascido anos antes. Testado em 29/12/2026, em um filme de nascimentos de Porto Alegre, todo com cadeado. Dica de [henriquedpl](https://github.com/henriquedpl), no [PR 220](https://github.com/jotage0410/genealogia-brasil/pull/220).
- **Lugar de nome parecido cai em outro conjunto.** A busca por lugar no Catálogo pode devolver livros de paróquias de outra região, com nome parecido ou com o mesmo santo. Antes de folhear, leia os "Assuntos de localidade" de cada livro. Vimos isso em 28/12/2026 na Bahia: a busca por um município do sertão trouxe livros de três paróquias perto de Feira de Santana.
- **O índice pode pôr o registro no estado errado.** O campo de lugar vem do lote de indexação, não do assento, então quando o lote é etiquetado errado o erro vale para o lote inteiro. **Dá para reconhecer sem folhear**, olhando três coisas: o **nome da coleção**, o campo **"Other People on This Record"** (que costuma trazer o nome da cidade de verdade, grudado no nome de alguém) e o **número do filme**. Se os três apontam para um estado e o campo de lugar aponta para outro, o campo de lugar é que está errado — não descarte o registro: confira idade, nome dos pais e nome do cônjuge contra um documento que você já leu na imagem. Testado em 28/12/2026, num óbito de São Paulo que o índice imprimiu como da Paraíba: coleção, outras pessoas do registro e filme diziam São Paulo, e os pais batiam com um registro já lido. Dica de [araujogbs](https://github.com/araujogbs), no [PR 200](https://github.com/jotage0410/genealogia-brasil/pull/200). Quando nem isso resolve, folheie. Vimos um casamento de São Leopoldo, no Rio Grande do Sul, indexado como do Maranhão e com o ano anterior. A busca com cidade e ano deu zero, e a busca só pelos nomes também não mostrou o casamento na primeira página. O que resolveu foi folhear:
  1. Busque o casal sem lugar e sem ano. Os batismos dos filhos dão a época: comece um ou dois anos antes do mais velho.
  2. Abra o livro de casamentos da paróquia onde eles moravam e [folheie pela data](#folhear-um-livro).
  3. Achou? O título do livro, no alto da página, diz a paróquia de verdade. Anote o lugar e a data **da imagem**, e que o índice está errado.

  Exemplo inventado: Bento Jatobá e Rita Curió batizam a primeira filha em 1888. O casamento não aparece na busca. No livro da paróquia, em maio de 1887, está o termo, com os pais dos dois. *Engana:* o casal pode ter casado na paróquia da noiva, e pode haver outro casal de mesmo nome no outro estado. Testado em 28/12/2026, com um casamento só. Dica de [bruschu](https://github.com/bruschu), no [PR 104](https://github.com/jotage0410/genealogia-brasil/pull/104).
- O índice erra a letra: Q vira G, "Ferreira" vira "Ferrei- Ra", mês abreviado vira outro mês.
- **Os noivos têm a mesma idade no índice?** Abra a imagem e leia a idade de cada um por extenso. O índice pode ter copiado a do noivo para a noiva, ou o contrário, e você procuraria o nascimento na década errada. Exemplo inventado: o índice dá 27 anos para Bento Jatobá e para Rita Curió, e no papel ela tem 16. Testado em 29/12/2026, num casamento de 1921: a imagem dizia outra idade, e um papel de 1947 confirmou. Dica de [benjenheiro](https://github.com/benjenheiro), na issue [399](https://github.com/jotage0410/genealogia-brasil/issues/399).
- **O índice pode inventar um filho.** Na certidão de óbito, a máquina às vezes junta o nome de uma pessoa com o sobrenome de outra da mesma folha: o pai do morto, o médico do atestado, o escrivão, quem declarou. O resultado parece um filho que ninguém da família conhece.
  1. Separe o nome estranho em pedaços e procure de quem é cada um, na lista de pessoas do registro.
  2. Abra a imagem e leia a linha dos filhos. "Deixou filhos", sem nome, não confirma ninguém.
  3. Não há imagem aberta? Peça a certidão, e até lá o "filho" fica como pista. Não entra na árvore.

  Exemplo inventado: o óbito de Rita Curió, no índice, traz o filho "Gaspar Sabiá Horta", de 20 anos. Gaspar Sabiá é o pai dela, e Horta é o sobrenome do médico. A certidão só diz "deixou filhos". *Engana:* pode ser filho de verdade, com sobrenome mal lido. Por isso a imagem decide. Testado em dezembro de 2026, num óbito paulista: a certidão não traz esse filho, e o sobrenome dele é o do médico que assinou o atestado. O índice também tinha trocado o nome da mãe. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 332](https://github.com/jotage0410/genealogia-brasil/pull/332).
- Abra a ficha de cada pessoa do registro indexado. Profissão e idade só aparecem ali.
- **A idade do índice pode trocar dias por anos.** Ele guarda o número e perde a palavra do lado. O mesmo pode acontecer com meses. O bebê de vinte dias vira um homem de vinte anos, e a árvore ganha um adulto que não existiu.
  1. Antes de aceitar a idade num óbito, faça a conta: ela cabe no casamento dos pais e nos irmãos?
  2. Não cabe? Leia a idade na imagem, por extenso.
  3. Procura uma criança que a família diz que morreu pequena? Tire a idade e o ano de nascimento da busca. Deixe os pais, o lugar e o ano do óbito.

  Exemplo inventado: no índice, Simão Jatobá morre com "20 anos" em 1942. Os pais casaram em 1940. São vinte dias. *Engana:* pode ser também filho de um casamento anterior, com a mesma idade de verdade. Testado em dezembro de 2026, num óbito paulista: o índice dava anos, e a imagem dizia dias. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 333](https://github.com/jotage0410/genealogia-brasil/pull/333).
- **O mesmo registro pode ter dois índices, e só um abrir a imagem.** O índice abriu sem "Ver o documento original"? Antes de marcar "só índice", refaça a busca por outro caminho: pelo cônjuge, pelos pais, ou só com sobrenome, lugar e ano. Veio outra linha com a mesma data e o mesmo número de termo? Abra: ela pode ter a imagem.

  Exemplo inventado: o óbito de Bento Jatobá, de 1957, aparece em duas linhas. A que veio pela busca do nome dele não tem imagem; a que veio pela busca da esposa, Rita Curió, abre a certidão. *Engana:* nem todo registro tem a segunda linha, e data igual com termo diferente é outro registro. Testado em 28/12/2026, em um óbito de São Paulo. Dica de [almeidafb](https://github.com/almeidafb), no [PR 117](https://github.com/jotage0410/genealogia-brasil/pull/117).
- **Curinga com "exato" no campo vizinho pode dar zero.** Num teste, `Bent*` com `Jatobá` exato deu zero, e `Bento` com `Jatobá`, os dois exatos, trouxe dezesseis. Em outro teste, curinga e "exato" juntos funcionaram. O zero vem sem aviso: antes de acreditar, tire o "exato" ou o curinga e refaça.
- **A busca exige sobrenome.** Só com primeiro nome, mesmo com lugar exato e janela de dez anos, ela responde "Inclua o sobrenome para evitar esta mensagem" e não devolve nada. O mesmo no texto completo. Quando você tem o primeiro nome e a cidade, mas o sobrenome pode sair de dez jeitos no índice, faça uma busca para cada grafia, ou filtre lugar e ano com um sobrenome comum e leia a lista inteira procurando o primeiro nome.
- **No texto completo, nome de cidade solto não filtra a cidade.** Somar `+Cidade` ao sobrenome parece restringir, mas o texto completo procura a palavra em qualquer lugar da folha, e muita cidade brasileira tem o nome repetido em avenida, praça, bairro e fazenda de outros municípios. Num teste de 28/12/2026, um sobrenome somado a um município do ABC devolveu 1.270 resultados, e a primeira página inteira era de um cartório a 400 km dali, que fica numa avenida com o nome daquele município. Para filtrar lugar, use o painel **Local**, à esquerda dos resultados. Dica de [araujogbs](https://github.com/araujogbs), no [PR 102](https://github.com/jotage0410/genealogia-brasil/pull/102).
- **Frase de duas palavras entre aspas pode ser recusada.** `+"Bento Jatobá"` às vezes volta com "Inclua o sobrenome para evitar esta mensagem", enquanto `+"Bento" +"Jatobá"` e `+"Bento Jatobá Curió"`, de três palavras, passam. Se for recusada, separe em duas palavras, com aspas em cada uma. Aí elas podem ser de pessoas diferentes da mesma folha. Dica de [araujogbs](https://github.com/araujogbs), no [PR 102](https://github.com/jotage0410/genealogia-brasil/pull/102).
- **Sobrenome repetido no índice.** O escrivão escrevia o sobrenome na margem e de novo no texto, e a leitura automática pode juntar os dois: "Bento Jatobá Jatobá". Com o sobrenome marcado como exato, ele não aparece: desmarque. Em casamento escrito à mão, o índice também pode acertar os noivos e errar os pais. Exemplo inventado: na lista, Bento Jatobá é filho de gente desconhecida, e na imagem estão os pais certos. Testado em 29/12/2026, em casamentos e óbitos do Sul: não descarte um registro pelos pais da lista sem abrir a imagem. Dica de [joaoschlickmann](https://github.com/joaoschlickmann), no [PR 312](https://github.com/jotage0410/genealogia-brasil/pull/312).
- **Casamento guardado no ano "1000".** Quando o índice erra o ano e corta o sobrenome, a busca por nome e década dá zero. Procure o noivo ou a noiva no [texto completo](#as-quatro-buscas): pode vir a linha do [índice no começo do livro](#o-índice-no-começo-do-livro), com o número da folha. Exemplo inventado: o casamento de Rita Curió, de 1952, está no ano "1000". O texto completo acha o nome dela no índice do livro, com "fl. 86". Testado em 29/12/2026, em um livro de cartório dos anos 1950. Dica de [joaoschlickmann](https://github.com/joaoschlickmann), no [PR 312](https://github.com/jotage0410/genealogia-brasil/pull/312).

## A busca não acha: folheie pela transcrição

Livro com texto completo mostra a transcrição ao lado da imagem, e ela muda junto quando você troca o número da imagem.

1. Abra uma página do livro pela busca, de preferência o batismo de um irmão.
2. Deixe o painel Transcript aberto e troque o número no campo Image até chegar perto do ano.
3. Passe uma por uma, procurando só um pedaço do nome.
4. Achou? Leia na imagem. Texto curto ou embaralhado também pede a imagem.
5. Anote as imagens que passou.

Serve quando o padre escreveu "ignoram-se os avós", ou quando a máquina leu mal um dos nomes. Cuidado com o nome do padre, que se repete em cada assinatura. Testado em 28/12/2026. Dica de [henriquedpl](https://github.com/henriquedpl), no [PR 87](https://github.com/jotage0410/genealogia-brasil/pull/87).

## Deu zero? Ainda não acabou

**A página terminou de carregar?** A busca de texto completo mostra (0) enquanto ainda procura, às vezes por mais de 20 segundos. Barras cinzas no lugar da lista querem dizer "espere". O zero de verdade traz uma frase dizendo que não há resultados, na língua da página ("No Results Found", em inglês). Visto em 28/12/2026. Dica de [henriquedpl](https://github.com/henriquedpl), no [PR 85](https://github.com/jotage0410/genealogia-brasil/pull/85).

Na busca de registros, olhe o **título da aba**: só leia a lista quando ele virar "Resultados da pesquisa - nome - Página 1 de N". Sem "Página" no título, a busca ainda roda ou está mesmo vazia. Exemplo inventado: a tela diz (0) por seis segundos, e depois o título mostra "Página 1 de 12". Testado em 28/12/2026: quatro buscas lidas cedo demais pareciam vazias, e uma delas tinha mais de um milhão de resultados. Dica de [FellipeMAF](https://github.com/FellipeMAF), na issue [193](https://github.com/jotage0410/genealogia-brasil/issues/193).

**Terminou e deu zero, ou "Inclua o sobrenome para evitar esta mensagem" com o sobrenome escrito?** Recarregue a mesma página 5 a 10 segundos depois, sem mudar nada. Na primeira carga isso acontece muitas vezes, e na segunda vêm os resultados. Continua? Troque `%20` por `+` entre as palavras do endereço: a mesma busca às vezes passa ([issue 193](https://github.com/jotage0410/genealogia-brasil/issues/193)). Um zero do texto completo só vale depois de recarregar. Exemplo inventado: `+"Bento Jatobá" +Curió` dá zero; a mesma página, recarregada, traz três folhas. Visto várias vezes em 28/12/2026.

O zero pode ser da busca, e não do livro. Quando você tem motivo para achar que a pessoa está naquele livro, faça nesta ordem:

1. **Acerte o ano.** Depende de onde você está buscando:
   - **Dentro de um livro só** (pelo número do filme): tire o ano. Os dois filtros juntos escondem resultado. O motivo mais provável é o site datar o livro errado, ou não datar. Num filme nosso, um sobrenome deu 0 com o ano e 56 sem ele. Sete eram do livro e da época que interessavam.
   - **Na busca aberta**, sem filme: não tire. Sem o ano podem vir 40 mil resultados. Vá por períodos de 10 anos, um de cada vez, e anote quantos vieram em cada um. Ainda é muito? Períodos de 5 anos, ou junte o lugar ou o nome da mãe. Veja na tela se o site aceitou o período.
2. **Busque só o primeiro sobrenome**, dentro do filme, e leia a lista toda. O segundo é o que mais sai errado.
3. **Troque de pessoa.** A máquina pode ter destruído o nome do pai e lido bem o da mãe. No casamento, tente o outro noivo.
4. **Sobrenome raro?** Faça a lista de como ele pode sair errado, a partir do primeiro achado: letra trocada, letra a mais, palavra partida no fim da linha.
5. **Passe para o texto completo**, com o nome entre aspas e a cidade: `+"Nome Completo" +Cidade`. Um óbito que deu zero na busca por nome com a cidade veio em primeiro lugar assim, em 27/12/2026.
6. **Leia folha por folha** os anos que importam. Dois papéis fortes da nossa pesquisa só saíram assim.

**Sobrenome com til ou acento: desconfie do zero.** O texto completo procura no que a máquina leu da imagem, e em letra manuscrita o til e os acentos são o que ela mais erra. **Brandão** vira **Brando**, **Conceição** vira **Conceicao** ou **Conceiçao**. Antes de aceitar o zero, busque também a forma **sem acento e sem til**, a forma **truncada** do jeito que a máquina erraria, e um **nome próprio raro** da mesma pessoa no lugar do sobrenome. Exemplo inventado: o livro traz "Rita Curió Jatobá", a máquina leu "Rita Curio Jatoba", e a busca pela forma certa dá zero. A busca por "Curio" acha. *Engana* porque a forma sem acento traz muito mais ruído, inclusive espanhol e português de Portugal: some o lugar ou o ano para apertar. Testado em 29/12/2026: um assento que eu já tinha **aberto e lido na imagem**, com o sobrenome escrito com til, não aparecia na busca por esse sobrenome. Falta anotar qual das outras formas traz o registro. Dica de [araujogbs](https://github.com/araujogbs), no [PR 230](https://github.com/jotage0410/genealogia-brasil/pull/230).

**No texto completo, dentro de um filme, teste também o contrário.** Ali já vimos o zero sumir quando se *põe* o ano:
1. Busque o sobrenome com o número do filme, sem ano.
2. Deu zero? Ponha um período que cubra o filme inteiro e refaça.
3. Ainda zero? Troque o campo: só o sobrenome, depois o nome completo.
4. Se usar o lugar, escreva só o município, sem província nem país.
5. Busque um sobrenome que você já viu naquele livro. Também deu zero? O problema é da busca. Vá ao índice do ano, que em livro de cartório costuma ficar no fim.

Exemplo inventado: "Jatobá" no filme dá zero. Com o período de 1866 a 1890, traz catorze. Testado em 28/12/2026, em filmes de registro civil do sul da Itália: um sobrenome deu 0 sem o ano e 14 com ele. *Engana* quando o site está falhando e devolve vazio para tudo: refaça mais tarde. Dica de [gabriellorencetti](https://github.com/gabriellorencetti), no [PR 164](https://github.com/jotage0410/genealogia-brasil/pull/164).

**Exemplo inventado:** você procura um filho de Simão Jatobá Curió por volta de 1850. Com o ano, zero. Sem o ano, só "Jatobá" no mesmo filme traz doze. Um deles é "Simão Jatobá Cario", casado com a mesma Rita. É ele.

**Quando engana:** sem o ano aparece gente de outra época, então confira a data na página. Por período, fica de fora o registro que o site não datou: para esse, só dentro do filme. Sobrenome comum só rende dentro de um filme. E zero que você teve com filtro de ano, no passado, precisa ser refeito.

### O catálogo deu zero? A busca de Imagens é outra base
O catálogo (`/search/catalog`, campo Lugar) e a busca de Imagens (`/records/images/search-results`, caixa Place) **não leem o mesmo acervo**. Cidade que o catálogo não conhece pode ter centenas de grupos de imagem, e livro que está no catálogo pode não ter imagem nenhuma on-line.

1. Busque a cidade no catálogo, pelo campo Lugar.
2. Deu zero? Busque a **mesma cidade** na busca de Imagens.
3. Faça o contrário também: livro que apareceu no catálogo nem sempre aparece em Imagens.
4. Nos dois, teste o estado inteiro antes de aceitar o zero. Se o estado responde, a busca está funcionando e o zero é da cidade.

**Exemplo inventado:** a cidade onde morava Bento Jatobá dá **zero** no catálogo, sem uma obra sequer, e **684 grupos de imagens** na busca de Imagens, quase todos processos de cartório judicial. Quem parou no catálogo perdeu o acervo inteiro.

**Testei** em 29/12/2026, numa pesquisa real, nas duas cidades vizinhas que me interessavam, com o estado inteiro como teste de cobertura: o estado devolveu 49 obras no catálogo, o que mostra que a busca funcionava e o zero era mesmo da cidade.

**Quando engana:** livro listado no catálogo pode estar sem imagem on-line, ou só abrir num centro do FamilySearch. E nenhum dos dois mostra o que a paróquia ou o cartório nunca deixou filmar. Dica de [araujogbs](https://github.com/araujogbs), no [PR 245](https://github.com/jotage0410/genealogia-brasil/pull/245).

### O registro pode estar na ficha de um parente
O índice às vezes grava o ano ou um nome errado, e aí nenhuma busca por nome, lugar e década acha o registro. Mas alguém pode ter anexado esse registro a uma ficha da árvore coletiva.

1. Na Árvore Familiar, abra a ficha do pai, da mãe, do sogro ou de um irmão de quem você procura. Vale até ficha que parece errada.
2. Abra a aba **Fontes**. Clique no título de cada fonte para abrir: ela mostra as outras pessoas do registro, como filhos, genros e noras.
3. A lista é longa? Role até o fim. As últimas fontes só aparecem depois de rolar.
4. Achou o nome que interessa? Abra o link do registro e depois a imagem.
5. Compare o ano e os nomes da imagem com os do índice, e anote a diferença no diário de buscas.

**Exemplo inventado:** o casamento de Bento Jatobá não sai em busca nenhuma. Na ficha do pai dele há onze fontes. A quinta é um casamento em que Bento aparece como filho, com a data "1817". Na imagem, o ano é 1917, e a mãe, que o índice chama de Joana, é Josefa.

**Quando engana:** fonte anexada não prova que a ficha está certa. Veja [a ficha já estava pronta](02-prova.md#a-ficha-já-estava-pronta-como-medir-o-que-ela-vale). No teste, a ficha onde o registro estava trazia o nome do pai trocado. E o que vale é a imagem: sem ela, continua **só índice**.

Testado em 28/12/2026, uma vez: duas buscas por nome, lugar e década tinham dado zero para um casamento civil da década de 1920; ele estava entre as fontes da ficha do pai do noivo, com o século errado no índice. Dica de [dantba](https://github.com/dantba), no [PR 133](https://github.com/jotage0410/genealogia-brasil/pull/133).

## O índice deste livro serve? Faça a conta
Antes de aceitar um zero, veja quanto do livro está no índice:

1. Abra o livro e leia algumas folhas. A primeira imagem tem cadeado? Digite um número do meio: às vezes só o começo está fechado.
2. Anote dez nomes, ou dez casais, com o ano.
3. Procure os dez na busca de registros, com lugar e ano. Procure dois ou três também no texto completo.
4. Vieram quase todos? O zero pesa. Vieram poucos? O zero não diz nada: folheie.

**Exemplo inventado:** Bento Jatobá e Rita Curió estão na folha 10, mas a busca por Bento Jatobá dá zero. O índice pulou o casal.

**O que voltou no teste, em 27/12/2026:** num livro de casamentos de Viçosa, em Alagoas (filme 005536559), só 4 de 10 casais lidos no papel vieram na busca. No texto completo, nenhum dos 2 testados.

**Quando engana:** a grafia pode ser outra no índice, então a conta pode ser um pouco melhor do que parece. E vale só para aquele livro: o vizinho pode estar bem indexado. Dica de [Slayther13](https://github.com/Slayther13), no [PR 50](https://github.com/jotage0410/genealogia-brasil/pull/50).

### O teste da Maria: a máquina leu este livro? E até que ano?
Antes de acreditar num zero, procure uma palavra que **tem** de existir ali. Em livro brasileiro de igreja ou de cartório, "Maria" serve quase sempre. São dois minutos, sem abrir imagem nenhuma.

**No texto completo, para um livro só.** Busque `Maria` dentro do filme, com `q.text=Maria&q.groupName=000000000`.

- Vieram dezenas? A máquina leu o livro, e o zero do seu sobrenome passa a dizer alguma coisa.
- Veio zero, mesmo depois de recarregar? A máquina não leu. Nenhum zero dali vale: só folheando.

**No índice, para uma cidade.** Busque o primeiro nome `Maria` com a cidade e **um ano por vez**: `q.givenName=Maria&q.birthLikePlace=CIDADE&q.birthLikeDate.from=1925&q.birthLikeDate.to=1925`. Anote quantas vieram em cada ano. Onde a conta despenca, o índice acaba. O site pediu "Inclua o sobrenome"? Ponha um sobrenome comum, o mesmo em todos os anos.

**Exemplo inventado:** "Jatobá" dá zero num livro de nascimentos. "Maria" também. O problema é do livro, e não do Bento: ele entra na fila de folhear. No índice da cidade, "Maria" dá 380 em 1924, 90 em 1926 e nenhuma em 1929, o ano em que Rita nasceu. O zero dela não quer dizer nada.

**O que voltou no teste, de 25 a 27/12/2026:** em sete livros, "Maria" deu zero, e em nenhum deles o zero dos sobrenomes valia. Num volume de 1810 a 1818, deu 101 páginas, e ali o zero dos outros nomes pesou. No índice de um município de Sergipe, "Maria" deu 405 fichas de nascimento em 1925, 101 em 1926 e nenhuma em 1927, 1938 e 1951.

**Quando engana:** ano com conta baixa pode ser livro pela metade, e não o fim do índice: teste mais dois ou três anos. E o índice e o texto completo são bases separadas. Num livro de óbitos, o texto deu zero para todos os sobrenomes de uma família, e o índice do mesmo livro tinha dez registros dela. Faça o teste nos dois. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 303](https://github.com/jotage0410/genealogia-brasil/pull/303).

### A imagem para num ano, o índice vai muito além
Para uma cidade, "o que o FamilySearch tem" são **duas coisas**, e elas não cobrem os mesmos anos:

- **As imagens** dos livros, que você acha em Imagens ou no Catálogo. Elas param num ano.
- **O índice** estadual, como "Brasil, São Paulo, Registro Civil, 1925-2023". Ele costuma ir **décadas além** das imagens.

Isso tem duas consequências. Dá para achar o registro no índice e **não ter imagem nenhuma** para conferir. E dá para concluir errado que "a cidade acaba em tal ano" olhando só as imagens.

1. Antes de dizer "não tem", olhe as duas: busca de **Imagens** pelo lugar **e** busca de **Registros** com filtro de lugar e ano.
2. Achou no índice e não tem imagem? O achado fica em **só índice**, nunca em provado.
3. **Teste o zero com um sobrenome comum** na mesma cidade e no mesmo período. "Silva" dá centenas e o seu nome dá zero? A cobertura existe, e o problema é o nome. "Silva" também dá zero? Aí é falta de cobertura.

**Exemplo inventado:** numa cidade do interior paulista, as imagens de óbito vão até 1975 e as de casamento até 1942. Mesmo assim, uma busca por óbitos daquela cidade em 1989 devolve centenas de resultados indexados, de livros que não estão disponíveis em imagem.

**O que voltou no teste, em 28/12/2026:** numa cidade onde as imagens de óbito param em julho de 1975, uma busca por óbitos de 1978 a 1992 com um sobrenome comum devolveu 253.

**Quando engana:** o índice é leitura de máquina e erra muito em data e grafia. Ele serve para achar, não para provar. E a conta vale para aquela cidade: a vizinha pode estar coberta de outro jeito. Dica de [araujogbs](https://github.com/araujogbs), no [PR 97](https://github.com/jotage0410/genealogia-brasil/pull/97).

### Censo: quem morava na mesma casa
Serve quando o índice de um censo ou de uma lista de moradores traz só pessoas soltas, sem dizer quem é pai, mãe ou filho.

1. Ache uma pessoa e anote o código do registro, que vem depois de `1:1:` no endereço.
2. Na mesma coleção, busque os outros sobrenomes que você espera naquela casa.
3. Compare os códigos. Só o fim muda (`BP4`, `BP7`, `BPC`)? Eles podem ter entrado no índice um atrás do outro, na ordem do papel.
4. Abra a imagem e ponha `?view=index` no fim do endereço. O painel lista os nomes daquela folha em ordem, e você vê onde a casa começa e acaba.
5. Leia a imagem. O código parecido é pista, e quem prova é a folha.

Exemplo inventado: Bento Jatobá e mais cinco pessoas têm códigos quase iguais. No painel, as seis estão em fila, e depois vem Gaspar Sabiá, chefe da casa seguinte.

*Engana:* a casa pode ficar dividida entre duas folhas, então veja também a seguinte. E estar em fila não é ser parente: criado e hóspede entram junto. Testado em 29/12/2026 em dois censos da mesma cidade: nos dois, a imagem confirmou a casa. Dica de [benjenheiro](https://github.com/benjenheiro), na issue [394](https://github.com/jotage0410/genealogia-brasil/issues/394).

### O livro que a busca nunca leu
Há livro aberto, com foto, que não tem transcrição. A busca de texto completo não passa por ele e não avisa. O zero dela não vale para esse livro.

1. Em **Imagens**, escolha o lugar e veja a lista de livros. Repita com o nome antigo do município: a lista pode ser outra.
2. Abra o livro e veja o painel **Transcrição** em três ou quatro páginas escritas, longe uma da outra.
3. Vazio em todas? Anote "sem transcrição" e leia na imagem. Em processo de casamento, comece pela capa, que costuma ter o nome dos noivos.
4. Antes disso, procure na lista um livro de **proclamas**, os avisos de casamento. Pode estar com o rótulo "Registro de casamento". Ele junta noivos, pais e lugar onde moravam.

**Exemplo inventado:** a busca por "Jatobá" dá zero numa cidade. O volume de casamentos de 1943 nunca foi transcrito. Na capa de um processo está Bento Jatobá, e dentro, os pais dele.

**Quando engana:** página em branco também mostra o painel vazio. E, se a foto não abrir, o problema é do site naquela hora: pare e volte depois. Testado em 27/12/2026, por amostra, nos livros de uma cidade: quase todos os de casamento estavam sem transcrição, e o de proclamas tinha. Dica de [maronpsi-coder](https://github.com/maronpsi-coder), no [PR 51](https://github.com/jotage0410/genealogia-brasil/pull/51).

### Sem transcrição e sem achar o nome: o que ainda dá para fazer no livro
Três coisas que ajudam quando você já listou os livros da cidade em **Imagens** e a busca por nome não trouxe nada:

1. **Veja a tabela de nomes embaixo da imagem.** O painel Transcrição está vazio? Abra a mesma imagem sem `view=fullText` no endereço. Em alguns livros o site mostra ali os nomes, as idades, os pais e a data daquela folha. Passe imagem por imagem e leia a tabela. Achou um nome parecido? Confira na foto.
2. **Leia também os livros dos anos seguintes.** O livro de nascimentos traz a data em que a pessoa foi **registrada**, que pode ser anos depois do parto. Criança que falta no ano certo pode estar mais adiante, às vezes junto com os irmãos, registrados no mesmo dia.
3. **Título estranho não descarta o livro.** O site pode dar ao livro o nome de um lugar que não tem nada a ver com ele, como o de uma escola. Leia um registro inteiro: ele diz a paróquia ou o distrito de verdade.

**Exemplo inventado:** Rita Curió nasceu em 1896, e o livro desse ano não a traz. No livro de 1904, o pai, Bento Jatobá, registra no mesmo dia Rita e dois irmãos.

**O que voltou no teste, em 28/12/2026:** nos livros de nascimentos de Taquara, no Rio Grande do Sul, de janeiro a abril de 1904 (filme 004090051, itens 3 e 4), há crianças nascidas desde 1894. Num livro de óbitos de Santo Antônio da Patrulha sem transcrição (filme 004090822, item 6), a tabela trouxe os nomes. Um livro com nome de escola municipal (filme 004090067, item 1) era do cartório de Santa Cristina do Pinhal.

**Quando engana:** a tabela é leitura de máquina, erra nome e data e pula registro. Não apareceu nela? Isso não prova que o registro não existe. E nem todo livro tem a tabela. Dica de [bruschu](https://github.com/bruschu), no [PR 131](https://github.com/jotage0410/genealogia-brasil/pull/131).

### A transcrição deste livro presta? Faça a amostra
A conta de cima mede o índice. Esta mede a **transcrição**, o texto que a busca de texto completo usa. Serve para saber quanto vale um "não apareceu".

1. Escolha umas dez imagens espalhadas pelo livro, não só do começo.
2. Leia cada uma **primeiro na foto** e anote os nomes completos. Só depois abra a transcrição. Na ordem contrária, você lê o que a máquina sugeriu.
3. Conte como perdido o nome que a busca pelo sobrenome não acharia: trocado demais ou ausente.
4. Anote as formas erradas que viu e refaça a busca com elas.
5. Perdeu muito, ou o livro é o mais provável para o seu caso? Leia folha por folha.

**O que voltou no teste:** em 27/12/2026, em nove livros de cartório do Agreste de Pernambuco, de 1889 a 1932, a transcrição perdeu 163 de 956 nomes (17%). O melhor livro perdeu 6% e o pior, 27%. Nome de sítio saiu errado cerca de metade das vezes nos quatro livros em que olhei isso. A assinatura de um mesmo funcionário saiu certa em 5 de 19 vezes; o nome dele escrito no texto, em 3 de 3.

**Exemplo inventado:** a busca por "Curió" dá zero. Na amostra, "Curió" virou "Cunó" e "Carió". Com as duas formas, aparece Rita.

**Quando engana:** dez imagens dão uma ideia, não uma medida exata, e uma folha apagada pesa muito na conta. Dica de [Lucasilva999](https://github.com/Lucasilva999), no [PR 84](https://github.com/jotage0410/genealogia-brasil/pull/84).

**Anote até onde você leu**, para não descartar ninguém por engano meses depois:

| Anote | Quando | Descarta alguém? |
|---|---|---|
| simples | só busca, índice do site ou transcrição | não |
| parcial | leu na foto uma parte: alguns anos, só a margem, só os noivos | só dentro do que leu |
| completa | leu na foto todas as folhas que abrem, com pais e testemunhas | quase: sobram as folhas fechadas |

## Folhear um livro
1. Abra uma imagem do começo, uma do meio e uma do fim. Anote o ano de cada uma.
2. Calcule a posição pela data e pule direto.
3. Leia a margem: ela traz os nomes.
4. O assento começa ou acaba no corte da página? Abra a imagem vizinha.

### Óbito fora do índice: vá ao livro pelo lugar e pelo dia
Serve para achar, ou descartar, um óbito que a busca por nome não traz, quando você sabe mais ou menos o dia e a região.

1. Em [Imagens](https://www.familysearch.org/pt/records/images/), escolha o município e o ano. Veja a lista de livros, com as datas de cada um.
2. Abra o livro e escreva um número do meio no campo da imagem. Leia a data e vá dividindo ao meio até cair no dia.
3. Leia uma semana para cada lado. O óbito pode ter sido registrado dias depois da morte.
4. Não está? Repita no município vizinho. Quem morre em hospital costuma ser registrado onde fica o hospital, e não onde morava.
5. Anote cada livro com os dias lidos, mesmo sem achar.

Exemplo inventado: Bento Jatobá morreu em março de 1968, segundo a família. Lidos quatro livros de dois municípios vizinhos em volta do dia, ele não está em nenhum. Ou a data está errada, ou o registro é de outra cidade.

*Engana* porque a data no título do livro pode estar errada: um dizia só agosto e trazia maio. O livro de um distrito pode estar com o nome do município antigo. E há lugar em que a lista só mostra processo da Justiça, sem livro de cartório. Testado em 27/12/2026, em cinco livros dos anos 1970 da Baixada Fluminense: deu para descartar, não para achar. Dica de [rodrigoleonessa](https://github.com/rodrigoleonessa).

### Filme com vários livros: ache onde cada um começa
Um filme de cartório pode juntar dez ou mais livros, com milhares de imagens. Você tem o número do livro e da folha, tirados da margem de outro registro (caminho 115 de [caminhos](01-caminhos.md), do [PR 114](https://github.com/jotage0410/genealogia-brasil/pull/114)), e precisa chegar lá sem passar imagem por imagem.

1. Abra o filme pelo número: `https://www.familysearch.org/search/film/NÚMERO`. Ele abre em grade, com as miniaturas.
2. Para pular, ponha `&i=` no fim do endereço, com o número da imagem **menos um**: `&i=1499` abre a grade na imagem 1500.
3. Procure na grade um cartão preto escrito "FIM" e, logo depois, duas ou três miniaturas com cadeado. É a troca de livro. A primeira miniatura com página depois delas é o começo do livro seguinte. Anote o número.
4. Abra essa imagem com o botão "View single image" e leia o ano. Não é o livro que você quer? Pule para a troca seguinte.
5. No livro certo, conte: cada imagem mostra o verso de uma folha e a frente da seguinte. A folha 22 fica umas 22 a 24 imagens depois do começo. O número da folha está impresso no canto de cima da página da direita.
6. Leia a folha indicada e a página antes dela: "fls. 22" na margem pode ser o verso da 22.
7. Letra miúda? O botão de baixar, com a seta para baixo, dá a página inteira em tamanho grande. Lê-se melhor do que aproximando na tela.

**Exemplo inventado:** a margem do casamento de Rita Curió diz "faleceu, livro C-7, fls. 22". O filme de óbitos do cartório tem 3.000 imagens. Na grade, há um cartão "FIM" na imagem 1200 e outro na 1410. A imagem 1204 é de 1938, o ano da anotação: o livro é esse. A folha 22 está na imagem 1226, e o óbito da Rita, no verso.

**Quando engana:** o cadeado no cartão de abertura não quer dizer livro fechado: as páginas seguintes podem abrir. Miniatura cinza pode ser só a grade carregando; espere antes de contar como troca de livro. Entre um livro e outro pode haver páginas de índice do livro anterior: abra uma para saber onde está. E o número do livro no cartório não é a ordem dele no filme: confira pelo ano.

Testado em 28/12/2026, num filme de óbitos de registro civil da Paraíba, com 3.318 imagens e 16 livros: a folha anotada na margem de um casamento estava 14 imagens depois do começo do livro, e o óbito, que a busca por nome e o texto completo não achavam, estava no verso dela. Dica de [dantba](https://github.com/dantba), no [PR 133](https://github.com/jotage0410/genealogia-brasil/pull/133).

### Livro "desordenado": mapeie os anos antes de ler
No catálogo, muitos livros aparecem como "desordenado : falta anos". Antes de ler página por página, descubra que anos o livro tem. Assim você não gasta horas num livro que nem tem o ano procurado.

1. Olhe o painel **Índice de imagens** de uma página. "Não há indexação" quer dizer que a busca por nome nunca vai achar esse livro: vai ser preciso ler a imagem.
2. Abra o filme na grade de miniaturas e aperte o "−" até ver umas cem de uma vez. Os grupos de duas ou três imagens com cadeado costumam marcar onde cada livro começa e termina.
3. Abra uma imagem a cada 20 ou 30 e leia só a primeira linha da página ("Aos ... de ... de mil oitocentos e ..."). Monte uma tabela: número da imagem e ano.
4. Onde dois vizinhos da tabela deixam um buraco de anos, abra as imagens do meio até achar o salto.
5. Leia linha por linha só o trecho que cobre o ano que você procura.

**Exemplo inventado:** o livro "Batismos 1875-1888" tem 100 imagens. A imagem 20 é de 1877, e a 22 já é de 1887. O livro não tem 1878 a 1886: o batismo de Bento Jatobá, de 1880, não está nele, e não adianta ler o resto.

**Quando engana:** livro desordenado pode ter uma folha solta de outro ano no meio. A amostra diz onde está a maior parte, não garante que o ano falta. Escreva "não achei nas amostras", não "não existe". Testado em 28/12/2026, em 4 livros de uma paróquia, com umas 50 imagens abertas: o buraco de anos apareceu sem ler os livros inteiros. Dica de [helommr](https://github.com/helommr), no [PR 165](https://github.com/jotage0410/genealogia-brasil/pull/165).

### O índice no fim do livro
Livro de cartório pode ter, nas últimas imagens, um índice por letra, com o número do registro e a folha. Serve para saber em minutos se um nome está no livro, quando a transcrição automática erra muito.

1. Abra o livro e pule para as últimas 40 imagens.
2. Procure a letra do **primeiro nome**. As abas na borda da página ajudam.
3. Leia na imagem. A transcrição mistura as colunas de número, nome e folha.
4. Com o número, volte ao registro. A numeração é seguida: abra uma página qualquer e calcule quantas pular.
5. Teste com alguém que você já viu naquele livro. Está no índice? Então o índice merece mais confiança.

**Exemplo inventado:** Rita Curió pode estar no livro de óbitos de 1991 a 2007. Em vez de ler 600 imagens, você abre a página do R. Ela está lá: registro 2.345, folha 75.

**Quando engana:** nem todo livro tem índice. Quem fez pode ter pulado gente, e alguma página pode estar com cadeado. Nome igual não basta: abra o registro. Nome com duas grafias, como Luísa e Luzia, pede ler a letra inteira. Testado em 27/12/2026, em um livro de óbitos de 636 imagens. Dica de [maronpsi-coder](https://github.com/maronpsi-coder), no [PR 52](https://github.com/jotage0410/genealogia-brasil/pull/52).

### O índice no começo do livro
O índice por letra também pode estar nas primeiras imagens. Vale olhar quando a busca por nome dá zero e você tem o lugar e o ano.

1. Em **Imagens**, escolha o lugar e abra o livro do ano.
2. Olhe as primeiras 30 imagens em miniatura. Página com uma coluna de nomes e outra de números é índice.
3. Procure a letra do **primeiro nome**. As letras podem estar fora de ordem, e uma letra pode continuar mais adiante.
4. O número ao lado pode ser a **página**, e não a imagem nem o registro. Veja em que imagem está a página 1 e calcule: se cada imagem mostra duas páginas, a página 35 fica umas 17 imagens depois.
5. Abra o registro e confira data e pais.

**Exemplo inventado:** a busca por Rita Curió dá zero. No índice está "Rita Curió, 35". A página 1 está na imagem 28, e o registro dela, na 45.

**Quando engana:** nem todo livro tem índice, e as primeiras imagens podem ter cadeado: pule para a terceira ou quarta. Testado em 28/12/2026, em um livro de nascimentos de 1922 a 1926 de Salvador do Sul, no Rio Grande do Sul (filme 004208938, item 5), com índice nas imagens 3 a 27: a busca por nome não trouxe um registro que o índice mostrou. Dica de [henriquedpl](https://github.com/henriquedpl), no [PR 74](https://github.com/jotage0410/genealogia-brasil/pull/74).

**Índice de paróquia feito à parte, de várias décadas?** Pode ser um livro próprio, como "Índice de batismos" de cinquenta ou sessenta anos, com duas páginas por imagem. As páginas da mesma letra podem vir embaralhadas, misturadas com as de outros volumes, e algumas faltam. Leia as duas páginas de cada imagem e anote o livro e a folha que cada uma cobre: assim você sabe o que faltou e não conclui que o nome não está. Testado em 28/12/2026, num índice de batismos de uma paróquia do interior de São Paulo.

### Folha que falta: procure a outra cópia
O mesmo livro pode ter sido filmado duas vezes, com números diferentes. A folha pulada ou com cadeado em uma cópia pode estar aberta na outra.

1. Anote o que falta: número do registro, folha e data dos vizinhos.
2. No **Catálogo**, veja os outros filmes do mesmo lugar, tipo e ano. O número de imagens pode ser outro: uma cópia mostra uma página por foto, a outra mostra duas.
3. Compare um registro que você já leu. Mesma letra e mesma folha? É o mesmo livro.
4. Calcule a posição pela data e abra a folha que faltava.

**Exemplo inventado:** o casamento de Bento Jatobá é o registro 36, e a foto pula do 35 para o 37. Na outra cópia, a folha está lá.

**Quando engana:** a outra cópia também pode ter pulado a folha. Funcionou em dois livros de casamento do Agreste de Pernambuco, em 26 e 27/12/2026; num deles, o fim do livro, fechado numa cópia, abria na outra. Dica de [Lucasilva999](https://github.com/Lucasilva999), no [PR 84](https://github.com/jotage0410/genealogia-brasil/pull/84).

### Livro com período longo que só tem as duas pontas
Um item de microfilme pode trazer no título um intervalo de vinte anos (por exemplo, `"1814 a 1835"`) com poucas dezenas de imagens porque encadernou juntos dois cadernos curtos das datas extremas, sem nenhuma folha dos anos do meio — enquanto os cadernos intermediários estão em outros itens do mesmo rolo.

1. Quando o intervalo de anos parecer grande demais para o total de imagens do item (como vinte anos de batismos de uma matriz em menos de cem imagens), abra uma folha do começo, duas do meio e uma do fim antes de confiar na cobertura.
2. Repare se, no meio do volume, a data salta de um caderno recente direto para outro muito mais antigo (por exemplo, de `1838` na página esquerda para `1815` na página direita).
3. Se houver salto, liste todos os itens do mesmo microfilme em `familysearch.org/pt/records/images/search-results?page=1&imageGroupNumbers=000000000` (trocando pelos nove algarismos do filme): os cadernos dos anos do meio costumam aparecer logo acima ou abaixo, como itens separados do mesmo rolo.

**Exemplo inventado:** na Vila do Ipê, um item do filme mostra *"Batismos jun. de 1814 — jan. de 1835"* com 92 imagens, parecendo cobrir o nascimento de Bento Jatobá em `1824`. Ao abrir o meio do livro, a Imagem 62 salta direto de maio de `1838` para fevereiro de `1815` (zero folhas entre `1816` e `1834`); listando o filme inteiro por `imageGroupNumbers=`, aparece outro item do mesmo rolo (*"mar. de 1820 — ago. de 1824"*, 93 imagens), que é onde realmente está o caderno de `1820` a `1824`.

**Quando engana:** em capelas rurais pequenas ou freguesias recém-criadas, oitenta ou noventa imagens podem cobrir vinte anos seguidos sem salto; quem decide é sempre conferir as datas nas folhas do meio do livro. Testado em 29/12/2026 num item paroquial do século 19 catalogado como `"1814 a 1835"` (92 imagens), onde todas as folhas abertas eram apenas de `1835–1838` e `1814–1815`, enquanto os cadernos de `1816–1821` e `1820–1824` estavam nos itens vizinhos do mesmo filme. Dica de [davimaciel1](https://github.com/davimaciel1), no [PR 214](https://github.com/jotage0410/genealogia-brasil/pull/214).

### Folhas lavadas por água ou ilegíveis: conferir o item vizinho que sobrepõe os mesmos meses
Quando um livro paroquial apresenta um bloco de páginas lavadas por umidade, rasgadas ou manchadas bem no ano procurado, os mesmos meses podem ter sobrado em tinta legível num item vizinho do mesmo rolo de microfilme (por exemplo, um caderno de desobrigas das capelas ou o livro imediatamente anterior, que só encerrou meses depois da abertura do livro novo).

1. Liste todos os itens do mesmo microfilme em `familysearch.org/pt/records/images/search-results?page=1&imageGroupNumbers=000000000` (trocando pelos nove algarismos do filme).
2. Compare a data final do item imediatamente anterior e a data inicial dos itens seguintes ou paralelos. O livro novo às vezes começa meses antes de o velho acabar.
3. Abra as páginas sobrepostas e **leia a imagem folha por folha, mesmo quando a aba de índice estiver vazia**: em páginas com tinta forte vazando do verso, a transcrição automática costuma deixar a folha com zero nomes indexados ou trocar letras do sobrenome, embora o manuscrito esteja legível a olho nu.

**Exemplo inventado:** na Vila do Ipê, o Livro 4 de Batismos (*"jun. de 1823 — fev. de 1837"*) tem todas as 28 páginas de dezembro de `1823` a março de `1825` lavadas por água, apagando `1824` inteiro. Listando o filme por `imageGroupNumbers=`, o item anterior (*"mar. de 1820 — ago. de 1824"*) sobrepõe quinze meses (`jun/1823` a `ago/1824`) em papel seco e tinta preta legível, e devolve oito dos doze meses que pareciam perdidos. Em algumas dessas páginas o índice automático está em branco.

**Quando engana:** a sobreposição pode cobrir só parte do trecho danificado (por exemplo, até agosto, deixando setembro a dezembro sem segunda via) ou reunir apenas cadernos de desobriga das capelas rurais sem repetir todos os batismos da sede. Se a pessoa não aparecer nos meses resgatados, anote no diário quais meses exatos continuam sem segunda via. Testado em 29/12/2026 num microfilme paroquial do século 19, resgatando oito meses seguidos de `1824` (19 aberturas legíveis, duas delas sem nenhum índice automático). Dica de [davimaciel1](https://github.com/davimaciel1), no [PR 225](https://github.com/jotage0410/genealogia-brasil/pull/225).

### Livro rotulado como "Casamentos paroquiais" que na verdade é um Livro de Termos de Fiança de Banhos
Em paróquias dos séculos 18 e 19, um volume catalogado no FamilySearch como *"Casamentos paroquiais"* (muitas vezes com apenas quinze a trinta folhas para quarenta anos e encadernado junto com um livro de batismos mais novo) pode não ser o livro regular de matrimônios da matriz, e sim o **Livro de Termos de Fiança de Banhos** da Vigairaria da Vara.

1. Abra as primeiras páginas da seção matrimonial e leia o cabeçalho: se cada assento começar por *"Termo de Fiança"* lavrado no *"Escriptório do Escrivão da Vigairaria da Vara"*, obrigando alguém a apresentar *"Banhos Corridos"* em dois ou três meses, trata-se de um livro de fianças de proclamas.
2. **Não conclua que um casal da terra deixou de casar ali só porque não aparece nesse caderno:** nele só entravam casamentos em que um dos noivos vinha de **outra freguesia** (ou precisava provar viuvez fora dali). Casais em que noivo e noiva já eram naturais e moradores da própria paróquia iam direto para o livro regular de casamentos — se esse livro se perdeu, procure na freguesia vizinha da família da noiva, no batismo do primeiro filho ou nas dispensas matrimoniais da diocese.
3. **Leia mesmo assim todos os termos até as assinaturas do rodapé:** ao contrário dos livros comuns copiados só pela letra do vigário, os termos de fiança guardam a **assinatura de próprio punho** dos fiadores e das testemunhas da terra, o sítio onde moravam e o nome exato da matriz externa de onde os proclamas precisavam vir.

**Exemplo inventado:** na Vila da Ipê-Serra, o catálogo mostra *"Batismos, Casamentos paroquiais jul. de 1780 — dez. de 1843 (100 imagens)"*. Abrindo o filme, as imagens `2` a `17` trazem apenas trinta e uma páginas de Termos de Fiança de Banhos (`1780–1823`) e as imagens `18` a `100` são batismos (`1841–1843`). O casamento de Bento Jatobá e Rita Curió, ambos nascidos na própria vila em `1800`, não aparece ali porque o livro regular de casamentos anteriores a `1844` se perdeu; mas na imagem `16` aparece a assinatura autógrafa do tio Inácio Jatobá como testemunha de um vizinho que pediu prazo para buscar banhos na vila vizinha.

**Quando engana:** um mesmo item do microfilme pode começar com folhas de Termos de Fiança de Banhos e trazer, mais adiante, um fragmento de assentos regulares de casamento encadernado junto. Nunca pare na terceira página: confira todas as folhas da parte matrimonial até onde muda o livro. Testado em 29/12/2026 num volume paroquial de 100 imagens (`1780–1843`), identificando que toda a seção pré-1844 (31 páginas) era um Livro de Termos de Fiança de Banhos e recuperando ali assinaturas autógrafas de `1810` e `1822` e rotas de proclamas com quatro freguesias vizinhas.

## Erro 429 não é "não achei"
Depois de muitas buscas automáticas no mesmo dia, o serviço pode responder **429**, com aviso de que o uso passou da licença do site. A busca não aconteceu: não anote como zero. Sessão vencida é outra coisa (401).

O que fazer: parar as consultas automáticas, anotar no diário como bloqueado e seguir em livros e arquivos que já estão com você. O que for urgente, a própria pessoa abre no navegador.

Exemplo inventado: você procura os filhos de Ana Jatobá e vem 429. Isso não diz nada sobre Ana.

Vimos uma vez, em 28/12/2026, depois de algumas dezenas de buscas. Dica de [virgiliojr94](https://github.com/virgiliojr94), no [PR 190](https://github.com/jotage0410/genealogia-brasil/pull/190).

**Quanto esperar.** O site não diz o limite nem o prazo. O que anotamos, de 24 a 26/12/2026:

| O que foi feito | O que veio |
|---|---|
| Dez buscas de texto completo seguidas, com 2 a 3 segundos entre elas | 429 na décima primeira |
| Volta 31 minutos depois, com 6 segundos entre as buscas | 429 de novo, na terceira |
| Outra noite, com 6 segundos entre as buscas | 429 em dez minutos. Esperar 4 minutos não bastou, nem 38 |
| 583 páginas numa noite, uma por vez, com uns 10 segundos entre elas | nenhum 429 |

1. Não recarregue na hora. Num dos avisos o próprio site escreveu "Do not keep reloading right now".
2. Volte depois de 30 minutos, com **uma** tentativa. Falhou? Depois de 1 hora, e depois de 2. Falhou nas três, fica para o dia seguinte.
3. Enquanto espera, leia um livro que você já achou. Com a busca de texto parada, os livros continuaram abrindo em **Imagens**.
4. Ao voltar, uma página por vez, com uns 10 segundos entre elas.

Exemplo inventado: às 14h40 a busca por Bento Jatobá deu 429. Você anota "429" no diário e folheia o livro de batismos da Vila do Ipê. Às 15h20 refaz a busca, uma vez só.

*Engana:* a conta é de poucas noites e de uma família só, então serve de ritmo, não de regra. E folhear depressa dá **outro** bloqueio, com pedido de verificação: vimos um na imagem 116 de um livro. Esse, só a pessoa resolve. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 302](https://github.com/jotage0410/genealogia-brasil/pull/302).

## Porta fechada
**Antes de desistir, pule da Imagem 1 para a Imagem 2.** Em muitos livros paroquiais abertos por **Imagens**, a Imagem 1 é só a placa preta de identificação do microfilme e mostra "Imagem com restrição" (e, com `?view=fullText`, não abre o painel **Transcrição** ali), enquanto da Imagem 2 até o fim todas as folhas manuscritas abrem grátis em casa, com transcrição (testado em dois volumes do século 19 em 28/12/2026). Se a Imagem 2 e uma folha do meio também mostrarem cadeado, aí o livro está mesmo fechado. Dica de [davimaciel1](https://github.com/davimaciel1), no [PR 187](https://github.com/jotage0410/genealogia-brasil/pull/187).

Imagem realmente fechada ou com aviso de acesso limitado se vê num [centro FamilySearch](https://www.familysearch.org/pt/centers/locator), de graça. Anote filme, item e número da imagem, junte várias e ligue antes de ir. Não tente adivinhar o texto testando palavras na busca.

**Achar o centro mais perto.** A [lista de centros do Brasil](https://locations.familysearch.org/en/br) está em inglês. Abra o estado e depois a cidade: vem o endereço e, às vezes, o telefone. Use a lista, e não a busca por texto: em 28/12/2026 a busca deu zero numa cidade que tem cinco centros na lista. Antes de ir, ligue e pergunte o horário e se aquele filme abre ali, porque nem todo centro abre todo filme. Testamos a lista, não a visita. Dica de [rckmath](https://github.com/rckmath). O endereço veio deste [apanhado de Dan Munz](https://gist.github.com/danmunz/85b7725536aed8730d5b7f25018d78c2), que cita anihakutin/genealogy-research-skill.

O índice aberto da mesma página pode ser usado, marcado como "só índice".

### Livro de óbitos fechado: tente o cartório de notas
Serve quando o óbito está num livro com cadeado e você quer saber quando a pessoa morreu e quem eram os parentes. O herdeiro que tinha bens longe passava **procuração** no cartório da cidade, e ela costuma dizer o parentesco.

1. Na busca de texto completo, ponha o sobrenome raro e uma palavra de escritura, uma por vez: `+Jatobá +procuração`, `+Jatobá +escriptura`, `+Jatobá +herança`.
2. Não pule um resultado pelo título. O site chama de "Enslavement Records" livros de notas inteiros, com procurações e vendas de casa de gente livre.
3. Leia o trecho que aparece embaixo do título. Procure "successão de seu tio", "finado", "herdeiro".
4. Abra a imagem e leia a folha toda: data, parentesco e quem é o procurador.
5. Junte as datas: o último papel assinado pela pessoa e o primeiro que fala da herança dela. A morte está entre os dois, se for a mesma pessoa. Confira por outro dado, como o ofício, a rua ou a mulher.

Exemplo inventado: em 1871 Bento Jatobá aluga uma casa. Em 1874 o sobrinho nomeia procurador "para a successão de seu tio Bento Jatobá". O papel prova o parentesco. A rua é a mesma nos dois? Então Bento morreu entre 1871 e 1874.

Testado em 28/12/2026 num livro de notas de Camaquã, no Rio Grande do Sul, de 1875 a 1878: os livros de óbito da igreja estavam fechados e a procuração do herdeiro estava aberta.

Engana quando tio e sobrinho têm o mesmo nome: veja qual dos dois está presente no cartório. Dá só o intervalo da morte, não o dia. A busca às vezes responde "Try Your Search Again": isso é erro do site, não é zero. Dica de [henriquedpl](https://github.com/henriquedpl), no [PR 146](https://github.com/jotage0410/genealogia-brasil/pull/146).

### Folha fechada no meio: pule e continue
Em alguns livros, umas folhas soltas mostram "Image Restricted" e as outras abrem. Serve para não parar a leitura cedo, nem dar o livro como lido.

1. Volte para a última imagem que abriu. Na folha fechada, a seta e a caixa do número somem.
2. Na caixa, escreva o número da imagem **seguinte** à fechada e tecle Enter.
3. Compare o número do registro antes e depois: a diferença diz quantos ficaram escondidos. Anote no diário.

Exemplo inventado: Bento Jatobá procura um óbito de 1925. A imagem 50 está fechada, a 49 termina no registro 100 e a 51 começa no 102. Só falta ver o 101.

*Engana:* a seguinte também não abre? Pode ser o livro inteiro. Isto não abre a folha fechada: ela só se vê num centro do FamilySearch, se lá abrir. Testado em 29/12/2026, num livro de óbitos do Rio com 203 imagens: quatro estavam fechadas, e as outras abriram. Dica de [ju-bi0207](https://github.com/ju-bi0207), na issue [367](https://github.com/jotage0410/genealogia-brasil/issues/367).

### Livro que parece aberto
Um livro pode abrir só em parte, e a busca não avisa. O zero dele vale só para a parte aberta.
1. Procure o lugar no **Catálogo**, e não só em Imagens. O Catálogo mostra também livros fechados, mas nem sempre põe o cadeado.
2. Abra o livro e compare dois números: quantas imagens a lista oferece e quantas o visor diz que o filme tem.
3. São diferentes? Abra a última imagem livre e anote em que ano ela para.
4. Escreva na busca o que ficou de fora: "aberto só até 1950".

Exemplo: a lista oferece 90 imagens e o visor diz 360. A parte livre acaba em 1950. O casamento de Rita Curió, de 1955, pode estar no resto.

Engana porque um filme pode juntar vários livros: a diferença nem sempre é cadeado. Abra uma imagem de fora da lista para ver o aviso.

**A lista diz que o livro tem uma imagem só?** Não descarte. Abra e veja o total ao lado de "Imagem", no visor. Confira se o número do grupo e as datas são os mesmos e guarde a referência: mesmo com cadeado, o livro pode abrir num [centro FamilySearch](#porta-fechada). Exemplo inventado: a lista mostra uma imagem no livro do casamento de Bento Jatobá e Rita Curió, e o visor mostra 400. Visto em 29/12/2026, num grupo de casamentos de Pernambuco: uma imagem na lista, "Imagem 1 de 602" no visor e cadeados na grade. O total não diz quantas estão liberadas. Dica de [mellki1](https://github.com/mellki1), na issue [222](https://github.com/jotage0410/genealogia-brasil/issues/222).
