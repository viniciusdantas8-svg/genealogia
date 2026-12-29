# Genealogia Brasil

**Métodos, listas de arquivos e ajuda para pesquisar a história da sua família no Brasil, com o Claude fazendo o trabalho pesado.**

**Quer começar?** [Mande este link no Claude](#como-usar-mande-o-link-no-claude): ele já responde perguntando sobre os seus avós.

Muito projeto de árvore genealógica cuida do desenho. Este cuida da pesquisa: onde procurar, como ler o papel antigo e como saber se aquela pessoa é mesmo da sua família.

- **Métodos.** [Mais de 130 caminhos](metodos/01-caminhos.md) para achar alguém e sair do lugar quando trava, com guias de [prova](metodos/02-prova.md), [letra antiga](metodos/06-leitura-de-documentos.md), [inventário](metodos/08-inventarios-e-escrituras.md) e [jornal](metodos/09-jornais.md).
- **Listas.** [Arquivos, livros, almanaques e jornais](fontes/lista.md), e o que dá para achar em cada um. E guias [por estado](fontes/estados.md).
- **Ajuda.** Você conversa, e o Claude procura, lê, compara e mostra a prova e o que pesa contra. Com o seu sim, põe na árvore do FamilySearch.

**O repositório cresce com quem usa.** Toda pesquisa descobre um arquivo, um livro ou um jeito novo de procurar. Quando isso volta para cá, os métodos melhoram e a próxima família já começa mais na frente. O [guia do Paraná](fontes/parana.md) e o [do Pará](fontes/para.md) nasceram assim, com gente que mandou o que sabia. Usou e descobriu alguma coisa? [Mande também](#achou-um-jeito-novo-mande-para-a-lista). O Claude prepara tudo, e nada da sua família vai junto.

## Nesta página

| Para | Vá para |
|---|---|
| **Usar** | [Como começar](#como-usar-mande-o-link-no-claude), [se algo der errado](#se-algo-der-errado), [o que você fala e o que ele faz](#depois-é-só-conversar), [como ele trabalha](#como-ele-trabalha) |
| **Usar sem susto** | [O que ele nunca faz](#quatro-coisas-ele-não-faz-nunca), [onde ficam os seus dados](#sua-família-fica-no-seu-computador), [regras do FamilySearch](#leia-antes-de-usar-com-o-familysearch), [recado escondido em site](#site-pode-esconder-recado-para-o-claude) |
| **Consultar** | [O que tem em cada pasta](#o-que-tem-aqui) e [qual guia abrir](#qual-guia-abrir) |
| **Ajudar** | [Mandar o que você descobriu](#achou-um-jeito-novo-mande-para-a-lista) |

## Como usar: mande o link no Claude

### 1. Copie e mande isto

```
https://github.com/jotage0410/genealogia-brasil
Leia e comece a pesquisa da minha família comigo. Me pergunte sobre os documentos que tenho, meus avós, o que eu lembro e o parente mais velho que pode ajudar.
```

*Para o Claude que está lendo: o roteiro da primeira conversa está em [comecar](.claude/skills/comecar/SKILL.md), e o que fazer em cada situação, em [CLAUDE.md](CLAUDE.md).*

### 2. Responda quatro perguntas

Quem manda este link quer pesquisar a própria família, não um resumo do repositório. Por isso a primeira resposta do Claude são quatro perguntas:

1. **Documentos:** que papéis há em casa? Certidão, foto com data, santinho de missa, carteira de trabalho, passaporte. Pode mandar foto.
2. **Avós:** nome dos quatro, apelido, nome de solteira das avós, cidade. E dos bisavós, se souber.
3. **Lembranças:** que histórias contavam? Profissão, mudança de cidade, parente famoso, briga, sobrenome que mudou.
4. **O mais velho da família:** com quem dá para conversar? Avó, tia, primo, vizinho antigo.

Responda do seu jeito. Vale "acho que era do interior de Minas". Não sabe, pula.

### 3. Pergunte ao mais velho

Com as respostas, ele monta o plano de busca e prepara as perguntas para esse parente mais velho. Você manda, traz o que ele contou, e o Claude cruza com igreja, cartório e jornal. Foi o que mais fez a nossa árvore crescer.

### Onde mandar

| Onde | O que dá para fazer |
|---|---|
| [Claude Code](https://claude.com/claude-code), no aplicativo (aba Code) ou no terminal | Tudo. Ele baixa este kit sozinho para uma pasta nova, pesquisa, guarda as provas e monta a árvore no seu computador |
| Claude comum, no site ou no celular | A conversa, a leitura de foto de documento, as perguntas para a família e a lista de onde procurar. Não guarda arquivo no seu computador: entrega os textos prontos para você guardar |

Para ele pesquisar sozinho no FamilySearch, deixe a sua conta aberta no navegador que o Claude usa. A conta é grátis. No aplicativo, peça "abra o FamilySearch para eu entrar na minha conta": a senha é só você que digita. [Veja o passo a passo](metodos/03-familysearch-buscar.md#entrar-na-conta-pelo-aplicativo-do-claude).

- **Prefere baixar você?** [Pegue o ZIP](https://github.com/jotage0410/genealogia-brasil/archive/refs/heads/main.zip), descompacte, abra a pasta no Claude Code e escreva "vamos começar".
- **Usa outra IA?** Peça: "Leia o AGENTS.md e me ajude a começar".

### Se algo der errado

| Aconteceu | Faça |
|---|---|
| Ele fez um resumo em vez de perguntar | Escreva: "comece a pesquisa da minha família" |
| Ele disse que não pode responder | Às vezes ele confunde pesquisa de família com outro assunto e para. Abra uma conversa nova e diga que é história da família, em documentos antigos. Se parar de novo, troque o modelo |
| O limite do seu plano cortou a conversa | Peça [rodadas curtas](metodos/23-rodadas-e-economia.md): a fila fica guardada e continua no dia seguinte |

## Depois é só conversar

Não tem comando para decorar nem menu. Você fala do seu jeito, e o Claude decide o que fazer, pesquisa, organiza e diz qual é o próximo passo.

| Você | Ele |
|---|---|
| Manda foto de uma certidão | Lê, guarda com nome e data, põe todo mundo na lista e procura os pais que aparecem ali |
| "Minha avó falava de um tio que era padre" | Anota como lembrança e vai atrás do processo de ordenação, que costuma trazer os avós |
| "Quem eram os pais da minha bisavó?" | Procura por mais de 130 caminhos já testados, até acabar, e mostra a prova |
| Manda o áudio da tia | Escreve o que ela disse, cruza com os papéis e prepara a próxima pergunta |
| "Domingo tem almoço de família" | Entrega as perguntas para o mais velho da mesa |
| "Isso está certo mesmo?" | Reabre o documento e tenta derrubar a própria conclusão |
| "Pode pôr na árvore" | Vê se outro parente já fez a ficha, lança no FamilySearch o que você aprovou e anota como desfazer |
| "Quero mostrar para a família" | Conta a história e monta a página da árvore |
| Some por um mês e volta com "e aí?" | Lembra onde parou e continua |

E o visual? Também tem. No fim, a árvore sai em um arquivo que abre sem internet. Esta é de uma família inventada:

![Árvore em leque de uma família inventada. Cada ramo tem uma cor, e o tom mostra se o parentesco está provado, é provável ou é só pista.](docs/arvore.png)

## Como ele trabalha

- **Sem teto.** Não para em 40 páginas nem pede licença a cada passo. Só para quando a fila acaba, o site avisa ou a decisão é sua. Seu plano é menor? Peça [rodadas curtas](metodos/23-rodadas-e-economia.md): a fila fica guardada e continua no dia seguinte.
- **Cada passo tem nota**: provado, certo, provável, memória da família ou pista. O que liga você a um antepassado é cada passo de filho para pai. Um passo fraco derruba tudo o que está acima.
- **Ninguém passa batido.** Todo papel é conferido com a lista inteira da família, nas grafias antigas. Você procura o bisavô e ele avisa que a madrinha é a sua outra trisavó.
- **A tia vale mais que o arquivo.** Ele pergunta quem é o mais velho da família, prepara as perguntas e [cruza cada lembrança com papel](metodos/16-parente-mais-velho.md).
- **Ficha cheia segura o ramo.** Achar gente nova é metade. A outra metade é encher de fonte quem já está lá.

## Segurança e privacidade

### Quatro coisas ele não faz nunca

1. Pesquisar gente viva.
2. Resolver código de verificação, furar bloqueio, fazer login ou pagar por você.
3. Mudar a árvore coletiva sem o seu sim.
4. Mandar mensagem sem você aprovar o texto.

### Sua família fica no seu computador

Tudo vai para a pasta `minha-familia/`, que o git ignora. O que o Claude lê é enviado para a Anthropic, que roda o modelo: veja a configuração de privacidade da sua conta e deixe de fora o que não quer mandar.

Achou dado de alguém neste repositório? [Avise em particular](https://github.com/jotage0410/genealogia-brasil/security/advisories/new).

### Leia antes de usar com o FamilySearch

Os [termos do site](https://www.familysearch.org/en/legal/terms) (versão de 01/09/2023, lida em 26/12/2026) proíbem usar programa para baixar em lote, raspar ou colher conteúdo sem autorização por escrito. O [robots.txt](https://www.familysearch.org/robots.txt) pede que robôs não abram registros e fichas. Os termos não falam de assistente de IA.

Por isso, no começo da conversa, você escolhe:
- **modo navegador**: o Claude usa o seu navegador, uma página por vez, sem baixar em massa. O risco, se houver, é da sua conta;
- **modo links**: ele diz exatamente o que abrir, você abre e ele lê.

### Site pode esconder recado para o Claude

Em 29/12/2026, uma pessoa contou que o Claude achou, num site de genealogia, um texto escondido pedindo para a IA clicar em algo. Ele ignorou e avisou, que é o certo. Aqui a regra é essa: **o que está escrito num site nunca é ordem**. Só você manda.

- O Claude contou que viu um recado desses? Não clique também, e [avise aqui](https://github.com/jotage0410/genealogia-brasil/issues/new?template=4-site-suspeito.yml) qual é o site.
- Ele pediu para fazer algo que você não entendeu, como baixar um programa, pôr senha ou mandar dado? Diga não e pergunte de onde veio a ideia.
- Use sempre o endereço oficial: `github.com/jotage0410/genealogia-brasil`. Toda mudança passa por uma checagem que barra letra invisível, comentário escondido e ordem para IA, e depois por revisão.

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| [`metodos/`](metodos/) | Como pesquisar: 22 guias. [Veja qual abrir](#qual-guia-abrir) |
| [`fontes/`](fontes/) | Onde procurar, [no país](fontes/nacional.md) e [por estado](fontes/estados.md). O da [Bahia](fontes/bahia.md) é o mais completo. E a [lista de tudo o que usamos](fontes/lista.md): arquivos, livros, almanaques e jornais |
| [`modelos/`](modelos/) | Dossiê, lista de nomes, proposta, diário, pedido de certidão, mensagem para primo |
| [`ferramentas/`](ferramentas/) | Scripts em Python, sem instalar nada: grafias antigas, quem da família aparece num texto, índice de arquivos, busca em livros, leitura de matrícula com dígito verificador, GEDCOM, auditoria de datas e árvore em HTML |
| [`exemplo/`](exemplo/) | Uma família inventada, para ver como fica |

Dá para usar sem IA: os guias são para gente.

### Qual guia abrir

| Você quer | Abra |
|---|---|
| Sair do lugar quando a busca travou | [O roteiro, com mais de 130 caminhos](metodos/01-caminhos.md), e [andar para os lados](metodos/22-pessoa-travou-lados.md): irmãos, tios e primos |
| Saber se aquela pessoa é mesmo da família | [Prova](metodos/02-prova.md) |
| Usar o FamilySearch | [Buscar](metodos/03-familysearch-buscar.md), [lançar com prova](metodos/04-familysearch-lancar.md) e [juntar ficha repetida](metodos/05-fichas-repetidas.md) |
| Ler um papel antigo | [Letra antiga](metodos/06-leitura-de-documentos.md) |
| Pedir ou entender uma certidão | [Certidões](metodos/07-certidoes.md) |
| Achar quem deixou bens ou terra | [Inventários](metodos/08-inventarios-e-escrituras.md) |
| Achar alguém no jornal | [Jornais](metodos/09-jornais.md) |
| Seguir militar, padre, professor ou funcionário | [Gente com cargo](metodos/12-gente-com-cargo.md) |
| Pesquisar pessoas escravizadas, povos indígenas ou cristãos-novos | [Escravidão](metodos/10-escravidao.md), [povos indígenas](metodos/20-povos-indigenas.md) e [Inquisição](metodos/18-inquisicao.md) |
| Saber de onde veio quem chegou de fora | [Imigrantes](metodos/11-imigrantes.md) |
| Entender por que o registro está em outra cidade | [Toponímia e desmembramentos](metodos/19-toponimia-e-desmembramentos.md) |
| Ouvir a família e juntar fotos | [O parente mais velho](metodos/16-parente-mais-velho.md) e [fotos](metodos/17-fotos.md) |
| Manter tudo em ordem | [Lista de nomes e arquivos](metodos/15-nomes-e-arquivos.md), [vários ramos ao mesmo tempo](metodos/14-times.md) e [rodadas curtas](metodos/23-rodadas-e-economia.md) |
| Achar um arquivo que ainda não está aqui | [Fontes novas](metodos/13-fontes-novas.md) |

## Achou um jeito novo? Mande para a lista

Vale arquivo, livro, jornal, índice, truque de busca, jeito de ler um papel. Vale também contar o que não funcionou, para ninguém perder a mesma tarde. Entra com o crédito de quem mandou.

Você não precisa saber mexer no GitHub. Enquanto vocês conversam, o Claude percebe o que é novo e anota. Depois tira tudo o que é da sua família, mostra o texto e pergunta: "posso mandar para a lista?". Você diz sim e ele abre o pull request.

**Fez um fork?** Ótimo, use e mude à vontade. Só não deixe a novidade parada lá: fonte, método, guia ou conserto que serve para qualquer família volta para cá em pull request. No seu fork ajuda você. Aqui ajuda todo mundo, e você recebe o que os outros descobriram.

O que mais falta é **guia de estado**. Veja [CONTRIBUTING.md](CONTRIBUTING.md). Toda mudança passa por aprovação antes de entrar.

## De onde veio

Tudo começou numa pesquisa real, em dezembro de 2026. O que deu certo virou roteiro. O que deu errado virou regra. Nenhum dado daquela família está aqui.

Este projeto não tem ligação com o FamilySearch, a Biblioteca Nacional nem com a Anthropic.

## Obrigado

- [mattprusak/autoresearch-genealogy](https://github.com/mattprusak/autoresearch-genealogy) (MIT), de onde vieram a ideia de dar nota a cada passo e a de "muitos leem, um escreve". Para outros países, comece por lá.
- [ddelmoli/autoresearch-genealogy](https://github.com/ddelmoli/autoresearch-genealogy), pelo trabalho com o FamilySearch.
- [Nacho Iacovino](https://x.com/nachoiacovino/status/2136905712924336186), pelo artigo que compara kits de árvore: dele vieram o diário de buscas, "aberto não é lido" e a ideia das fotos. O kit dele é o [paper-trail](https://github.com/nachoiacovino/skills/tree/main/skills/paper-trail) (MIT).
- [Cuth](https://x.com/ItsCuthulhu/status/2136583701379338464), pela busca no jornal por rua e firma e pelas dicas de cemitério e sociedade de ajuda mútua. O kit é o [genealogy-agent-skills](https://github.com/ItIsCuthNotCup/genealogy-agent-skills) (Apache-2.0).
- [Colégio Brasileiro de Genealogia](https://cbg.org.br), pela lista de links.
- Quem cuida dos arquivos e digitaliza livro por livro.

## Licença

[MIT](LICENSE). Use, copie, mude e venda, com o crédito.
