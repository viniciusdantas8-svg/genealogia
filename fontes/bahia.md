# Bahia

Guia escrito a partir de pesquisa real, em dezembro de 2026. O aviso sobre os casamentos de Jiquiriçá é de [ApoloGrecco](https://github.com/ApoloGrecco).

## Pela internet

| Fonte | O que tem | Como usar |
|---|---|---|
| FamilySearch, registros da igreja e do cartório | Paróquias de Salvador, Recôncavo e interior, com muitos buracos | Muita coisa está indexada só como "Brasil". Procure os livros em Imagens, pelo lugar |
| [Passageiros e imigrantes, Salvador](https://www.familysearch.org/search/collection/1928179) | 1855 a 1964. Inclui registro de passaporte, que servia para viagem dentro do país | Estudante e comerciante aparecem ali |
| Pedidos de passaporte ao Governo da Província, Salvador, 1845 e 1846, no [texto completo do FamilySearch](https://www.familysearch.org/pt/search/full-text) | Um volume de 1.100 imagens, anterior à coleção acima. Passaporte para viagem dentro do país, também de gente vinda de Minas. O que li trazia terra natal, morada, ofício, idade, cor, sinais do rosto e assinatura | Conta grátis. Escreva o nome entre aspas, sem lugar, e repita com a grafia antiga (Souza, Sousa). Abra a imagem: a transcrição errou o nome e a idade. O que li não dizia os pais: confirme em outro papel que é a mesma pessoa. Testado com um passaporte, em 28/12/2026. Dica de [renatoppinheiro](https://github.com/renatoppinheiro), no [PR 147](https://github.com/jotage0410/genealogia-brasil/pull/147) |
| [Livros do Arquivo Público no FamilySearch](https://www.familysearch.org/search/catalog/2813829) | 567 livros, de 1498 a 1966, com busca por texto. Entre eles, entrada de estrangeiros em Salvador (1839 a 1856), passaportes, ofícios da polícia e nomeação de delegados do interior | Conta grátis. [Passo a passo](#estrangeiro-em-salvador-antes-de-1855) |
| [geneaSOBA](https://geneasoba.github.io/), Alto Sertão da Bahia | Mais de 70 mil batismos, casamentos e óbitos de Rio de Contas, Caetité, Macaúbas, Condeúba, Livramento, Brumado, Érico Cardoso e outros, parte com imagem. Traz livros de igreja de Rio de Contas que o FamilySearch não indexa. Tem também [fotos de inventários de Rio de Contas](https://geneasoba.github.io/galeria.html?g=inventarios), de 1721 a 1962, em cerca de 314 pastas | Grátis. Escreva o nome na grafia de hoje, espere uns 15 segundos e abra "ver a imagem do registro". *Engana:* a leitura é de voluntários e de IA, e um sobrenome saiu trocado, então confira na imagem. "Possível família" junta só pelo nome. Algumas imagens dão "não encontrada". Testado em 27/12/2026. Dica de [moreiralud](https://github.com/moreiralud), na issue [123](https://github.com/jotage0410/genealogia-brasil/issues/123) |
| [Catálogo da UNEB](https://acervos.uneb.br/), sudoeste e Chapada Diamantina | 19 mil fichas de papéis de fórum, de cartório e de família. Mais de 3 mil são de inventário, de Rio de Contas, Paratinga, Palmas de Monte Alto, Guanambi, Andaraí e Caetité | Grátis, sem login. O filtro de data engana: veja o passo a passo em [Fora de Salvador](#fora-de-salvador) |
| Índices do Arquivo Público, em PDF, na página de [bases de dados](https://www.ba.gov.br/fpc/base-de-dados) | Inventários (mais de 70 mil processos), testamentos, terras, cíveis, crimes, casamentos, aposentadorias, livros de notas | Só índice. `ferramentas/indice_apeb.py` põe um processo por linha |
| [Anais do Arquivo Público](http://www.atom.fpc.ba.gov.br/index.php/anais-do-arquivo-publico/digitalobject/browse?sort=alphabetic) | 80 arquivos em PDF, sem código. Alguns trazem resumo de inventários e tutelas de uma vila inteira | O número no nome do arquivo não é o do volume |
| [Escrituras de Salvador, projeto EAP703](https://eap.bl.uk/project/EAP703) | Livros de notas antigos, fotografados com a Biblioteca Britânica | O índice por nome é do Arquivo Público. Pede verificação humana uma vez; depois vá devagar |
| [Acervo do Tribunal de Justiça](https://acervo.tjba.jus.br/ConsultaWeb) | Diário Oficial e Diário da Justiça antigos, com busca por frase | Edital de casamento, eleitor, nomeação, recurso trabalhista. Cada volume é um PDF: anote o volume e a página |
| [Hemeroteca, por estado](https://memoria.bn.gov.br/hdb/uf.aspx) | Jornais de Salvador e do interior | O nome do jornal pode não trazer a cidade |
| [Jornais de Caetité](https://arquivocaetite.uneb.br/jornais), no Arquivo Público Municipal | *A Penna*, de 1897 a 1943, e mais sete jornais da cidade, até 1958. São 853 edições, com as páginas em foto | Grátis, sem login. A busca do site não lê o texto do jornal: veja o passo a passo em [Fora de Salvador](#fora-de-salvador) |
| Braz do Amaral, [*Historia da Bahia do Imperio á Republica*](https://www2.senado.leg.br/bdsf/handle/id/660943) | O que aconteceu em cada governo | Para dar contexto à história |

Livros, almanaques e jornais da Bahia, um por um: [lista.md](lista.md).

### Estrangeiro em Salvador antes de 1855
As listas de passageiros com índice começam em 1855. Para antes, há livros do Arquivo Público com a entrada e o título de residência de estrangeiros. Podem trazer idade, terra natal, ofício e navio.

1. No [texto completo](https://www.familysearch.org/search/full-text) do FamilySearch, ponha o nome entre aspas, `+` antes de cada palavra obrigatória e o lugar "Bahia, Brazil".
2. Para ficar em um livro só, preencha o número do grupo de imagens: 103708560 a 103708567 (títulos de residência, 1842 a 1854) ou 103708570 (entrada de estrangeiros, 1851 a 1855).
3. Parente com cargo de polícia no sertão? Junte o sobrenome com a vila, na grafia antiga: `+Jatobá +Macahubas`.
4. Não achou? Há outra cópia, os [filmes 1366174 a 1366178](https://www.familysearch.org/search/catalog/95156), de 1839 a 1854. De casa, o filme 1366176 deu "não temos permissão": peça num [centro do FamilySearch](https://www.familysearch.org/pt/centers/locator).

Exemplo inventado: Bento Jatobá, português, já estava em Salvador em 1850. Comece pelos livros de 1842 a 1850.

*Engana* porque a leitura automática erra nome e ano: um 1883 saiu como 1889. Há imagens bloqueadas, e o livro 103708565 tem só 6. O site falha se duas buscas rodam juntas. Quem desceu em outro porto não está aqui. Testado em 28/12/2026: buscas em seis desses livros e mais de trinta páginas abertas na imagem. Dica de [moreiralud](https://github.com/moreiralud), nas issues [119](https://github.com/jotage0410/genealogia-brasil/issues/119) e [144](https://github.com/jotage0410/genealogia-brasil/issues/144).

## Índice de inventários: como tirar proveito
- Procure nas duas colunas de nomes.
- Os acentos saem trocados no texto do PDF. Busque por pedaços sem acento, ou use o script.
- O arquivo renumerou o índice entre uma versão e outra. Anote a versão, e também estante, caixa, maço e documento.
- O índice de testamentos dá livro e folha.

## No Arquivo Público, em Salvador
Protocolo de setembro de 2026. Confira antes de ir na [página de serviços](https://www.ba.gov.br/fpc/arquivo-publico-servicos).
- Não faz pesquisa a distância.
- Consulta só com agendamento, de pelo menos 3 dias úteis, e confirmação por e-mail.
- Até 15 processos por pedido.
- Pode fotografar, sem flash. Leve luvas.

Vá com o pedido pronto (`modelos/PEDIDO-ARQUIVO.md`).

## Igreja
O que não está no FamilySearch pode estar na cúria. A diocese de hoje pode não ser a da época: muita paróquia do interior era de Salvador.

A cúria de Salvador guarda também os processos de ordenação, no [Laboratório Eugênio Veiga](https://www.ucsal.br/lev/), da UCSal. Neto ou sobrinho padre é um atalho: o processo investigava a família e costuma dizer pais, avós e de onde vieram.

**Sudoeste do estado:** o site da [Diocese de Caetité](https://diocesedecaetite.org.br/paroquias/) tem uma página por paróquia, com a data de fundação, o e-mail e o telefone da secretaria. Quando o FamilySearch só mostra o cartório de uma cidade, escreva à paróquia, com cópia para a cúria, e pergunte onde está o livro. *Engana* porque a paróquia ter sido fundada em 1840 não garante que o livro exista, e o que é de antes está em outra paróquia. Lida a página de Macaúbas em 27/12/2026; o pedido, ninguém testou. Dica de [moreiralud](https://github.com/moreiralud), na issue [118](https://github.com/jotage0410/genealogia-brasil/issues/118).

## Fora de Salvador
- **Cachoeira, Nudoc da UFRB:** acervo da comarca de Maragogipe, 1804 a 1980, com inventários, livros de tabelião e habilitações de casamento ([relato da equipe](https://portal.febab.org.br/cbbd2019/article/view/1981)). Não fomos lá.
- **Inventários de seis fóruns, no catálogo da UNEB:** o [catálogo](https://acervos.uneb.br/) traz a ficha de cada processo. São 1.223 fichas de Rio de Contas, 602 de Paratinga, 557 de Palmas de Monte Alto, 383 de Guanambi, 173 de Andaraí e 135 de Caetité. A mais antiga que vi é de 1735.
  1. Em "Pesquisar", escreva `inventariad*` e o sobrenome. O asterisco pega "inventariado" e "inventariada".
  2. Repita com a outra grafia, ou corte o fim do nome: "Vasconcelos" deu 36 fichas, "Vasconcellos" deu 24, e `Vasconcel*` deu 62. Acento não muda nada.
  3. Abra a ficha. Ela diz o morto, o inventariante, o ano, o número de folhas e, às vezes, a fazenda. Anote o código de referência, a caixa (Cx) e o maço (Mç).
  4. Andaraí tem 82 inventários com o PDF na própria ficha: o que abri trazia o processo inteiro, 57 páginas. Dos outros, a página inicial diz que a imagem se pede por e-mail.

  Exemplo inventado: a ficha diz "Inventariado Bento Jatobá e Inventariante Rita Curió", 1866, 28 folhas, Cx 5, Mç 12. Os filhos estão lá dentro, na lista de herdeiros.

  *Engana:* o filtro de data esconde fóruns inteiros. Paratinga tem 602 fichas de inventário na busca por palavra e zero com qualquer ano no filtro. A busca só lê a ficha, então o filho não aparece: procure pelo pai e pela mãe. E o site cai: em 29/12/2026 deu erro 502 e voltou sozinho no mesmo dia. Testado em 29/12/2026.

  Sua cidade não está entre as seis? Pergunte antes de ir ao fórum: o [cadastro do Polo Judiciário de Caetité](https://www.gov.br/conarq/pt-br/servicos-1/consulta-as-entidades-custodiadoras-de-acervos-arquivisticos-cadastradas/entidades-custodiadoras-no-estado-da-bahia/polo-regional-judiciario-de-caetite) diz que ele guarda papéis de 28 comarcas do sudoeste e do oeste da Bahia. O pedido, não testei. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 347](https://github.com/jotage0410/genealogia-brasil/pull/347).
- **Soure, Cipó e Nova Soure são o mesmo cartório em épocas diferentes:** quem nasceu perto do rio Itapicuru, entre Tucano e Ribeira do Pombal, pode não estar no livro que a família imagina. Pelo [histórico do IBGE](https://biblioteca.ibge.gov.br/visualizacao/dtb/bahia/novasoure.pdf), o município de Soure existiu de 1759 a 1943, aparece como distrito de Cipó de 1939 a 1943 e voltou em 1944 com o nome de Nova Soure.
  1. No [catálogo do FamilySearch](https://www.familysearch.org/search/catalog), procure pelo lugar "Nova Soure". Não use "Soure" sozinho, que também é cidade do Pará e de Portugal.
  2. Na [busca de registros](https://www.familysearch.org/search/), escreva o lugar "Nova Soure, Bahia, Brasil" e marque "exato".
  3. A família fala do povoado, como Paiaiá, a 5 km da sede? O povoado não aparece no índice: o registro está no livro do município.
  4. Nascido de 1939 a 1943? Veja também o livro de Cipó.

  Exemplo inventado: a família diz que Bento Jatobá nasceu "no Paiaiá" em 1910 e sempre procurou em Ribeira do Pombal. O nascimento deve estar no livro de Soure, catalogado como Nova Soure.

  *Engana:* o índice é ralo. Em 29/12/2026, um sobrenome comum com o lugar exato deu 13 registros, todos óbitos de São Paulo de gente nascida lá depois de 1933, e nenhum da década de 1910. Zero ali não prova que o registro não existe: conte com ler a imagem num [centro do FamilySearch](https://www.familysearch.org/pt/centers/locator). O catálogo mostrou um item de registro civil, em microfilme, mas a lista de filmes deu erro técnico nesse dia e não abri nenhum livro. Fazenda de divisa pode ter sido registrada em Pombal, Tucano ou Cipó. Testado em 29/12/2026. Dica de [prenansantana](https://github.com/prenansantana).
- **Xique-Xique e médio São Francisco, século 19:** a tese [Entre vazantes, caatingas e serras](https://repositorio.ufba.br/handle/ri/11248), de Elisangela Oliveira Ferreira (UFBA, 2008), em três PDFs grátis. Conta casamentos, terras e brigas de família. Tire o texto, procure os sobrenomes e leia as notas de rodapé: elas dizem em que maço do Arquivo Público está cada inventário. Vale como livro: falta ver o documento, e há gente com o mesmo nome. Dica de [moreiralud](https://github.com/moreiralud), na [issue 33](https://github.com/jotage0410/genealogia-brasil/issues/33).
- **Macaúbas, que livros a paróquia tem:** a dissertação de Luciana Deise Sant'Ana Magalhães Neves (UESB, 2022), [grátis no eduCAPES](https://educapes.capes.gov.br/handle/capes/717473), estuda a escravidão na cidade. A tabela da página 87 lista os livros de batismo, casamento e óbito do século 19, que não estão na internet: use para dizer à paróquia qual livro você quer. Um guia traz fotos e transcrições de alguns registros, com pessoas escravizadas e senhores. Exemplo inventado: Bento Jatobá casou em 1862; a tabela diz que livro pedir. *Engana:* são só alguns registros, e um período da tabela saiu trocado ("1849 a 1843"). Lido em 28/12/2026. Dica de [moreiralud](https://github.com/moreiralud), na issue [141](https://github.com/jotage0410/genealogia-brasil/issues/141).
- **Paratinga (já foi Urubu e Rio Branco):** o livreto [Paratinga: História e Tradição](https://www.introvertendo.com.br/wp-content/uploads/2023/06/Paratinga-Historia-e-radicao-1990.pdf), de 1990, tem nas últimas páginas a lista de intendentes e prefeitos do século 20. Serve para conferir a história do parente prefeito. A lista não tem datas, e nome igual não prova que é a mesma pessoa: siga pelo jornal e pelo diário oficial. Dica de [moreiralud](https://github.com/moreiralud), na [issue 32](https://github.com/jotage0410/genealogia-brasil/issues/32).
- **Jiquiriçá, casamentos de 1899 a 1905:** no FamilySearch, estão no grupo de imagens 4897668 (Livro-10), que a etiqueta diz ser de 1929 a 1932. Pelo catálogo, parece que esses anos faltam entre o Livro-04 (1894 a 1899) e o Livro-06 (1906 a 1916). Na busca de texto completo, preencha o número do grupo de imagens (DGS) com 4897668 e, em palavras-chave, o sobrenome com + na frente. Em 28/12/2026 abrimos assentos de 1899 a 1905. Não folheamos o filme inteiro, e a transcrição automática erra nomes: zero ali não prova que o casamento não existe.
- **Caetité, jornais de 1897 a 1958:** o [Arquivo Público Municipal](https://arquivocaetite.uneb.br/jornais) mostra na tela oito jornais da cidade. O maior é *A Penna*, com 758 edições. Ele traz lista de imposto por distrito, votos para juiz de paz e abaixo-assinado de povoado, com o nome de quem morava ali.
  1. Marque o jornal na coluna da esquerda e escolha a "Década", ou preencha "A partir de" e "Até".
  2. Abra a edição e passe as páginas na barra de baixo. O botão "PDF" guarda a edição inteira: a que baixei tinha 30 MB.
  3. O PDF é foto, sem texto. Para procurar um sobrenome nele, rode `python3 ferramentas/pdf_texto.py edicao.pdf edicao.txt --ocr` e depois `python3 ferramentas/buscar_texto.py edicao.txt Jatobá --grafias`.

  Exemplo inventado: Bento Jatobá some dos registros depois do casamento. A lista de imposto de 1921 traz "Bento Jatobá, engenho", no distrito do Ipê: ele continuava lá, e tinha engenho.

  *Engana:* a caixa "Termo" só procura etiqueta e anotação. "Casamento" deu zero no acervo inteiro. Em *A Penna* faltam 1906 a 1910 e 1934 a 1939. A data do site pode estar errada: a edição 96 aparece como 13/01/1991, e o cabeçalho diz 15 de janeiro de 1901. E a letra gasta confunde o leitor de texto: deu zero, olhe a página. Testado em 29/12/2026. Dica de [viniciusdsandrade](https://github.com/viniciusdsandrade), no [PR 344](https://github.com/jotage0410/genealogia-brasil/pull/344).
- **São Félix, [Arquivo Municipal](https://arquivomunicipaldesaofelix.blogspot.com):** jornais e papéis do Recôncavo.

## Cuidados daqui
- No interior, o escrivão errava muito. Refaça os zeros com letra trocada e sobrenome no lugar do nome.
- Freguesia com o mesmo santo existe em várias vilas. Leia o assento até o fim.
- Morte recente no interior costuma estar no fórum da comarca.
- **Acervo do TJBA, zero que engana:** a busca por frase pode pular um nome partido entre duas linhas do jornal. Deu zero? Busque o cônjuge entre aspas, abra o volume e procure só o primeiro nome no texto do PDF. Vale para edital de casamento, que pode trazer os pais dos noivos. Exemplo inventado: "Rita Curió" dá zero, mas "Bento Jatobá" traz o volume, e o edital diz "filho de Bento Jatobá e Rita", com "Curió" na linha de baixo. Foi um caso só, em um volume de 1993: a quebra de linha é a causa provável, não comprovada. O PDF tinha 105 MB. Testado em 29/12/2026. Dica de [reuterfrancadesigner-create](https://github.com/reuterfrancadesigner-create), no [PR 272](https://github.com/jotage0410/genealogia-brasil/pull/272).
- **Acervo do TJBA (Diário Oficial da Bahia):** a busca por frase às vezes devolve volumes onde as palavras aparecem separadas em páginas diferentes; abra o PDF e confira com Ctrl+F. Antes de 1927, o Diário Oficial quase não publica proclamas de casamento. Já o Boletim Eleitoral de 1937 no DOE-BA traz filiação, data de nascimento, profissão e endereço do eleitor (as listas de 1946 a 1952 estão em [jornais](../metodos/09-jornais.md)). Testado em dezembro de 2026. Dica de [rafaelss95](https://github.com/rafaelss95), no [PR 139](https://github.com/jotage0410/genealogia-brasil/pull/139).
- **Processos de Aposentadoria no SICRO (Arquivo Público):** a coluna de data final do índice marca o ano de inclusão no sistema (como 2018), e não a data real do processo. Exemplo inventado: um processo de aposentadoria de Bento Jatobá listado com data final 2018 pode ser dos anos 1930 ou 1940; não descarte o resultado pela data final. Testado em dezembro de 2026. Dica de [rafaelss95](https://github.com/rafaelss95), no [PR 139](https://github.com/jotage0410/genealogia-brasil/pull/139).

## Falta escrever
Cúrias do interior, arquivos municipais, Santa Casa, irmandades, fóruns do sertão, sul e oeste. Contribua.
