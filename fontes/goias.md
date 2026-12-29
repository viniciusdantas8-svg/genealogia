# Goiás

Quem testou e quando: [heitordelima](https://github.com/heitordelima), na [issue 197](https://github.com/jotage0410/genealogia-brasil/issues/197), em 28/12/2026. Guia curto: jornais, donos de terra de 1920, inventários e os cartórios de Anápolis.

## Pela internet

| Fonte | O que tem e que anos cobre | Como usar | Controle |
|---|---|---|---|
| [Hemeroteca do IHGG](https://hemeroteca.ihgg.org), Instituto Histórico e Geográfico de Goiás | Jornais que não estão na Biblioteca Nacional, como *O Anápolis* (1938 a 1950) e o *Correio Oficial*. São 119 títulos, de 31 cidades | Grátis, sem login. Escolha a cidade ou o jornal e abra o PDF por ano | abriu em 28 e 29/12/2026. *Engana:* a busca falha em página manchada; folheie os editais. [Como buscar](#jornais-do-ihgg-a-busca-perde-nomes) |
| [Recenseamento de 1920, donos de terra de Goiás](https://archive.org/details/recenseamento1920go), no Internet Archive | Nome do dono e da propriedade, por município. Anápolis aparece como "Annapolis", com 670 propriedades | Grátis, sem login. Use a lupa do livro com o município ou o sobrenome | abriu em 28/12/2026. Só mostra quem era dono naquele ano, sem pais nem idade. [Como achar a página](#recenseamento-de-1920-do-nome-à-página) |
| [Acervo do Tribunal de Justiça de Goiás](https://atom.tjgo.jus.br) | Fichas de processos e inventários | Grátis. Busque o sobrenome ou a comarca | deu erro 502 em 28/12/2026 e abriu em 29/12. Falta testar com um nome |
| FamilySearch, registro civil de Goiás | Livros de cartório | Conta grátis. Folheie pelo lugar ou busque por nome | falta testar |

## Jornais do IHGG: a busca perde nomes
Serve para não tomar um zero da [Hemeroteca](https://hemeroteca.ihgg.org) como prova de que a pessoa não saiu no jornal.

1. Escreva o nome na caixa "Pesquisar em todo o Acervo", **com acento e depois sem**. Os resultados são outros: em 29/12/2026, "Anápolis" trouxe 703 edições, e "Anapolis", 127.
2. Voltou zero e você sabe a data? Escolha o jornal, abra o PDF da edição daquele dia e procure o sobrenome dentro dele, com Ctrl+F.
3. Não achou no PDF? Folheie: o texto automático erra letra.

Exemplo inventado: Bento Jatobá morreu em maio de 1933. A busca por "Jatobá" não traz nada. Abra as edições de maio e junho e procure dentro de cada uma.

*Engana* porque a busca pula nomes que estão no texto. Testado em 29/12/2026: numa edição de 1933, um sobrenome aparecia quatro vezes no texto do PDF, e a busca não mostrou essa edição.

**Vai montar o endereço da busca à mão, ou pedir ao Claude?** O site usa a codificação antiga, Latin-1: "á" é `%E1`, não `%C3%A1`. Com `termo=An%C3%A1polis`, o resultado foi zero falso.

## Recenseamento de 1920: do nome à página
Serve para procurar um sobrenome no estado todo de uma vez e depois ver a página.

1. Abra o [texto do volume de Goiás](https://archive.org/stream/recenseamento1920go/Gois_djvu.txt) e procure o sobrenome com Ctrl+F. Teste a grafia antiga.
2. Achou? Veja o número da página impressa mais perto no texto.
3. Abra a página pelo número impresso, no fim do endereço do livro: `https://archive.org/details/recenseamento1920go/page/19` abre a página 19. Se o endereço tiver um "n" antes do número, a conta muda: a imagem `n17` é a página 19, sempre dois a menos.
4. Leia o nome na imagem, porque o texto automático erra.

Exemplo inventado: "Jatobá, Bento" está no texto perto da página 100. Abra `/page/100`.

*Engana* porque o número da página pode ter saído errado no texto. Olhe também as páginas vizinhas. Testado em 29/12/2026: a conta do "n" bateu nas páginas 17, 19, 29, 31 e 138, e o endereço com o número impresso abriu a 138.

## Anápolis: em qual cartório pedir
A 1ª Zona do registro civil começou em [01/10/1883](https://www.tjgo.jus.br/files/2026/07%20-%20Julho/Lista_Vacancia.pdf). A 2ª, segundo a issue, abriu em 07/05/1974. Então quem nasceu, casou ou morreu na sede **antes de maio de 1974** está na 1ª Zona.

Exemplo inventado: Rita Curió nasceu em Anápolis em 1958, e os filhos dela, nos anos 1980, estão na 2ª Zona. O nascimento de Rita, com os quatro avós, se pede na 1ª.

## Luziânia: um cartório só, e o nome antigo
Na [lista do Tribunal](https://www.tjgo.jus.br/files/2026/07%20-%20Julho/Lista_Vacancia.pdf) de julho de 2026, Luziânia tem um só registro civil, com o primeiro ato em 10/05/1887. O pedido se faz no [site do cartório](https://www.cartorioluziania.com.br), em Formulário de Certidão, e é pago.

Até 31/12/1943 a cidade se chamava **Santa Luzia** ([ficha do IBGE](https://biblioteca.ibge.gov.br/visualizacao/dtb/goias/luziania.pdf)). Exemplo inventado: Rita Curió morreu em Luziânia em 1985, e o pai dela nasceu ali em 1920. O nascimento dele pode estar no índice como Santa Luzia.

*Engana* porque quem mora perto do Distrito Federal pode ter morrido em hospital de lá, e o óbito fica lá. Há outras cidades chamadas Santa Luzia. Visto em 29/12/2026, sem fazer pedido. Dica de [MagnusIIIBR](https://github.com/MagnusIIIBR), na issue [342](https://github.com/jotage0410/genealogia-brasil/issues/342).

## Cuidados daqui
- **Anápolis já foi Santana das Antas**, ligada a Meia Ponte, que é a Pirenópolis de hoje. Para antes de 1883, procure lá.
- **Outras cidades se chamaram Anápolis:** [Simão Dias, em Sergipe](sergipe.md), de 1912 até o fim de 1943, e Analândia, em São Paulo. Confira o estado antes de ligar o papel à família.

## Falta escrever
- Arquivo Histórico Estadual, em Goiânia: endereço e regras. Veja a [lista do CONARQ](https://www.gov.br/conarq/pt-br/servicos-1/consulta-as-entidades-custodiadoras-de-acervos-arquivisticos-cadastradas/entidades-custodiadoras-no-estado-de-goias).
- Livros de igreja e as outras cidades. É de Goiás? Uma linha já ajuda.

---
Não ponha nome de família, código de ficha nem imagem de documento.
