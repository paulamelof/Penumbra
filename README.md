# Penumbra

**Disciplina:** Introdução à Inteligência Artificial (IMD3001)  
**Semestre:** 2026.2  
**Professor:** André Fonseca  
**Turma:** T01

## Integrantes do Grupo
* Ana Paula Evangelista Melo Freitas (20250041027)
* Larissa de Araújo Barreto (20240004155)
* Luigson Gesse de Oliveira Pereira (20250031209)
* Maria Helena Varela Kizerlla Guanaes (20250033713)

## Descrição do Projeto

Em um cenário pós-apocalíptico, um agente combina lógica e probabilidade para guardar um abrigo e decidir, em até 6 passos, se a criatura que se aproxima é humano ou monstro. Cada criatura é sorteada e, a cada passo, é revelada uma nova pista, que pode ser genérica, ambígua ou específica. O jogo tem 4 níveis com 3 criaturas cada; a cada nível a névoa aumenta (0, 1, 2 e 3 passos sem pista), e o agente só enxerga a criatura quando ela já está perto da porta. Deixar um monstro entrar ou matar 3 humanos acaba o jogo.

O ambiente fica mais traiçoeiro ao longo da campanha:

  * **Certeza só de perto:** pistas específicas (as que provam o tipo) só aparecem quando a criatura está a 2 passos da porta ou menos. A chance de uma pista ser específica depende da dificuldade (fácil 40%, médio 25%, difícil 15%).
  * **Monstros disfarçados:** nos níveis 3 e 4, as pistas genéricas dos monstros saem com as probabilidades dos humanos.
  * **Humanos doentes (15%):** as pistas ambíguas saem com as probabilidades dos monstros.
  * **Humanos gripados (15%):** os sintomas da gripe (tosse, voz rouca, pele pálida, olhos vermelhos) aparecem primeiro, todos juntos.

O agente é híbrido: regras lógicas cuidam do que é certo (uma pista específica prova o tipo da criatura) e do que se anula (por exemplo, roupa suja explica cheiro forte), e a inferência bayesiana (Naive Bayes) junta as demais pistas numa chance de ser monstro. Ele mata ou deixa entrar assim que essa chance passa da taxa de garantia; se chegar ao 6º passo sem garantia, escolhe a ação de menor custo esperado (deixar um monstro entrar custa 20; matar um humano custa, por padrão, 5).

O estilo de decisão do agente é ajustável por dois parâmetros:

  * **Confiança nas pistas** (0,3 a 1 na interface): o fator de cada pista é elevado à confiança. Com 1,0 o agente acredita totalmente nos fatores do catálogo; abaixo disso, cada pista pesa menos (com 0,7, o sorriso fixo cai de ×15 para ×6,6), como um guarda que desconfia de ser enganado. As específicas continuam provando o tipo.
  * **Custo de matar um humano:** usado na decisão forçada do 6º passo. Quanto maior, menos paranoico o agente.

Na interface eles vêm em personalidades prontas para o guarda:

| Personalidade | Confiança | Custo de matar humano |
|---|---|---|
| Equilibrado | 0,7 | 10 |
| Padrão | 1,0 | 5 |
| Paranoico | 1,0 | 1,5 |
| Ingênuo | 1,0 | 15 |
| Personalizado | escolhida no slider | escolhido no slider |

Cada acerto vale 10 pontos menos o número de passos usados; matar um humano tira 5 pontos e deixar um monstro entrar tira 20. O projeto foi desenvolvido em Python, com pandas (leitura do catálogo e resumo dos experimentos), Streamlit (interface) e pytest (testes).

## Guia de Instalação e Execução

### 1. Instalação das Dependências
Certifique-se de ter o **Python 3.10** ou mais recente instalado. Clone o repositório e instale as bibliotecas listadas no `requirements.txt`:

```bash
# Clone o repositório
git clone https://github.com/paulamelof/Penumbra.git

# Entre na pasta do projeto
cd Penumbra

# (Opcional) Crie e ative um ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instale as dependências
pip install -r requirements.txt
```

### 2. Como Executar

Execute o comando abaixo no terminal, a partir da raiz do projeto, para iniciar o servidor local:

```bash
streamlit run app.py
```

A interface abre em http://localhost:8501 (tema escuro definido em `.streamlit/config.toml`).

  * **Barra lateral:** escolha a dificuldade, o nível inicial, a garantia de matar, a garantia de entrada, a seed (ou clique em **Sortear seed**) e a personalidade do guarda. Ligue ou desligue o **Som** e clique em **Iniciar jogo**. Mudanças na configuração só valem depois de iniciar um novo jogo.
  * **Aba Jogo:** mostra o cenário, a silhueta da criatura, os cards das pistas e o pensamento do agente. Use **Próximo passo**, **Rodar criatura**, **Próxima criatura** e **Próximo nível**, ou ligue o **Automático** (com pausa ajustável entre os passos). A explicação passo a passo do agente e o histórico da partida ficam logo abaixo. No fim do jogo dá para jogar de novo com a mesma seed ou com uma seed nova.
  * **Aba Base de conhecimento:** tabela das características (tipo, lado, probabilidades, fator e o que cada atenuante anula) e as regras de certeza e de anulação.
  * **Aba Experimentos:** simula N criaturas por combinação de nível e dificuldade com a configuração atual e mostra a acurácia por nível, os passos até decidir, a porcentagem de decisões forçadas e uma tabela-resumo com os tipos de erro. Os resultados podem ser baixados em CSV.

### 3. Como Rodar os Testes

```bash
python -m pytest
```

## Estrutura dos Arquivos

  * `data/caracteristicas.csv`: catálogo das 23 características (tipo, lado, probabilidades e qual ambígua cada atenuante anula).
  * `src/modelos.py`: tipos compartilhados entre os módulos (`Caracteristica`, `Percepcao`, `Acao`, `Resultado`).
  * `src/catalogo.py`: lê e valida o CSV com pandas.
  * `src/base_conhecimento.py`: monta as regras de certeza, as regras de anulação e o fator de cada característica a partir do catálogo.
  * `src/ambiente.py`: criatura, passos, névoa, níveis e fim de jogo, e sorteio das pistas (certeza só de perto, disfarce, doentes e gripados).
  * `src/inferencia.py`: regras de certeza e anulação e cálculo da chance (Naive Bayes, com o parâmetro de confiança).
  * `src/agente.py`: decisão do agente (provada, por garantia ou forçada pelo menor custo) e explicação passo a passo.
  * `src/partida.py`: placar, vidas, pontuação e histórico da partida.
  * `src/metricas.py`: simulações (`simular`) e resumo dos experimentos (`resumir`).
  * `tests/`: testes automatizados (pytest).
  * `app.py`: interface em Streamlit.
  * `componentes.py`: tela de jogo (cenário, silhueta, cards das pistas e pensamento do agente).
  * `arte.py`: desenhos em SVG usados na tela.
  * `sons.py` e `assets/sons/`: efeitos sonoros de cada desfecho (monstro abatido, humano entrou, humano morto, monstro entrou e vitória).
  * `.streamlit/config.toml`: tema da interface.
  * `docs/img/`: prints usados neste README.

## Resultados e Demonstração

Os prints abaixo foram feitos com a seed 42, dificuldade média, garantia de matar de 80%, garantia de entrada de 95% e o guarda Ingênuo.

### Uma criatura do nível 2

![Tela de jogo: cenário com névoa, cards das pistas e pensamento da IA](docs/img/jogo-decisao.png)

No nível 2, o primeiro passo fica na névoa e o agente só espera. A partir daí, cada pista multiplica a razão de chances pelo seu fator (×1,80, ×0,30…). No passo 5, a regra de anulação dispara ("perna enfaixada explica anda mancando"): a ambígua deixa de contar e o card aparece como explicada. No 6º passo a chance de monstro é de 14%. Ela não chega à garantia de matar (≥ 80%) nem à de entrada (≤ 5%), então o agente faz a decisão forçada pelo menor custo esperado e deixa a criatura entrar.

### Resultado e histórico da partida

![Resultado da decisão e histórico da partida](docs/img/jogo-resultado-historico.png)

A criatura era humana, e o agente acertou mesmo sem garantia. O histórico mostra o efeito da névoa: no nível 1, sem névoa, o agente decidiu nos passos 2 e 3; no nível 2, só no 6º passo. Os 26 pontos vêm de (10−2) + (10−3) + (10−3) + (10−6).

### Experimentos (300 criaturas por nível e dificuldade)

![Gráficos e tabela-resumo da aba Experimentos](docs/img/experimentos.png)

| Nível | Dificuldade | Acurácia | Passos médios | Provadas | Por garantia | Forçadas | Monstros admitidos | Humanos mortos |
|---|---|---|---|---|---|---|---|---|
| 1 | Fácil | 87,7% | 4,02 | 30,7% | 61,0% | 8,3% | 4 | 33 |
| 1 | Médio | 85,0% | 4,09 | 19,0% | 66,7% | 14,3% | 8 | 37 |
| 1 | Difícil | 83,0% | 4,12 | 11,0% | 70,0% | 19,0% | 9 | 42 |
| 2 | Fácil | 85,0% | 4,64 | 35,0% | 51,0% | 14,0% | 7 | 38 |
| 2 | Médio | 82,0% | 4,72 | 22,0% | 56,3% | 21,7% | 12 | 42 |
| 2 | Difícil | 79,0% | 4,76 | 13,0% | 60,0% | 27,0% | 16 | 47 |
| 3 | Fácil | 78,0% | 5,24 | 46,7% | 31,0% | 22,3% | 30 | 36 |
| 3 | Médio | 68,0% | 5,35 | 28,0% | 36,0% | 36,0% | 44 | 52 |
| 3 | Difícil | 62,0% | 5,41 | 15,3% | 39,0% | 45,7% | 58 | 56 |
| 4 | Difícil | 69,7% | 5,64 | 23,0% | 24,7% | 52,3% | 52 | 39 |

Principais observações:

  * **A lógica nunca erra.** A acurácia das decisões provadas (por uma pista específica) é de 100% em todas as combinações. Todos os erros vêm da parte probabilística, ou seja, de decisões por garantia ou forçadas.
  * **A névoa atrasa a decisão.** Os passos médios até decidir sobem de cerca de 4,1 no nível 1 para cerca de 5,6 no nível 4, e a fração de decisões forçadas cresce junto (de 19% para 52% no difícil). Com menos pistas, o agente chega mais vezes ao 6º passo sem garantia.
  * **O disfarce é o que mais derruba a acurácia.** A maior queda acontece do nível 2 para o 3, justamente quando os monstros começam a imitar as genéricas dos humanos. No difícil, os monstros admitidos passam de 16 para 58. Como as pistas genéricas deixam de diferenciar os dois tipos, o Naive Bayes, que assume as probabilidades do catálogo, passa a confundir monstros disfarçados com humanos.
  * **A dificuldade também pesa.** Dentro de um mesmo nível, ir do fácil para o difícil custa de 5 a 16 pontos de acurácia, porque há menos pistas específicas e, portanto, menos decisões provadas.

## Referências

  * RUSSELL, S.; NORVIG, P. *Inteligência Artificial: Uma Abordagem Moderna*. Capítulos 2 (agentes inteligentes), 7 (agentes lógicos) e 12 (quantificação da incerteza).
  * *No, I'm not a Human* (Trioskaz / CRITICAL REFLEX, 2025), jogo que inspirou o projeto.
  * Documentação do pandas: https://pandas.pydata.org/docs/
  * Documentação do Streamlit: https://docs.streamlit.io/
  * Documentação do pytest: https://docs.pytest.org/
