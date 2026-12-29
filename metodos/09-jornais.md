# Jornais, diários oficiais e almanaques

## Hemeroteca Digital Brasileira
[memoria.bn.gov.br/hdb](https://memoria.bn.gov.br/hdb/periodico.aspx), da Biblioteca Nacional. Grátis. Em 14/12/2026 a Biblioteca avisava que o acervo voltou ao ar e ainda está sendo completado aos poucos: zero hoje pode virar achado no mês que vem.

**Começo certo:** a [busca por local](https://memoria.bn.gov.br/hdb/uf.aspx). Se abrir na aba "Periódico", clique em "Local". Escolha o estado, todos os períodos, todos os jornais, e a frase entre aspas. Volta a contagem por jornal, sem pedir código. "Lista de ocorrências" dá ano e edição: já é uma linha do tempo.

**Repita a mesma varredura trocando uma palavra no endereço.** A busca por local é um widget em JavaScript: para cada nome é preciso reabrir a aba, rolar a lista de siglas, clicar no estado, esperar o combo de período e só então digitar. Varrer dez nomes assim leva muitos minutos e quebra no meio. Depois da primeira busca, a página de resultados fica num endereço assim:

```
memoria.bn.gov.br/DocReader/docmulti.aspx?bib=%5Bcache%5Dhem06_NNNNNNNNNN.DocLstX&pesq=%22frase%22
```

O `bib=[cache]...DocLstX` é **o conjunto de jornais que você montou**, não a frase buscada. Então, para procurar o nome seguinte no mesmo acervo inteiro, troque só o que vem depois de `pesq=`, com as aspas escritas como `%22`. Nada de widget. O cache vale enquanto a sessão durar; se der erro, refaça a busca uma vez pelo formulário e pegue o `bib` novo. A lista vem ordenada pela contagem, da maior para a menor, 50 por página: se as 50 primeiras linhas estiverem todas em zero, o total é zero.

**Meça a cobertura antes de acreditar num zero.** No mesmo acervo, procure o nome do **município** onde a pessoa viveu. Centenas ou milhares de ocorrências querem dizer que o acervo cobre a região, e aí o zero do nome é um zero de verdade. Pouco ou nada quer dizer que o zero não significa coisa alguma.

**Teste a grafia de época do nome da pessoa, não só a do lugar.** Jornal do século XIX e começo do XX escrevia Ignacio, Jeronymo, Anna, Luiz, Thereza. A troca muda o resultado de verdade: numa varredura de 29/12/2026, um nome de batismo com *I* voltou 2 ocorrências, e o mesmo nome com *Ig*, no mesmo acervo e na mesma hora, voltou 7.

**Cortar o sobrenome alarga, e às vezes é a diferença entre zero e achado.** Na mesma varredura, um nome completo de quatro palavras deu zero, e as duas primeiras palavras dele deram cinco ocorrências em cinco jornais. Vale sempre que o primeiro nome for raro. Em compensação traz homônimo: confira a cidade do jornal antes de comemorar, porque uma folha do outro lado do estado quase sempre é outra pessoa.

**Exemplo inventado:** procurando a família Jatobá no distrito de Curió, a busca por local devolve "Bento Jatobá" = 0 em todos os jornais do estado. Antes de desistir, procure "Curió": se o distrito voltar 1.800 ocorrências no diário oficial, ele saía no jornal com frequência e o Bento, lavrador, é que nunca saiu. Conclusão firme, em vez de palpite. Depois tente "Bento Jatobá" cortado para "Bento", e a grafia de época do nome dele.

**O que foi testado** (29/12/2026, sem login): a busca por local de um estado somou 989 jornais e 362.794 páginas. Seis nomes varridos trocando só o `pesq=` no endereço; o teste de cobertura com o nome do município voltou 2.018 ocorrências só no diário oficial do estado. **Quando engana:** a contagem é grátis, mas abrir a página cai no código de verificação — levante todas as contagens de uma sentada e deixe a leitura para quem pode digitar o código. Dica de [araujogbs](https://github.com/araujogbs).

**O código de verificação** aparece ao abrir a página e volta depois de umas 15 ou 20. Quem digita é a pessoa.
- Abra uma aba por jornal, a pessoa digita todos de uma vez, e só depois comece a ler.
- Passe as páginas pela seta. Abrir pelo endereço pede código na hora.
- Na mesma aba dá para trocar a palavra da busca sem novo código.
- Guarde a captura de cada página difícil.

O endereço já abre com a busca: `memoria.bn.gov.br/DocReader/docreader.aspx?bib=CODIGO&pesq=FRASE`.

**Leitura:** passe o mouse em cima da página e aparece a barra de ampliar. Use "ajustar à largura": a letra fica legível e a marca verde fica no lugar certo. "100%" às vezes centra no lugar errado.

### Confira se faltam edições no período
Um jornal digitalizado na Hemeroteca pode ter buracos de semanas inteiras. Se a busca der zero para uma data certa, como a semana de uma morte, verifique os números de edição no visualizador antes de descartar o jornal.

1. Abra o jornal na década desejada e navegue até a edição mais próxima da data procurada.
2. Olhe o número da edição no alto da primeira página e avance uma edição por vez.
3. Um salto na numeração indica que os exemplares daquele intervalo não estão no acervo digitalizado.

**Exemplo inventado:** Bento Jatobá morreu em 10 de maio de 1932, e a busca por "Jatobá" naquele ano dá zero. Nas imagens de maio, a edição 210, do dia 4, pula para a 225, do dia 22. A semana do enterro falta no acervo.

**O que testamos:** em dezembro de 2026, ao conferir *A Tarde* de 1945 (`bib=870986`), encontramos lacunas entre as edições 11.457 e 11.472 (05/03 a 23/03/1945), além dos blocos 11.598 a 11.604 e 11.606 a 11.611.

**Quando engana:** nem todo buraco na Hemeroteca significa que o jornal se perdeu para sempre; o exemplar físico ou o microfilme pode existir na biblioteca pública do estado. Dica de [rafaelss95](https://github.com/rafaelss95), no [PR 138](https://github.com/jotage0410/genealogia-brasil/pull/138).

## Buscar em jornal
- Uma palavra só, o sobrenome mais raro.
- A grafia muda: "de Almeida" sai como "d'Almeida".
- A busca com aspas junta frases vizinhas: "Fulano Silva. Rocha disse" conta como "Silva Rocha". Abra a página.
- Nome partido em duas linhas some da busca. Zero não é ausência.
- Sobrenome que é palavra comum traz anúncio de loja.
- Descobriu a profissão? Mude a busca. O jornal da categoria noticia luto e casamento dos colegas.

## Homônimo de outro lugar: conte antes de abrir
Serve quando a frase aparece num jornal ou almanaque que cobre o país todo e você não sabe se é a sua gente ou um homônimo de longe. O número de ocorrências aparece no alto da tela antes de pedir o código. Dá para saber de onde é a ocorrência sem abrir nenhuma página.

1. Abra o título com a frase entre aspas no endereço: `memoria.bn.gov.br/DocReader/docreader.aspx?bib=CODIGO&pesq="Simão Jatobá"`. No alto aparece "Ocorrências 1/12": são 12 páginas.
2. No mesmo endereço, ponha uma palavra solta depois das aspas: `pesq="Simão Jatobá" Pernambuco`. Agora só contam as páginas que têm a frase **e** a palavra.
3. Repita com outras palavras: cada estado possível, a cidade, o que a família plantava ou vendia. Anote o número de cada uma.
4. Compare. Quase tudo com um estado e zero com o seu? O homônimo é de lá.

Exemplo inventado: "Simão Jatobá" dá 12 páginas num almanaque nacional. Com `Pernambuco`, 10. Com `Minas`, zero. Com o nome da cidade da família, zero. Esse Simão é de Pernambuco.

Testado em 27/12/2026 no Almanak Laemmert: uma frase com 12 ocorrências caiu para 10 com o nome de um estado, para 2 com o nome de um produto, e para zero com o outro estado e com a cidade procurada. Repetimos no mesmo dia com um nome comum: de 625 para 31, só com o nome de um estado.

Engana quando a página não repete o nome do lugar: a lista de uma cidade pode continuar da página anterior. Zero com uma palavra só não descarta. Teste duas ou três, e a grafia antiga do lugar. Deu ocorrência com o seu lugar? Aí vale abrir e ler.

### O zero da contagem: espere, e use dois controles

Enquanto o site soma, a tabela das décadas aparece com **0** em todas as linhas, igual a um resultado vazio de verdade. Quem anota nessa hora guarda um zero que não existe.

1. Espere a tela **parar de mudar**: leia a tabela, conte uns segundos, leia de novo. Só vale quando duas leituras seguidas derem o mesmo número.
2. Faça um **controle positivo**: uma palavra que com certeza está naquele jornal, como o nome da cidade onde ele era impresso. Veio número alto? A soma está funcionando.
3. Faça um **controle negativo**: uma frase inventada, como `"Zzqx Jatobazeiro"`. Tem que dar zero. Deu número? Você está lendo outra coisa na tela.
4. Só então anote o seu resultado, com a data.

**Exemplo inventado:** `"Jatobá Curió" Serra Azul` mostra 0 em todas as décadas, e a pesquisa conclui que a família nunca aparece ligada a Serra Azul. Refeita com calma, a mesma busca devolve 130 páginas. A conclusão era o contrário do que o acervo diz.

**O que testamos:** em 29/12/2026, no *Diario de Pernambuco*, uma busca de sobrenome mais município foi anotada como zero e, refeita com os dois controles, devolveu 130 páginas. Uma frase inventada deu zero em todos os 17 acervos do jornal, como se espera. Dica de [gabrielfirminus-cmd](https://github.com/gabrielfirminus-cmd), no [PR 294](https://github.com/jotage0410/genealogia-brasil/pull/294).

**Quando engana:** o zero de verdade também existe. Alguns títulos mostram a frase "Sem ocorrências", e outros deixam só a tabela zerada, que é exatamente o que aparece enquanto carrega. Com a tabela zerada e sem a frase, quem separa uma coisa da outra é o controle negativo.

### A página também existe em PDF, por endereço

Cada página digitalizada tem um PDF em `hemeroteca-pdf.bn.gov.br/CODIGO/perCODIGO_ANO_EDICAO.pdf`, com o texto lido por máquina dentro. Buscadores indexam esses arquivos, então procurar a frase com `site:hemeroteca-pdf.bn.gov.br` às vezes mostra o trecho do texto automático e leva direto à edição.

**Exemplo inventado:** `"Jatobá Curió" site:hemeroteca-pdf.bn.gov.br` devolve `hemeroteca-pdf.bn.gov.br/128066/per128066_1901_00252.pdf`, e no resumo aparece uma linha de processo com o nome. É a edição 252 de 1901.

**O que testamos:** em 23 e 29/12/2026, a busca por buscador devolveu endereços nesse formato, com trecho de texto automático citando um sobrenome e um município na mesma página. **Baixar o PDF não funcionou**: as tentativas caíram antes de o arquivo chegar, e não sabemos se a causa é o servidor ou a rede de quem tentou. Abrir no navegador, não testamos.

**Quando engana:** o resumo do buscador junta linhas distantes da mesma página, então o nome e o lugar podem não ter relação nenhuma; e o índice do buscador cobre só parte do acervo. Dica de [gabrielfirminus-cmd](https://github.com/gabrielfirminus-cmd), no [PR 294](https://github.com/jotage0410/genealogia-brasil/pull/294).

## Opcional: pela rua ou pelo trabalho
Gasta muito. Só use quando a busca pelo nome falhou **e** você já sabe, por um papel, a rua com número, a loja ou a fábrica. Com "lavrador" e nome de cidade não adianta.

**Antes, esgote o nome.** Procure só os dois sobrenomes, entre aspas: `"Jatobá Curió"`. Sem o primeiro nome aparece mais, e também aparece outra gente: confira a época.

Depois procure `"rua do Ipê, 23"` ou a firma. Firma também sai errada: tente `"Sabiá & Filhos"` e `"Sabia & Filhos"`. O filtro de local é o estado, não a cidade. O de tempo é a década, como 1940 a 1949. Escolha os dois **antes** de contar. Passou de umas 50 ocorrências na década? Junte a cidade à frase ou desista.

Espere a contagem terminar. Enquanto carrega, a tela mostra 0 em tudo, e isso não é zero.

Achou? Confirme com um segundo dado, porque a casa e a firma tinham mais gente.

## Onde está a gente comum
- **Agradecimentos, missas e convites de enterro** rendem mais que notícia: data da morte, apelido, nome de casada.
- **Páginas 2 e 3**: editais, jurados, eleitores, dívidas, anúncios.
- **Despachos do governo**: professor pedindo carteira, pensão, pagamento.
- **Imposto sobre casas** é lista de vizinhos. Olhe os nomes de cima e de baixo.
- **Aniversários**: compare o dia com o do batismo.
- **Assinantes** de jornal literário.

## Nota de falecimento, missa e agradecimento
Quando o convite ou o agradecimento traz a lista de quem assina, ele pode dar marido ou mulher, filhos, genros, irmãos e sobrinhos de uma vez. Serve para descobrir parentes e, por eles, chegar aos pais de [quem travou](22-pessoa-travou-lados.md).

1. Comece pela data da morte. Sem data, use o intervalo em que a pessoa some dos papéis.
2. Leia os dias seguintes e também os de cerca de um mês e de um ano depois: há missa de sétimo dia, de trigésimo e de aniversário.
3. Busque o sobrenome, o seu e o dos genros. Junte `missa`, `setimo dia`, `convidam`, `agradecem` ou `fallecimento`, na grafia da época.
4. Anote cada nome com o grau **como está escrito**. "Filhos, genros e netos" sem nomes não prova ninguém.
5. Anote jornal, data e página.

Exemplo inventado: o convite para a missa de Bento Jatobá é assinado pela viúva Rita, pelo genro Simão Curió e pela irmã Ana. Simão é o marido de uma filha que ninguém conhecia: o próximo passo é o casamento dele.

*Engana* porque a ordem dos nomes não diz o parentesco, nota paga sai mais para quem tinha dinheiro, e quem estava brigado ou longe pode faltar. Recente, a lista traz gente viva: essa não se guarda nem se pesquisa.

**Não testei** o passo a passo inteiro. O que já foi usado neste guia é que agradecimentos, missas e convites rendem mais que notícia. Dica de [virgiliojr94](https://github.com/virgiliojr94), no [PR 112](https://github.com/jotage0410/genealogia-brasil/pull/112).

## Lista de votantes: a idade e o pai, nos anos 1870
Serve para achar o pai de um homem adulto e para ver se havia outro com o mesmo nome na paróquia. A [lei de 20 de outubro de 1875](https://www2.camara.leg.br/legin/fed/decret/1824-1899/decreto-2675-20-outubro-1875-549763-publicacaooriginal-65281-pl.html) mandava pôr na lista idade, estado civil, profissão, se sabia ler, **filiação**, domicílio e renda, e publicar no jornal, se houvesse no município.

1. Descubra a paróquia da família naquele ano. Ela pode ter mudado de nome.
2. Na Hemeroteca, abra a busca por local, escolha o estado e a década de 1870 e procure `"qualificados votantes"`. Tente também `"lista geral"` e o nome da paróquia, na grafia da época: `parochia`.
3. A lista vem por quarteirão, um pedaço da paróquia, em ordem do primeiro nome. A ordem recomeça em cada um: olhe todos.
4. Leia **até o fim**. "Continúa" quer dizer que o resto está em outra edição.
5. Anote todos os de nome igual ou parecido, com idade, estado civil e pai. Calcule o ano de nascimento e compare com o batismo.

Exemplo inventado: a lista de 1878 diz "Bento Jatobá, 41 annos, casado, lavrador, não sabe ler, filho de Simão Jatobá". Há um batismo de Bento, filho de Simão, em 1836, e nenhum outro Bento Jatobá na lista. O pai do votante está escrito. Que ele é o marido de Rita Curió, a lista não diz: fica como **provável** até vir outro papel.

*Engana* porque falta muita gente. Mulher não entra. Pela [lei de 1846](https://www2.camara.leg.br/legin/fed/leimp/1824-1899/lei-387-19-agosto-1846-555122-publicacaooriginal-83186-pl.html), ficavam fora os menores de 25 anos (menos os casados maiores de 21 e alguns outros), o filho que morava com o pai, o criado e quem não tinha a renda mínima. O homônimo pode estar na paróquia vizinha. Testado em 28/12/2026: uma lista em duas edições seguidas, com mais de 400 nomes lidos um a um, e a idade e o pai bateram com um batismo. Chegamos ao jornal por uma transcrição já pronta. Em 29/12/2026 a busca do passo 2 foi testada **só até a contagem**, no *Diario de Pernambuco*, com um município do Agreste: `"qualificados votantes"` e o nome do município deram 93 páginas, 51 delas nos anos 1860, e `"lista geral"` com `votantes` e o município, 47. Nenhuma página foi aberta, e as palavras podem estar em notícias diferentes da mesma folha. Mas as décadas já dizem por onde começar. A contagem é de [gabrielfirminus-cmd](https://github.com/gabrielfirminus-cmd), no [PR 295](https://github.com/jotage0410/genealogia-brasil/pull/295). Dica de [felipewilliam2](https://github.com/felipewilliam2), na issue [167](https://github.com/jotage0410/genealogia-brasil/issues/167).

## Data da morte pelo jornal
- **"Faleceu ontem"** conta a partir da carta ou da notícia, não do jornal. Suba a coluna até achar a data da carta: o jornal pode ser de semanas depois.
- **Alguém com cargo público some dos óbitos da cidade?** Pode ter morrido fora. Procure nos jornais da capital do país, inclusive nas cartas do estrangeiro. Quem tirava licença de saúde muitas vezes ia para a Europa, e o óbito de lá pode trazer o nome dos pais.

O jornal da cidade é pequeno? Leia tudo. A busca achou duas menções, a leitura a olho achou a terceira na mesma página.

O jornal sumiu? Os vizinhos falam dele. Procure o título e a pessoa nos jornais grandes e nos anais da assembleia do mesmo ano. O nome do jornal nem sempre traz o da cidade: ache a lista no catálogo de microfilmes do arquivo do estado.

## O jornal da cidade na internet
Serve para achar homenagem, nota de falecimento, nome de rua e história de família em cidade pequena, que o buscador comum não mostra. Cobre só os anos em que o jornal tinha site.
1. Muito jornal pequeno usa WordPress. Abra `https://SITE-DO-JORNAL/wp-json/wp/v2/posts?search=SOBRENOME&per_page=50`. Veio uma lista de textos? Funciona.
2. Busque cada grafia do sobrenome. Depois junte "homenagem", "falecimento", "rua" ou "pioneiro".
3. Não veio lista? Use a busca do próprio site: `https://SITE-DO-JORNAL/?s=SOBRENOME`.
4. Guarde o endereço da notícia e a frase exata.

Exemplo inventado: "Jatobá homenagem" traz a notícia da praça Bento Jatobá, com o ano em que ele chegou à cidade.

Engana porque matéria de jornal erra data e parentesco: é pista. Notícia recente fala de gente viva: não anote nem pesquise. Testado em 28/12/2026, no site de um jornal do interior de São Paulo: veio o texto inteiro das notícias. Horas depois o mesmo site passou a recusar programa. Se acontecer com você, abra no navegador e vá devagar. Dica de [pedronalis](https://github.com/pedronalis), no [PR 174](https://github.com/jotage0410/genealogia-brasil/pull/174).

## Jornal da diocese: que paróquia atendia o povoado
Serve quando você sabe o povoado, mas não sabe em que igreja pedir o batismo ou o casamento. Ajuda ainda mais se o povoado mudou de nome ou não existe mais.
1. Descubra a diocese da cidade na época. Ela pode ter mudado.
2. Procure o jornal dela na biblioteca da universidade, no arquivo do estado e na Hemeroteca.
3. Busque o nome do **povoado**, não o da pessoa. Teste a grafia antiga.
4. Anote a paróquia, o padre e o ano. Confira na imagem da página.
5. Peça o registro a essa paróquia. O livro costuma ficar na sede, não na capela.

Exemplo: o povoado do Ipê não existe mais. O jornal de 1964 põe o Ipê na lista da paróquia do Cedro. O batismo de Bento Jatobá se pede no Cedro.

Engana porque o limite da paróquia muda com o tempo: use uma edição perto da data. E gente pobre raramente aparece pelo nome: zero aqui não diz nada sobre a pessoa. Um acervo para começar é [Jornais de Sergipe](https://jornaisdesergipe.ufs.br).

## Diário oficial e da justiça
Alguns tribunais e estados têm o acervo com busca por palavra. Procure:
- edital de casamento, pelo nome do **pai** seguido de "e de": aparecem os irmãos que a família esqueceu;
- nomeação, férias, salário-família (diz esposa e filhos), aposentadoria;
- alistamento eleitoral dos anos 1930 em diante;
- inventário e arrolamento;
- recurso trabalhista, com o nome do empregado e da empresa;
- homenagem de centenário: conte 100 anos do nascimento.

Boletim Eleitoral, 1946 a 1952: lista de eleitores excluídos por morte, com a data.

Edital recente cita gente viva. Guarde só a parte dos pais.

## Processo antigo pelo número
O número velho vira o novo (`NNNNNNN-DD.AAAA.J.TR.OOOO`) e o dígito se calcula:

```bash
python3 ferramentas/processo.py 0003741 2019 2 00 0000
```

A consulta do tribunal mostra partes, datas e se os autos foram eliminados. Veja isso antes de pedir vista.

## Jornais paulistas de assinatura: o que a busca grátis já diz
*O Estado de S. Paulo* e a *Folha* não estão na Hemeroteca. Os dois têm acervo próprio, com busca por palavra lida por máquina. Abrir a página costuma pedir assinatura, mas o resultado da busca já ajuda.

**[Acervo Estadão](https://acervo.estadao.com.br)**, de 1875 até hoje. Serve para a coluna "Falecimentos" (nome, idade, pais, cônjuge, filhos casados com o nome dos genros, cemitério), missas de 7º dia, listas de reservistas, notícias do Fórum e anúncios.
1. Busque o nome entre aspas, ou o sobrenome raro. O resultado mostra a data e a página, e um gráfico por década diz quantas vezes o nome aparece.
2. Os resultados vêm 10 por vez. Se a troca de página ou de busca travar, recarregue a página.
3. Ao abrir a página, a palavra fica marcada em vermelho.
4. A página inteira passada de uma vez na leitura automática sai quase vazia. Recorte a imagem em faixas e leia cada uma.

**[Acervo Folha](https://acervo.folha.com.br)**, a *Folha de S.Paulo* e as *Folhas da Manhã* e *da Noite*, de 1921 em diante.
1. Use o campo "Exatamente esta frase", um nome por vez. Dá para limitar o período.
2. Sem abrir, a lista mostra a data e o número da edição. Cada resultado tem um código de página no link (o parâmetro `anchor`).
3. Dois nomes buscados em separado deram o mesmo código? Estão na mesma página: bom sinal de nota de falecimento ou de missa da família.
4. Para ler, vá a uma biblioteca com acesso ou peça a um assinante.

**Exemplo inventado:** "João Jatobá" aparece em três edições logo depois da morte dele. "Maria Imbuia" aparece uma vez só, com o mesmo código de página da segunda. No Estadão, a coluna diz "JOÃO JATOBÁ. Faleceu ontem, aos 80 anos, filho de... casado com d. Maria Imbuia Jatobá. Deixa os filhos...".

**Quando engana:**
- Depois de algumas buscas, aparece o aviso de assinatura. Pare aí, sem contornar.
- A busca é por frase exata: nome cortado ou mal lido não aparece. Anúncio de missa em letra enfeitada quase nunca entra na leitura: zero não prova nada.
- Mesma página não é mesma nota.
- No Estadão, os resultados de 1940 a 1945 vêm marcados "período de intervenção". A coluna de falecimentos de fim dos anos 1970 pode dizer só "deixa filhos, genros, noras", sem os nomes.

Usado em 28/12/2026, nos dois acervos, com sobrenomes raros. Dica de [helommr](https://github.com/helommr), no [PR 165](https://github.com/jotage0410/genealogia-brasil/pull/165).

## Almanaques e relatórios
- **Almanaque**: profissão, rua, patente, irmandade. Procure a lista de sinais nas primeiras páginas: pode ser medalha ou título.
- **Relatório de presidente de província**: mapas de professores, com freguesia, nomeação e número de alunos. Muitos no [Internet Archive](https://archive.org).
- **Anais da Câmara e das assembleias**: discurso de deputado às vezes transcreve a ficha inteira de um militar. Achou o nome? Folheie as páginas seguintes: a história pode estar seis páginas depois.

Texto de adversário é bom para data, cargo e lugar. Não serve para dizer quem tinha razão.
