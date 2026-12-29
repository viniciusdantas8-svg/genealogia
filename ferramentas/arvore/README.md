# Árvore da família em uma página só

Este programa junta os seus dados em um arquivo HTML. O arquivo abre em qualquer navegador, sem internet e sem instalar nada.

A página tem quatro jeitos de ver a família:

- **Leque**: a pessoa de onde a árvore parte fica no meio, e os antepassados abrem em volta.
- **Árvore**: caixas ligadas por linhas, com irmãos e outros casamentos.
- **Datas**: uma linha para cada vida. Dá para escolher um ano e ver quem estava vivo.
- **Mapa**: onde cada pessoa nasceu, viveu e morreu.

Tem também abas de histórias, dúvidas, documentos, ano a ano e resumo.

## Monte o exemplo

Você precisa do Python 3.9 ou mais novo. Na pasta principal do repositório:

```sh
python3 ferramentas/arvore/monta.py exemplo/arvore/dados
```

O arquivo sai em `exemplo/arvore/arvore.html`. Abra com dois cliques. A família do exemplo é inventada.

## Monte a sua família

1. Crie a pasta `minha-familia/arvore/dados`. O git ignora tudo o que está em `minha-familia`.
2. Ponha nela o arquivo `pessoas.json`. Os outros arquivos são opcionais.
3. Se tiver fotos dos documentos, ponha numa pasta `fotos`, ao lado de `dados`.
4. Rode:

```sh
python3 ferramentas/arvore/monta.py minha-familia/arvore/dados
```

Você também pode dizer os três caminhos, nesta ordem: dados, fotos e arquivo de saída.

```sh
python3 ferramentas/arvore/monta.py minha-familia/arvore/dados minha-familia/arvore/fotos minha-familia/arvore/arvore.html
```

O programa nunca muda os seus dados. O que estiver fora do formato é pulado, e um aviso aparece na tela. Leia os avisos.

## Quem está vivo

A página protege quem está vivo:

- Marque a pessoa com `"vivo": true`.
- De quem está vivo, só o nome, o sexo e os irmãos entram na página. Irmão vivo também só leva nome e sexo. Datas, lugares, fatos e textos da ficha ficam de fora.
- O papel dessa pessoa nos documentos também sai, com um aviso. O documento fica. Se for o registro de nascimento dela, a data continua à vista: o melhor é não incluir esse documento.
- Se não há notícia da morte e a pessoa nasceu há menos de 110 anos, o programa trata como viva e avisa. Em "entre 1900 e 1950", vale o último ano; "depois de 1900" vale como sem data. Se ela já morreu e você não sabe a data, escreva `"morte": {"texto": "Já morreu"}`.
- O mesmo vale para irmãos, tios e outros parentes.

O botão **Esconder vivos** tira os nomes da tela. Mas eles continuam dentro do arquivo. Para mandar a página a alguém, use a opção abaixo.

### Versão sem os nomes dos vivos

```sh
python3 ferramentas/arvore/monta.py minha-familia/arvore/dados --sem-vivos
```

Nesta versão, o nome de quem está vivo vira "Pessoa viva" dentro do próprio arquivo. A troca vale também para histórias, fatos e documentos. O registro de nascimento ou de batismo de quem está vivo não entra. As fotos e os links de outros documentos que citam gente viva também não. Se algum nome sobrar, o programa para e não grava nada.

Antes de mandar o arquivo a alguém, confira o que o programa não sabe ver:

- apelidos que não estão em `outros_nomes`;
- pistas no texto, como "a neta que é médica em tal cidade";
- fatos dos pais com a data de um filho vivo, como "Registra o filho no cartório";
- nomes de vivos escritos dentro da foto de um documento que você não ligou a eles.

## Os números da árvore

Cada pessoa tem uma posição. A pessoa de onde a árvore parte é a 1. O pai de alguém é o número dela vezes 2. A mãe é vezes 2, mais 1.

| Posição | Quem é |
| --- | --- |
| 1 | a pessoa de onde a árvore parte |
| 2 e 3 | pai e mãe |
| 4 e 5 | pai e mãe do pai |
| 6 e 7 | pai e mãe da mãe |
| 8 a 15 | bisavós |

## Os níveis de certeza

| Nível | Quando usar |
| --- | --- |
| `provado` | um registro lido diz o parentesco |
| `certo` | a família conhece a pessoa, mesmo sem papel guardado |
| `provavel` | tudo encaixa, mas nenhum registro diz com todas as letras |
| `familia` | a família conta, e ainda falta registro |
| `pista` | é só uma possibilidade, e não conta como antepassado |

## Os arquivos

### pessoas.json

É o único obrigatório. Só `pos` e `nome` não podem faltar em cada pessoa.

```json
{
  "pessoas": [
    { "pos": 1, "nome": "Clara Sabiá Jequitibá", "sexo": "F", "vivo": true },
    {
      "pos": 8,
      "nome": "Joaquim Jequitibá",
      "sexo": "M",
      "vivo": false,
      "titulo": null,
      "outros_nomes": ["Joaquim Jiquitibá"],
      "id": null,
      "nasc": { "texto": "12/11/1899, em Juiz de Fora", "ano": 1899, "lugar": "juiz-de-fora" },
      "morte": { "texto": "08/07/1968, em São Paulo", "ano": 1968, "lugar": "sao-paulo" },
      "anos": "1899 a 1968",
      "nivel": "provado",
      "passo": {
        "filho_pos": 4,
        "por_que": "O registro de casamento do filho diz o nome do pai.",
        "contra": null,
        "falta": "O registro de óbito.",
        "docs": ["casamento-1956-otavio-e-dalva"]
      },
      "historia": ["Um parágrafo.", "Outro parágrafo."],
      "fatos": [
        { "ano": 1926, "data": "06/02/1926", "texto": "Casa com Benedita Jatobá.", "lugar": "campinas", "docs": ["casamento-1926-joaquim-e-benedita"] }
      ],
      "irmaos": [
        { "nome": "Alípio Jequitibá", "sexo": "M", "anos": "1896 a 1950", "nivel": "provado" }
      ],
      "pares": [],
      "irmaos_e_filhos": [],
      "duvidas": ["Uma pergunta que ainda está aberta."],
      "alerta": null
    }
  ],
  "descartados": [
    { "nome": "Raul Jatobá", "papel": "pai de Gaspar", "situacao": "nome trocado", "motivo": "O índice trocou uma letra.", "docs": [] }
  ]
}
```

O que cada campo quer dizer:

- `titulo`: vem antes do nome, como "Padre" ou "Capitão".
- `id`: o código da pessoa no FamilySearch, se houver. Vira um link na ficha.
- `lugar` e `docs`: usam o `slug` do lugar e do documento. Slug é um apelido curto, sem espaço e sem acento.
- `anos`: o resumo que aparece embaixo do nome. Formas que a página entende: `1901 a 1980`, `cerca de 1901 a 1980`, `nasceu em 1901`, `morreu em 1950`, `batizado em 1890`, `batizado em 1868, morreu em 1940`, `citado em 1900`, `1901, morreu bebê`. A data tem dúvida? Escreva a dúvida: `cerca de 1901`, `morreu antes de 1950`, `nasceu em 1901, morreu antes de 1950`, `cerca de 1901, morreu por volta de 1950`.
- `passo`: a prova da ligação entre a pessoa e o filho ou a filha. `por_que` diz como se sabe. `contra` diz o que pesa contra. `falta` diz o que procurar.
- `fatos`: escreva no presente e comece pelo verbo, como "Nasce em", "É batizado em", "Casa com", "Mora em", "Vai para", "Morre em". As Datas e o Mapa usam essas palavras.
- `conjuge` e `filhos`: só na posição 1. Listas com `nome`, `sexo` e `vivo`. Aparecem na vista Árvore.
- `irmaos`: os irmãos da pessoa. Campos: `nome`, `sexo`, `vivo`, `anos`, `nivel`, `nota` e `filhos`. Meio-irmão leva `"lado": "pai"` ou `"lado": "mae"`. Em `par`, ponha o nome da outra mãe ou do outro pai, igual ao que está em `pares`.
- `pares`: outras pessoas com quem o antepassado teve filhos. Campos: `nome`, `sexo`, `anos`, `nivel`, `por_que`, `contra`, `falta` e `historia`.
- `irmaos_e_filhos`: outros parentes que só aparecem na ficha. Campos: `nome`, `relacao` e `nota`.
- `alerta`: um recado curto que aparece no alto da ficha.
- `mesmo_que`: número da posição canônica quando a mesma pessoa aparece em dois ramos (implexo, como casamento entre primos). A ascendência fica na posição canônica, sem precisar duplicar os pais nem as gerações acima, e cada posição mantém a prova do seu próprio `passo`.
- `descartados`: quem já foi procurado e não era da família. Evita refazer a mesma busca.

### documentos.json

```json
{
  "documentos": [
    {
      "slug": "batismo-1899-joaquim",
      "titulo": "Batismo de Joaquim Jequitibá",
      "data": "24/12/1899",
      "ano": 1899,
      "tipo": "batismo",
      "lugar": "juiz-de-fora",
      "foto": null,
      "link": null,
      "transcricao": "O que está escrito no papel, com a escrita da época.",
      "explicacao": "O que o papel quer dizer, em palavras de hoje.",
      "papeis": [
        { "pos": 8, "papel": "o batizado" },
        { "nome": "Alípio Pau-Brasil", "papel": "padrinho" }
      ],
      "lido": "foto"
    }
  ]
}
```

- `foto`: o nome do arquivo na pasta de fotos (JPG, PNG ou WebP), ou `null`. A página funciona sem foto nenhuma.
- `papeis`: quem aparece no documento. Use `pos` para quem está na árvore e `nome` para os outros.
- `lido`: como o papel foi lido. Vale `foto` (a imagem do original), `resumo` (o índice de um site), `transcricao` ou `jornal`.
- `tipo`: por exemplo batismo, casamento, óbito, nascimento, certidão, inventário, testamento, jornal, imigração, passaporte, carta, escritura.

### lugares.json

```json
{
  "lugares": [
    { "slug": "juiz-de-fora", "nome": "Juiz de Fora", "regiao": "Minas Gerais", "lat": -21.7609, "lon": -43.3502, "nota": null }
  ]
}
```

- `regiao`: o estado, no Brasil, ou o país, fora dele. É por ela que o mapa junta as cidades.
- `lat` e `lon`: a posição no mapa. Sul e oeste levam sinal de menos.
- `nota`: se tiver a palavra "aproximado", o mapa mostra o lugar com um círculo tracejado.

### historias.json

Opcional. Sem ele, a aba Histórias não aparece.

```json
{
  "historias": [
    {
      "slug": "a-viagem-de-lucas",
      "titulo": "A viagem de Lucas Aroeira",
      "resumo": "Uma frase sobre a história.",
      "anos": "1908 a 1927",
      "lugar": "Vicenza e Caxias do Sul",
      "quem": [[14, "o menino"], [28, "o pai"]],
      "liga": [14, 28],
      "blocos": [
        { "t": "cap", "data": "1908", "tit": "O navio" },
        { "t": "p", "x": ["Um parágrafo com um [[chegada-1908-familia-aroeira|link para um papel]]."] }
      ],
      "firme": ["O que está provado."],
      "lado": ["O que é só versão ou lembrança."],
      "falta": ["O que falta achar."],
      "fontes": ["De onde veio."]
    }
  ]
}
```

O botão "Copiar para o WhatsApp" leva a história inteira como texto, com negrito e itálico do WhatsApp, o que ainda não é certo e as fontes. Os links viram texto comum e as fotos ficam de fora. Com "Esconder vivos" ligado, o texto copiado também sai sem os nomes.

`quem` diz quem aparece no alto da história. `liga` diz em que fichas ela aparece.

Tipos de bloco:

| `t` | O que é | Campos |
| --- | --- | --- |
| `cap` | começo de uma parte | `data`, `sub`, `tit` |
| `p` | parágrafos | `x` (lista) |
| `cita` | trecho de um papel | `x` (lista), `de`, `doc` |
| `saiba` | explicação à parte | `tit`, `x` (lista) |
| `papel` | fotos de documentos | `docs` (lista) |
| `linha` | linha do tempo | `nomes` (lista), `l` com `data`, `h` (número do nome na lista), `x`, `como`, `duv`, `fraco` |
| `candidatos` | pessoas que podem ser a mesma | `l` com `n` (nome), `f` (frase), `x` (texto), `v` (conclusão) |
| `conta` | uma lista de valores | `tit`, `l` com pares `["texto", "valor"]`, `f` (frases) |

### familia.json

Opcional. Sem ele, valem os padrões.

```json
{
  "titulo": "Família Jequitibá",
  "ramos": { "4": { "nome": "Jequitibá e Jatobá" } },
  "fora": [10],
  "nomes_curtos": { "17": "Firmina" },
  "outra_arvore": { "arquivo": "arvore-de-sangue.html", "nome": "Família de sangue" }
}
```

- `titulo`: o nome da página. O padrão é "Nossa família".
- `ramos`: o nome de cada um dos quatro lados, nas posições 4, 5, 6 e 7. O padrão é o sobrenome.
- `fora`: posições que a família pediu para não pesquisar. Elas ficam em branco, e quem viria acima delas também não entra.
- `nomes_curtos`: um nome menor, para quando o espaço é pouco.
- `outra_arvore`: um botão no alto que abre outra página da mesma pasta. Veja abaixo.

### Família inteira ou um lado só

No alto da página há uma caixa de escolha: **Família inteira**, **Só o lado do pai** ou **Só o lado da mãe**. Ela aparece sozinha, quando o pai ou a mãe da posição 1 tem pelo menos um dos pais na árvore. A escolha fica guardada no navegador.

No lado da mãe, por exemplo:

- ela passa a ser a pessoa de baixo, e os graus (pais, avós, bisavós) são contados a partir dela;
- os filhos dela ficam na linha seguinte. Se teve filhos com mais de uma pessoa, cada casamento ganha a sua linha, com "com Fulano" em cima. Meio-irmão que é só do lado do pai fica de fora;
- ninguém do lado do pai aparece: nem na árvore, nem nas datas, nem no mapa, nem nos documentos;
- ficam as histórias que têm alguém deste lado em `quem` ou em `liga`, com os papéis que elas citam. Uma história que junta os dois lados aparece nos dois, com o texto inteiro.

**A família de um meio-irmão.** Quem está na posição 1 tem um irmão só por parte de mãe (ou só de pai)? Ponha na ficha dele, em `irmaos`, o outro lado dele: o pai e os avós que não são da posição 1. Cada um leva a posição que teria na árvore do irmão (2 é o pai dele, 3 a mãe, 4 e 5 os pais do pai, e assim por diante). A caixa ganha a opção **Família de (nome do irmão)**: ele embaixo, o lado em comum como já estava, e o outro lado dele ao lado.

```json
{ "nome": "Davi Sabiá Cedro", "sexo": "M", "vivo": true, "lado": "mae", "par": "Hugo Cedro",
  "outro_lado": [
    { "pos": 2, "nome": "Hugo Cedro", "sexo": "M", "vivo": true },
    { "pos": 4, "nome": "Abel Cedro", "sexo": "M", "anos": "1925 a 1990", "nota": "Era ferreiro." },
    { "pos": 5, "nome": "Rute Peroba", "sexo": "F", "anos": "1930 a 2001" }
  ] }
```

Em `outro_lado` cabem `pos`, `nome`, `sexo`, `vivo`, `anos`, `nivel` e `nota`. É uma ficha curta, sem papéis: entra como memória da família. De quem está vivo ficam só o nome e o sexo.

O título vira "Título: lado da mãe". Para escolher outro, ponha no `familia.json`:

```json
"lados": { "pai": "Família Jequitibá", "mae": "Família Aroeira" }
```

#### Quem tem dois casais de pais

Foi criado por um casal e nasceu de outro? Faça duas páginas, uma para cada família, com um botão que leva de uma para a outra.

1. Copie a pasta `dados` com outro nome, como `dados-de-sangue`.
2. Na cópia, troque os pais dessa pessoa e todos acima deles. O pai fica na posição 2N e a mãe na 2N+1. Confira os documentos e as histórias: cada lado tem as próprias provas.
3. No `familia.json` de cada pasta, ponha em `outra_arvore` o nome do arquivo da outra página.
4. Monte as duas na mesma pasta:

```sh
python3 ferramentas/arvore/monta.py minha-familia/arvore/dados minha-familia/arvore/fotos minha-familia/arvore/arvore.html
python3 ferramentas/arvore/monta.py minha-familia/arvore/dados-de-sangue minha-familia/arvore/fotos minha-familia/arvore/arvore-de-sangue.html
```

Exemplo inventado: Rita Curió nasceu de Serafina Imbuia e foi criada por Bento e Joana Jatobá. Uma página sobe pelos Jatobá, a outra pelos Imbuia.

Com `--sem-vivos`, o botão procura o arquivo com `-sem-vivos` no fim, como `arvore-de-sangue-sem-vivos.html`. Assim a página sem os nomes nunca leva para a que tem. Para o botão funcionar, mande os dois arquivos juntos. Antes de mostrar a alguém, pergunte à família: essa história pode ainda não ter sido contada.

Ideia de [rodrigoleonessa](https://github.com/rodrigoleonessa), na [issue 68](https://github.com/jotage0410/genealogia-brasil/issues/68).

## Tamanho do arquivo

As fotos vão dentro da página. Se o arquivo passar de 15 MB, o programa tenta encolher as fotos usando o que estiver instalado no computador: `sips` (no macOS), `magick` ou `convert` (ImageMagick) ou `ffmpeg`. Se nenhum deles estiver disponível, ele avisa e deixa as fotos no tamanho original. Nesse caso, encolha as fotos antes.

## Salvar como imagem

O botão **Salvar imagem**, na barra de baixo, guarda um PNG grande do que está na tela: o mesmo jeito de ver, o mesmo zoom, os mesmos ramos abertos. A legenda vai junto se estiver aberta. Os botões não vão. Para a árvore inteira, clique antes em **Tudo**.

A imagem é feita no próprio navegador, sem internet. Os nomes de quem está vivo saem nela se estiverem à mostra. Vai mandar para alguém? Clique antes em **Esconder vivos**: o nome do arquivo ganha `sem-vivos`.

## Impressão e PDF

A página traz folhas de estilo de impressão (`@media print`) e botões "Imprimir" na ficha da pessoa, no documento aberto e nas abas Histórias, Dúvidas e Resumo. Para gerar um caderno em PDF para a família, abra o que deseja imprimir e use o imprimir do navegador escolhendo "Salvar como PDF".

## Testes

```sh
python3 ferramentas/arvore/teste_monta.py
```

O teste da página abre um navegador de verdade e precisa do Node e do Playwright:

```sh
npm install playwright
npx playwright install chromium
node ferramentas/arvore/testes/testa.mjs
```

Se o Playwright estiver em outra pasta, use `PLAYWRIGHT_DIR` para dizer onde está a pasta `node_modules`. Para usar um Chrome que você já tem, use `CHROME_PATH`. Com `--telas PASTA`, o teste guarda fotos das telas.

## O mapa

O contorno dos países, as divisas e os estados vêm do [Natural Earth](https://www.naturalearthdata.com), que é de domínio público. Obrigado a quem faz esse trabalho.

O desenho já está pronto em `js/1a-geo.js`. Só precisa refazer se quiser mudar o detalhe do mapa. O programa é `ferramentas/geo.mjs`, e o começo dele diz quais arquivos baixar.
