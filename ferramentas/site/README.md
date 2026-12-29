# O site da família

Este programa junta tudo o que está em `minha-familia/` em um site. É um arquivo HTML só: abre com dois cliques, sem internet e sem instalar nada.

![O início do site de uma família inventada: o mapa com os caminhos de Portugal e da Itália até o Brasil, a árvore de casais, a ficha de uma pessoa e a tela do celular.](../../docs/site.png)

A página da [árvore](../arvore/README.md) mostra quem é filho de quem. O site mostra a pesquisa inteira, e abre a página da árvore pelo botão **Leque**.

| Parte | O que mostra |
|---|---|
| **Início** | O mapa com os anos passando, quem já tem nome, o que fazer agora, as datas do mês e os papéis que chegaram por último |
| **Árvore** | Um cartão para cada casal, com a árvore deitada ou em pé. Dá para arrastar, aproximar, abrir gerações, começar de outra pessoa e imprimir tudo em uma folha |
| **Pessoas** | Todo mundo: quem está na árvore, os parentes e quem só aparece nos papéis. Cada um tem ficha, com resumo da vida, família, linha do tempo, papéis, mapa e o que falta. A ficha também sai no papel |
| **Mapa** | Onde cada um esteve, e quem mudou de cidade |
| **Tempo** | Nascimentos, casamentos, mortes e papéis, década por década |
| **Papéis** | As fotos e os textos. A busca olha dentro da transcrição e perdoa a grafia antiga |
| **Pesquisa** | O que falta achar, onde já foi procurado, até quando não deu em nada, e quem já se viu que não é da família |
| **Histórias** | As que já foram escritas, e quem já tem datas e papéis para uma |

## Veja o exemplo

Você precisa do Python 3.9 ou mais novo. Na pasta principal do repositório:

```sh
python3 ferramentas/site/monta_site.py --casa exemplo --abrir
```

O arquivo sai em `exemplo/site.html`. A família é inventada.

## Monte o da sua família

```sh
python3 ferramentas/site/monta_site.py --abrir
```

O arquivo sai em `minha-familia/site.html`, uma pasta que o git ignora. Achou papel novo? Rode de novo.

**Serve desde o primeiro dia.** Basta a lista de nomes. O resto aparece conforme a pesquisa anda:

| Arquivo em `minha-familia/` | O que entra no site |
|---|---|
| `nomes.csv` | As pessoas, com datas, lugares e parentesco |
| `arvore/dados/` | A árvore, o nível de cada passo, o que pesa contra, os documentos e as histórias |
| `arquivos.csv` e `evidencias/` | Os papéis guardados. A transcrição é o `.txt` ou `.md` com o mesmo nome, ao lado da foto |
| `buscas.csv` | Onde já foi procurado e o que ficou pela metade |

A mesma pessoa ou o mesmo papel em dois arquivos aparece uma vez só. O programa não muda nada na pasta e não acessa a internet. Leia os avisos no fim: eles dizem o que ficou de fora e por quê.

## Dois visuais

O botão no alto, ou **Mais** no celular, troca na hora:

- **Claro**: cartões brancos e árvore de casais, parecido com os sites de árvore mais usados, como o FamilySearch. É o que abre primeiro.
- **Caderno**: papel branco e tinta azul, igual à página da árvore.

O navegador lembra a sua escolha. Este projeto não tem ligação com o FamilySearch.

## Quem está vivo

Vale a mesma regra da árvore, com o mesmo código: de quem está vivo entram só o nome e o sexo, sem ficha. Quem está só na lista de nomes e pode estar vivo fica de fora com os papéis dele, e o programa avisa. "Entre 1900 e 1950" vale 1950. O botão que copia a ficha para o WhatsApp também deixa de fora as frases com nome de gente viva.

Mesmo assim, `site.html` é para o seu computador: tem dados da família, e as fotos dos papéis guardados continuam na pasta, fora do arquivo.

### Para mandar a parentes

```sh
python3 ferramentas/site/monta_site.py --sem-vivos
```

Sai `site-sem-vivos.html`, um arquivo só, com as fotos dentro:

- O nome de quem está vivo vira "Pessoa viva", também nos textos. Se algum sobrar, o programa para e não grava.
- Entram só a árvore, os documentos e as histórias que a página da árvore já conferiu. A lista de nomes, o índice de papéis e o diário de buscas ficam de fora, porque são anotações da pesquisa.
- No lugar de "O que fazer agora", os parentes leem "Você tem algum destes papéis?".

Antes de mandar, confira o que o programa não sabe ver: apelidos e pistas no texto, como "a neta que é médica". Não ponha em site aberto.

## Para quem vai mexer no código

Não há nada para instalar nem para compilar.

| Arquivo | O que faz |
|---|---|
| `reune.py` | Lê a pasta e junta pessoas, papéis, lugares e buscas, sem repetir |
| `monta_site.py` | Põe dados, visual e código em um HTML só |
| `estilo.css` | O visual. O Caderno só troca as cores e os enfeites, no fim do arquivo |
| `js/` | Um arquivo por parte do site. `1-base.js` tem o que todas usam |

O resto vem dos scripts que já existem: `monta.py` decide quem está vivo e desenha o contorno do mapa, `faltam.py` diz que papel falta e por qual começar, e `lugar.py` dá o ponto de cada município. Lugar que ele não conhece fica no meio do estado ou do país, marcado como aproximado. Texto da família entra na página sempre como texto, nunca como código.

```sh
python3 -m unittest discover -s testes -p "teste_site.py"
```

O teste no navegador monta quatro famílias (a do exemplo, a versão sem os vivos, uma só com a lista de nomes e uma com código no meio dos textos) e passa por todas as páginas, na tela grande e no celular. Precisa do [Playwright](https://playwright.dev):

```sh
node ferramentas/site/testes/testa_site.mjs
```
