# Toponímia histórica e desmembramentos

Uma das causas mais comuns de zero falso no Brasil é procurar um registro de 1905 pelo nome do município que existe hoje. Um povoado pode ter mudado de nome duas vezes, pertencido a três municípios diferentes e mudado de comarca e de diocese ao longo de um século.

Antes de concluir que o livro sumiu, monte a **árvore do lugar**.

## Por que o registro está em outra cidade

- **Município novo:** o distrito onde a família morava só se emancipou depois do evento. O registro civil ficou no cartório do município-mãe (ou num cartório distrital que só abriu anos depois).
- **Cartório dividido:** quando um cartório era partido em dois, os livros já feitos **ficavam no antigo**. Era a regra em 1928 ([Decreto 18.542](https://www.planalto.gov.br/ccivil_03/decreto/1910-1929/d18542.htm), art. 36) e continua sendo ([Lei 6.015, de 1973](https://www.planalto.gov.br/ccivil_03/leis/l6015compilada.htm), art. 27, parágrafo único). Por isso, compare duas datas: a do registro e a da abertura do cartório do distrito, que a [ficha do CNJ](https://justicaaberta.cnj.jus.br/produtividade-e-localizacao-de-serventias-extrajudiciais) mostra como "Data da criação". O registro é mais velho? Peça ao cartório de onde o distrito saiu. Exemplo inventado: Rita Curió nasceu em 1908 em Cedro, e o cartório de Cedro abriu em 1921. O livro está em Vila do Ipê, a sede. *Engana* a data do CNJ: ela é a do cartório que está ali hoje, e os livros de um cartório que fechou mudam de lugar por outro caminho. Leis lidas em 29/12/2026. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 315](https://github.com/jotage0410/genealogia-brasil/pull/315).
- **Comarca diferente:** inventários, testamentos e processos judiciais ficam na sede da comarca da época, que muitas vezes atendia vários municípios vizinhos.
- **Freguesia e diocese da época:** a paróquia antiga cobria dezenas de quilômetros, e os livros podem ter ido para a cúria da diocese a que a paróquia pertencia naquele ano, não a diocese atual.
- **Mudança de nome:** vilas e cidades mudaram de nome na passagem do Império para a República e na reforma toponímica de 1943 ([Decreto-Lei 5.901/1943](https://www2.camara.leg.br/legin/fed/declei/1940-1949/decreto-lei-5901-21-outubro-1943-415891-publicacaooriginal-1-pe.html), que mandou acabar com nomes repetidos no país).
- **Mudança de estado ou território:** o Paraná foi parte de São Paulo até 1853; o Tocantins era Goiás até 1988; Mato Grosso do Sul era Mato Grosso até 1977; Alagoas era Pernambuco até 1817; o Triângulo Mineiro era Goiás até 1816; e entre 1943 e 1946 existiram os territórios federais do Iguaçu e de Ponta Porã.

## O atalho: um comando

```bash
python3 ferramentas/lugar.py "Votorantim, SP" --ano 1930
```

Ele diz de que município o lugar era naquele ano, subindo de mãe em mãe (Votorantim era distrito de Sorocaba), que nome se usava e onde procurar o cartório, a igreja e o inventário. Sem o ano, conta a história inteira e lista as cidades que saíram dali. Aceita nome antigo (`"Villa Platina, MG"`, que hoje é Ituiutaba) e vila (`"Sarandira, MG"`).

- **De onde vem:** de duas fontes do IBGE. A [tabela de quem saiu de quem](https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/evolucao_da_divisao_territorial_do_brasil/evolucao_da_divisao_territorial_do_brasil_1872_2010/municipios_genealogia_e_alteracao_de_nome_e_grafia.pdf), de 1872 a 2010, está guardada em `ferramentas/lugares/` e funciona sem internet. O texto da formação administrativa, com os distritos e o dia de cada lei, vem do site. Para o IBGE vai só o código do município, nenhum nome da família.
- **Quando engana:** povoado, fazenda e nome antigo de *distrito* não estão na tabela. Comarca e diocese ele não sabe: faça os passos 2 e 3 abaixo. Quando as duas fontes não combinam, ele avisa: procure dos dois jeitos.
- **Testado em 29/12/2026**, com 78 municípios sorteados, três por estado, que não serviram para ajustar o script. O que ele leu no texto bateu com a tabela dos censos em 899 de 920 comparações (97,7%). Em 7 municípios o texto não tinha data que desse para ler, e a resposta veio só da tabela.

## Passo a passo para montar a árvore do lugar

1. **Formação administrativa (IBGE).** Abra o portal [IBGE Cidades](https://cidades.ibge.gov.br) ou a [Biblioteca do IBGE](https://biblioteca.ibge.gov.br) (no navegador; ambos costumam recusar acesso automatizado), procure o município atual e abra a aba **História**. Anote:
   - todos os nomes antigos do lugar;
   - de qual município ele foi desmembrado, e em que ano;
   - de qual município veio esse município-mãe, até chegar antes do ano que você pesquisa.

   O site do IBGE não abriu? A *Enciclopédia dos Municípios Brasileiros*, dos anos 1950, conta a mesma história e traz fotos. Está grátis no Wikimedia Commons, um PDF por volume: [o da Bahia é o 21](https://commons.wikimedia.org/wiki/File:Enciclop%C3%A9dia_dos_Munic%C3%ADpios_Brasileiros_-_21_-_Munic%C3%ADpios_do_Estado_da_Bahia.pdf), e os outros têm nome parecido. Baixe e procure "NOME - UF". *Engana* a foto no pé da página, que pode ser do município seguinte, e uma ou outra data difere dos textos mais novos do IBGE. Testado em 28/12/2026, com três municípios da Bahia. Dica de [moreiralud](https://github.com/moreiralud), na issue [142](https://github.com/jotage0410/genealogia-brasil/issues/142).
2. **Sede da comarca.** Para inventários e escrituras, veja em que ano a comarca foi instalada. Tudo o que ocorreu antes fica na comarca anterior (ou no arquivo público do estado). Para os anos de 1939 a 1948, a [lista oficial](#a-lista-oficial-todo-distrito-do-brasil-com-município-e-comarca) dá a resposta.
3. **Paróquia e diocese da época.** Veja a data de criação da paróquia (no site da diocese ou nos livros do FamilySearch) e confira a sucessão de dioceses em [Catholic Hierarchy](https://catholic-hierarchy.org/country/dbr.html) ou [GCatholic](https://gcatholic.org/dioceses/country/BR).
4. **Cartórios incorporados.** Se um distrito ou cartório antigo fechou, confira no Justiça Aberta do CNJ ([passo a passo](../fontes/nacional.md#justiça-aberta-para-onde-foi-o-livro-do-cartório-que-fechou)) e no [Portal da Transparência do Registro Civil](https://transparencia.registrocivil.org.br/cartorios) qual serventia ficou com o acervo.
5. **FamilySearch: Catálogo e Imagens.** Busque primeiro pelo nome do **município-mãe** e pelos **nomes antigos** do lugar. Em Imagens, use "Lugares ao redor" no painel "Refinar pesquisa" (caminho 80 de [01-caminhos.md](01-caminhos.md)).
6. **Procure também pelo nome NOVO, para o período em que ele ainda não existia.** O catálogo costuma usar o nome de hoje, e um livro de 1919 pode estar catalogado sob um nome que a vila só recebeu em 1949. É o passo 5 ao contrário, e os dois são precisos: pelo nome velho para o que foi catalogado na época, pelo nome novo para o que foi catalogado depois.

### Dois acervos de nomes diferentes podem ser o mesmo cartório

Quando o catálogo traz "Cidade Velha, casamentos 1910-1914" e "Cidade Nova, casamentos 1918-1922", é fácil ler como dois lugares. Se a cidade mudou de nome entre uma data e outra, **são os livros seguidos da mesma serventia**, e a aparente lacuna entre 1914 e 1918 pode ser só a divisão dos volumes.

Antes de concluir que o acervo de um lugar acaba num ano, verifique se ele não continua sob o outro nome.

Exemplo inventado: a vila de **Ipê Velho** virou município de **Vila Nova do Ipê** em 1938. No catálogo aparecem "Ipê Velho, 1905-1930" e "Vila Nova do Ipê, 1931-1960". São o mesmo cartório, e um casamento de 1935 está no segundo mesmo que a família sempre tenha chamado o lugar de Ipê Velho.

*Engana* quando o distrito antigo tinha cartório próprio e continuou a ter depois da emancipação: aí são mesmo dois acervos, e vale olhar os dois.

Testado em 29/12/2026, num município de Alagoas que mudou de nome ao se emancipar em 1949: dois acervos de nomes diferentes, tratados por nós como cidades distintas, eram a mesma serventia; e um registro feito quando a vila ainda tinha o nome antigo estava catalogado sob o nome moderno.

## Exemplo inventado

A família conta que Bento Jatobá nasceu em **Vila Nova do Ipê** por volta de 1912. A busca em "Vila Nova do Ipê" dá zero. Na aba História do IBGE aparece a sequência:

- até 1898: povoado da **Freguesia de São Bento do Ribeirão**;
- 1898 a 1938: distrito de **Ipê Velho**, pertencente ao município de **Serra Azul**;
- 1938: virou município de **Vila Nova do Ipê**.

Resultado: para um nascimento de 1912, o batismo pode estar nos livros paroquiais de **São Bento do Ribeirão** ou **Serra Azul**, e o registro civil no cartório distrital de **Ipê Velho** ou na sede de **Serra Azul**. O inventário do pai, morto em 1930, está na comarca de **Serra Azul**.

## Quando engana

- **Município homônimo em outro estado:** antes da reforma de 1943 havia várias "Vila Nova", "Boa Vista", "Santa Cruz" e "São José" no país. Confira sempre o estado e as freguesias vizinhas na primeira folha do livro.
- **Lembrança usa o nome novo para evento antigo:** a certidão de óbito de 1975 diz "natural de Vila Nova do Ipê", mas em 1912 esse nome ainda não existia. O papel de época traz o nome velho.
- **A lembrança da família pode usar o nome velho para evento novo, e o catálogo o nome novo para evento velho.** Os dois erram para lados opostos, e quem procura por um só nome perde metade do acervo.
- **Cartório distrital aberto antes da emancipação:** muitos distritos já tinham cartório próprio décadas antes de virarem município (por exemplo, cartório em 1921 e município só em 1947). Procure tanto no distrito quanto na sede do município-mãe.
- **O cartório da cidade diz que não tem?** Procure o cartório do **distrito**, pelo nome antigo do lugar. Muito distrito pequeno ainda tem o seu, com os livros desde a abertura. O nome do livro no FamilySearch costuma dizer qual é ("povoado, município de tal"). Confira endereço e telefone em mais de uma lista, e ligue antes: distrito extinto pode ter mandado os livros para a sede. Exemplo inventado: Rita Curió nasceu em 1928 na Vila do Ipê. A sede não acha, e o livro está no cartório da própria vila. Visto em 29/12/2026 num distrito do oeste paulista, com livros de 1929 em diante e cartório aberto. Dica de [benjenheiro](https://github.com/benjenheiro), na issue [393](https://github.com/jotage0410/genealogia-brasil/issues/393).

## A lista oficial: todo distrito do Brasil, com município e comarca

Em 1938, uma lei mandou cada estado publicar a lista das suas comarcas, municípios e distritos, e só mudar essa lista de cinco em cinco anos ([Decreto-Lei 311/1938](https://www2.camara.leg.br/legin/fed/declei/1930-1939/decreto-lei-311-2-marco-1938-351501-publicacaooriginal-1-pe.html), art. 16). O IBGE juntou todas em dois livros, que estão de graça na internet:

| Livro | Anos | O que traz | Ctrl+F |
|---|---|---|---|
| [Divisão Territorial, edição de 1942](https://biblioteca.ibge.gov.br/visualizacao/livros/liv83721.pdf) (60 MB) | 1939 a 1943 | distrito, município, termo e **comarca**; o que mudou em cada lugar; nomes trocados | funciona |
| [Divisão Territorial, edição de 1945](https://biblioteca.ibge.gov.br/visualizacao/livros/liv13616.pdf) (10 MB) | 1944 a 1948 | distrito e município, com o nome antigo ao lado. A comarca ficou de fora | não funciona: é imagem, em ordem alfabética |

**Para que serve:** saber em que cidade procurar o cartório e o fórum de quem morava num povoado nesses anos, e achar o nome novo de uma vila pelo nome velho. Completa o `lugar.py`, que não sabe a comarca e não acha vila pelo nome antigo.

Os números abaixo são as páginas do PDF, e não as impressas no papel.

1. Abra a edição de 1942 e ache o distrito na lista alfabética, da página 290 à 370. Anote o estado e o **número** do fim da linha.
2. Vá à tabela do estado (página logo abaixo) e procure esse número na coluna "Distritos". À esquerda estão o município, o termo e a comarca. Espaço em branco repete o que vem acima, às vezes na página anterior.
3. Leia as "Alterações", logo depois da tabela. Elas dizem de que município ou comarca o lugar saiu em 1939, e que comarca acabou.
4. Não achou o nome? Veja os nomes trocados, da página 265 à 289: "Hoje" leva ao nome novo, "Ant." ao antigo.
5. Para 1944 em diante, abra a edição de 1945, da página 94 à 226. "Atual" é o nome novo, "ex" é o antigo.

**Em que página começa cada estado**, no PDF de 1942:

| Estado | Tabela | Alterações | Estado | Tabela | Alterações |
|---|---|---|---|---|---|
| Acre | 12 | 12 | Bahia | 88 | 100 |
| Amazonas | 13 | 16 | Espírito Santo | 106 | 109 |
| Pará | 20 | 25 | Rio de Janeiro | 110 | 116 |
| Maranhão | 31 | 33 | Distrito Federal (a cidade do Rio) | 120 | não tem |
| Piauí | 34 | 36 | São Paulo | 121 | 136 |
| Ceará | 37 | 45 | Paraná | 148 | 152 |
| Rio Grande do Norte | 57 | 60 | Santa Catarina | 161 | 166 |
| Paraíba | 63 | 67 | Rio Grande do Sul | 167 | 176 |
| Pernambuco | 69 | 76 | Mato Grosso | 182 | 184 |
| Alagoas | 82 | 84 | Goiás | 187 | 190 |
| Sergipe | 86 | não tem | Minas Gerais | 195 | 218 |

**Exemplo inventado, num lugar que existe.** Bento Jatobá tinha sítio na vila de Casa Grande, em São Paulo. A família não sabe se ele morreu em 1942 ou em 1946. A lista de 1942 tem duas Casa Grande: a de Minas é a 703, a de São Paulo é a **38**. Na tabela de São Paulo, o 38 é do município de Bela Vista, comarca de **Assis**. Na edição de 1945 está "Casa Grande (atual Ocauçu)", do município de **Marília**, que tinha fórum próprio. O inventário de 1942 se procura em Assis. O de 1946, em Marília, e com o nome Ocauçu.

*Testado em 29/12/2026:* os dois PDFs abriram direto pelo link. Conferi na imagem a primeira página de cada estado e segui o exemplo até o fim. O `lugar.py` não achou "Casa Grande, SP". Com "Ocauçu, SP", o nome que a lista deu, ele achou e confirmou Bela Vista em 1942. Medi também a busca: de 3.001 nomes da lista alfabética que um programa conseguiu ler, 2.658 (89%) estavam escritos igual na tabela do estado. Deu zero no Ctrl+F? Vá pela ordem alfabética, com os olhos.

*Engana:*

- O mesmo nome pode estar em vários estados, como Casa Grande. Confira o estado antes do número.
- A escrita é a da época: Assiz, Baía, Goiaz.
- Na cópia digital de 1945 faltam as páginas impressas 106 e 107, de "Bôca do Córrego" a "Borebi". É onde cairiam Bom Jesus e Bonfim. Procure na tabela do estado, da página 7 à 93.
- A segunda lista atrasou em alguns estados. Em São Paulo e no Rio Grande do Sul, só valeu a partir de 1945.
- A lista diz quem mandava no lugar. O livro pode ter mudado de cartório ou de arquivo depois.

### O decreto do estado: a comarca depois de 1943, e a fazenda na divisa

Cada estado publicou a sua lista num decreto. O número e a data dos de 1938 estão no fim da edição de 1942, da página 453 à 458 do PDF. O decreto tem duas coisas que os livros não têm.

**A comarca de 1944 a 1948.** Destes três abrimos a página:

- [Minas Gerais, Decreto-Lei 1.058/1943](https://www.almg.gov.br/legislacao-mineira/texto/DEL/1058/1943/): tudo em texto, mas em tabelas separadas, uma de comarca e termo, outra de município e distrito. Dos 316 municípios, 200 também são termo, e esses se acham direto. Outros 29 estão nas notas, em frases como "Passa a abranger o novo município de". Quase todos os que sobram já existiam: veja o termo na edição de 1942 e volte à primeira tabela.
- [São Paulo, Decreto-Lei 14.334/1944](https://www.al.sp.gov.br/repositorio/legislacao/decreto.lei/1944/decreto.lei-14334-30.11.1944.html): a tabela inteira, com a comarca, está em fotos logo depois das assinaturas. O Ctrl+F não lê as fotos, só as notas de baixo, que contam de onde saiu cada lugar novo.
- [Paraíba, Decreto-Lei 520/1943](https://sapl.al.pb.leg.br/norma/13024): clique em `13024_texto_integral.pdf`. É só imagem. A tabela está na página 2 e para no município 33, de 41. A página 3 traz os nomes trocados, cada um com o motivo da troca.

**A fazenda da família.** O decreto de 1938 descreve a divisa de cada município e distrito, córrego por córrego, e cita as fazendas do caminho. No de Minas, dezenas vêm com o nome do dono. Abra o de [Minas](https://www.almg.gov.br/legislacao-mineira/texto/DEL/148/1938/) ou o de [São Paulo](https://www.al.sp.gov.br/repositorio/legislacao/decreto/1938/decreto-9775-30.11.1938.html), aperte Ctrl+F e digite o nome da fazenda. Depois suba no texto até o título: ele diz de que município é a divisa, e com qual vizinho.

*Testado em 29/12/2026:* contei mais de 300 nomes de fazenda no decreto de Minas e mais de 200 no de São Paulo. *Engana:* só aparece a fazenda que ficava na divisa, e o mesmo nome se repete em lugares diferentes. Não achar a sua não quer dizer que ela não existia. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 404](https://github.com/jotage0410/genealogia-brasil/pull/404).
