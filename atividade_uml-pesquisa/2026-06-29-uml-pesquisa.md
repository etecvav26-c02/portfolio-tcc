# Atividade de Pesquisa — UML

## Introdução

A UML (Unified Modeling Language), ou Linguagem de Modelagem Unificada, é uma linguagem usada para representar e organizar sistemas de software. Ela ajuda a visualizar as funcionalidades de um sistema, sua estrutura e a relação entre seus diferentes componentes.

Existem vários tipos de diagramas na UML. Nesta pesquisa, serão apresentados dois deles: o Diagrama de Caso de Uso e o Diagrama de Classes. O primeiro mostra as funcionalidades do sistema e a interação dos usuários com ele. O segundo apresenta a estrutura do sistema, mostrando suas classes, atributos, métodos e relacionamentos.

---

## 1. O que é UML?

### 1.1 Definição

UML é uma linguagem visual criada para ajudar na representação e documentação de sistemas. Ela não é uma linguagem de programação. Seu objetivo é facilitar o planejamento e a compreensão de um software antes e durante o seu desenvolvimento (BOOCH; RUMBAUGH; JACOBSON, 2005).

A UML é mantida pela Object Management Group (OMG), organização responsável por sua especificação. Uma das versões mais importantes da linguagem é a UML 2.5.1, publicada em 2017 (OMG, 2017).

### 1.2 Para que serve?

A UML pode ser usada para:

- representar os requisitos de um sistema;
- mostrar as funcionalidades do software;
- organizar a estrutura do sistema;
- facilitar a comunicação entre os integrantes de um projeto;
- ajudar no desenvolvimento do software;
- documentar o sistema;
- facilitar a identificação de problemas durante o planejamento.

Assim, antes de começar a programar, a equipe pode usar a UML para ter uma ideia mais clara de como o sistema deverá funcionar.

### 1.3 História da UML

A UML surgiu na década de 1990 a partir da união de diferentes métodos usados para desenvolver sistemas orientados a objetos.

Os principais nomes envolvidos na criação da UML foram Grady Booch, James Rumbaugh e Ivar Jacobson. Cada um deles trabalhava com métodos diferentes de modelagem e, com o tempo, esses métodos foram reunidos em uma linguagem única.

Em 1997, a UML foi adotada pela Object Management Group (OMG) como um padrão. Depois disso, a linguagem recebeu diversas atualizações e passou a ser bastante utilizada no desenvolvimento de software (OMG, 2026).

### 1.4 Onde a UML é utilizada?

A UML é principalmente utilizada na área de desenvolvimento de software. Ela pode ser usada em projetos como:

- sistemas empresariais;
- aplicativos;
- sites e sistemas web;
- sistemas bancários;
- sistemas escolares;
- lojas virtuais;
- sistemas de gerenciamento;
- sistemas de bibliotecas;
- sistemas de saúde;
- outros tipos de software.

---

## 2. Diagrama de Caso de Uso

### 2.1 Para que serve?

O Diagrama de Caso de Uso é usado para mostrar as principais funcionalidades de um sistema e quem pode utilizá-las.

Ele é bastante usado na etapa de levantamento de requisitos, pois ajuda a identificar o que os usuários precisam fazer no sistema.

De forma simples, esse diagrama ajuda a responder à seguinte pergunta:

"O que o usuário pode fazer no sistema?"

(IBM, 2026).

### 2.2 Principais elementos

Os principais elementos de um Diagrama de Caso de Uso são os atores, os casos de uso e os relacionamentos.

**Atores**

Os atores são as pessoas, sistemas ou outros elementos externos que interagem com o sistema.

Alguns exemplos são:

- aluno;
- professor;
- cliente;
- funcionário;
- administrador;
- outro sistema.

Um ator representa um papel dentro do sistema. Por exemplo, uma mesma pessoa pode utilizar um sistema como aluno e, em outra situação, como administrador.

**Casos de uso**

Os casos de uso representam as funcionalidades que o sistema oferece aos seus usuários.

Alguns exemplos são:

- fazer login;
- cadastrar usuário;
- consultar produto;
- realizar empréstimo;
- fazer reserva;
- emitir relatório.

**Limite do sistema**

O limite do sistema serve para separar aquilo que faz parte do sistema daquilo que está fora dele.

Os atores ficam fora do sistema e os casos de uso representam as funcionalidades que estão dentro dele.

**Relacionamentos**

Os relacionamentos mostram como os atores e os casos de uso estão ligados.

Também existem alguns tipos específicos de relacionamento:

- include: indica que uma funcionalidade utiliza obrigatoriamente outra;
- extend: indica uma funcionalidade adicional que pode complementar outra;
- generalização: indica uma relação de especialização entre elementos.

### 2.3 Como os elementos se relacionam?

Os atores estão relacionados aos casos de uso que eles podem utilizar.

Por exemplo, em um sistema de biblioteca, o aluno pode utilizar as funcionalidades de consultar livro e reservar livro. Já o bibliotecário pode utilizar as funcionalidades de cadastrar livro e registrar empréstimo.

Dessa forma, o diagrama mostra de maneira simples quais usuários possuem acesso a cada funcionalidade.

### 2.4 Exemplo

Considerando um sistema de biblioteca, alguns atores seriam:

- aluno;
- bibliotecário.

Alguns casos de uso seriam:

- fazer login;
- consultar livro;
- reservar livro;
- realizar empréstimo;
- devolver livro;
- cadastrar livro.

O aluno poderia consultar e reservar livros, enquanto o bibliotecário poderia cadastrar livros, registrar empréstimos e registrar devoluções.

---

## 3. Diagrama de Classes

### 3.1 Para que serve?

O Diagrama de Classes é usado para representar a estrutura de um sistema.

Ele mostra quais classes fazem parte do sistema e quais são seus atributos, métodos e relacionamentos.

Esse tipo de diagrama é bastante utilizado em sistemas orientados a objetos, pois ajuda os desenvolvedores a organizar as partes do software antes da implementação (IBM, 2023).

De forma simples, ele ajuda a responder:

"Como o sistema está organizado?"

### 3.2 O que são classes?

Uma classe representa um conjunto de objetos que possuem características e comportamentos semelhantes.

Por exemplo, em um sistema de biblioteca pode existir uma classe chamada Livro. Essa classe representa os livros cadastrados no sistema.

Uma classe normalmente possui três partes principais:

- nome da classe;
- atributos;
- métodos.

### 3.3 Atributos

Os atributos representam as características ou informações de uma classe.

Por exemplo, a classe Livro poderia possuir os seguintes atributos:

- título;
- autor;
- ISBN;
- ano de publicação;
- disponibilidade.

Essas informações são usadas para armazenar os dados de cada livro.

### 3.4 Métodos

Os métodos representam as ações que uma classe pode realizar.

Por exemplo, a classe Livro poderia possuir métodos como:

- emprestar;
- devolver;
- verificar disponibilidade.

Esses métodos representam comportamentos relacionados aos objetos da classe.

### 3.5 Relacionamentos entre classes

As classes podem se relacionar de diferentes maneiras.

Um exemplo simples é a associação. Em um sistema de biblioteca, a classe Aluno pode estar relacionada à classe Empréstimo, pois um aluno pode realizar empréstimos.

Outro tipo de relacionamento é a herança. Nesse caso, uma classe pode receber características e comportamentos de outra classe.

Por exemplo, a classe Aluno pode herdar características da classe Usuário. Assim, informações como nome, e-mail e senha poderiam ser definidas na classe Usuário e utilizadas também pela classe Aluno.

Também existem outros relacionamentos, como agregação e composição, que são utilizados para representar relações entre objetos e suas partes.

### 3.6 Exemplo

Em um sistema de biblioteca, algumas classes poderiam ser:

**Livro**

Atributos:

- título;
- autor;
- ISBN;
- disponibilidade.

Métodos:

- emprestar;
- devolver;
- verificar disponibilidade.

**Aluno**

Atributos:

- nome;
- matrícula;
- e-mail.

Métodos:

- consultar livros;
- reservar livro;
- consultar empréstimos.

**Empréstimo**

Atributos:

- data do empréstimo;
- data de devolução;
- status.

Métodos:

- registrar;
- finalizar;
- verificar atraso.

Essas classes poderiam estar relacionadas. Por exemplo, um aluno pode ter vários empréstimos e cada empréstimo pode estar relacionado a um livro.

---

## 4. Comparação entre Diagrama de Caso de Uso e Diagrama de Classes

Apesar de os dois diagramas fazerem parte da UML, eles têm objetivos diferentes. O Diagrama de Caso de Uso está mais relacionado às funcionalidades do sistema e à forma como os usuários interagem com elas. Já o Diagrama de Classes representa a estrutura interna do sistema, mostrando suas classes, atributos, métodos e relacionamentos.

### 4.1 Diagrama de Caso de Uso

O Diagrama de Caso de Uso é utilizado principalmente para representar os requisitos funcionais de um sistema. Ele ajuda a identificar quem utiliza o sistema e quais funcionalidades estão disponíveis para cada ator.

Por exemplo, em uma biblioteca, o diagrama pode mostrar que o aluno pode consultar livros e fazer reservas, enquanto o bibliotecário pode cadastrar livros e registrar empréstimos.

Dessa forma, esse diagrama apresenta uma visão mais próxima do usuário, mostrando o que ele pode fazer e quais comportamentos são esperados do sistema.

### 4.2 Diagrama de Classes

O Diagrama de Classes apresenta uma visão mais estrutural do sistema. Ele mostra os elementos que fazem parte da construção do software, como classes, atributos, métodos e os relacionamentos existentes entre elas.

No exemplo de uma biblioteca, poderiam existir classes como `Aluno`, `Livro` e `Emprestimo`. Cada uma dessas classes teria informações e comportamentos que seriam utilizados durante o funcionamento do sistema.

Assim, o Diagrama de Classes está mais relacionado à organização interna do software e pode ajudar os desenvolvedores a entender melhor como o sistema será estruturado e implementado.

### 4.3 Principais diferenças

O Diagrama de Caso de Uso apresenta as funcionalidades do sistema e a interação dos usuários com elas. Seu foco está nos atores e nos casos de uso, sendo utilizado principalmente para entender e organizar os requisitos do sistema.

Já o Diagrama de Classes apresenta a estrutura do sistema, mostrando suas classes, atributos, métodos e relacionamentos. Ele pode ser utilizado durante a análise, o planejamento e a implementação do software.

De forma resumida, o Diagrama de Caso de Uso mostra o que o sistema deve fazer, enquanto o Diagrama de Classes mostra como sua estrutura pode ser organizada. Por isso, os dois diagramas podem ser usados em conjunto para facilitar o desenvolvimento e a compreensão do sistema.

---

## 5. Aplicação Prática

Para colocar os conceitos apresentados em prática, será considerado um sistema simples para o gerenciamento de uma biblioteca.

O objetivo desse sistema seria permitir o cadastro e a consulta de livros, o controle dos usuários e o registro de empréstimos e devoluções.

### 5.1 Atores

Os principais atores do sistema poderiam ser:

**Aluno**

O aluno utilizaria o sistema para consultar livros disponíveis, fazer reservas e verificar seus empréstimos.

**Bibliotecário**

O bibliotecário seria responsável pelo gerenciamento dos livros e dos empréstimos. Ele poderia cadastrar e alterar informações dos livros, registrar empréstimos e também registrar devoluções.

**Administrador**

O administrador poderia ter funções relacionadas ao gerenciamento dos usuários e à administração geral do sistema.

### 5.2 Funcionalidades

Entre as principais funcionalidades do sistema estariam:

- realizar login;
- cadastrar usuários;
- cadastrar livros;
- alterar informações de livros;
- consultar livros;
- verificar disponibilidade;
- reservar livros;
- registrar empréstimos;
- registrar devoluções;
- consultar empréstimos;
- verificar livros em atraso;
- gerar relatórios.

Essas funcionalidades poderiam ser representadas em um Diagrama de Caso de Uso, relacionando cada ator às ações que ele pode realizar dentro do sistema.

### 5.3 Possíveis classes

A partir das funcionalidades identificadas, algumas classes poderiam ser definidas.

**Classe Usuário**

Atributos:

- nome;
- e-mail;
- senha;
- matrícula ou identificação.

Métodos:

- realizarLogin();
- alterarDados();
- consultarEmprestimos().

**Classe Aluno**

A classe `Aluno` poderia representar os estudantes cadastrados na biblioteca.

Atributos:

- matrícula;
- curso.

Métodos:

- reservarLivro();
- consultarLivros().

Ela poderia ter uma relação de herança com a classe `Usuário`, aproveitando as características que são comuns aos usuários do sistema.

**Classe Livro**

Atributos:

- título;
- autor;
- ISBN;
- ano de publicação;
- disponibilidade.

Métodos:

- emprestar();
- devolver();
- verificarDisponibilidade().

**Classe Empréstimo**

Atributos:

- dataEmprestimo;
- dataDevolucao;
- status.

Métodos:

- registrar();
- finalizar();
- verificarAtraso().

**Classe Bibliotecário**

A classe `Bibliotecário` poderia representar os funcionários responsáveis pelo gerenciamento da biblioteca.

Atributos:

- nome;
- matrícula;
- e-mail.

Métodos:

- cadastrarLivro();
- registrarEmprestimo();
- registrarDevolucao();
- atualizarLivro().

### 5.4 Relacionamentos

As classes apresentadas poderiam possuir diferentes relacionamentos.

Um `Aluno` poderia ter vários `Empréstimos`, enquanto cada `Empréstimo` estaria relacionado a um `Livro`. Assim, seria possível identificar qual aluno realizou o empréstimo e qual livro foi emprestado.

O `Bibliotecário` poderia estar relacionado às operações de cadastro, empréstimo e devolução dos livros. Também poderia existir uma relação de herança entre `Usuário` e classes como `Aluno` e `Bibliotecário`.

Dessa forma, os dois diagramas podem ser utilizados em conjunto: o Diagrama de Caso de Uso mostra as ações que cada ator pode realizar, enquanto o Diagrama de Classes apresenta a estrutura necessária para realizar essas ações.

---

## 6. Conclusão

A UML é uma ferramenta importante no desenvolvimento de software, pois permite representar sistemas de forma visual e organizada. Seus diagramas ajudam a compreender os requisitos, a estrutura e o funcionamento de um sistema.

O Diagrama de Caso de Uso permite identificar os atores e as funcionalidades do sistema, enquanto o Diagrama de Classes apresenta suas classes, atributos, métodos e relacionamentos.

Com o estudo realizado, foi possível compreender que a UML não é uma linguagem de programação, mas uma linguagem de modelagem. Também foi possível perceber, por meio do exemplo de uma biblioteca, como os diagramas de Caso de Uso e de Classes podem ser utilizados juntos para representar um sistema de forma clara e organizada.

---

# Referências

BOOCH, Grady; RUMBAUGH, James; JACOBSON, Ivar. *The Unified Modeling Language User Guide*. 2. ed. Boston: Addison-Wesley, 2005.

FOWLER, Martin. *UML Distilled: A Brief Guide to the Standard Object Modeling Language*. 3. ed. Boston: Addison-Wesley, 2003.

IBM. *What is a class diagram?* IBM, 2023. Disponível em: https://www.ibm.com/think/topics/class-diagram. Acesso em: 13 ago. 2026.

IBM. *What is a use case diagram?* IBM, 2026. Disponível em: https://www.ibm.com/think/topics/use-case-diagram. Acesso em: 13 ago. 2026.

LARMAN, Craig. *Applying UML and Patterns: An Introduction to Object-Oriented Analysis and Design and Iterative Development*. 3. ed. Upper Saddle River: Prentice Hall, 2004.

OBJECT MANAGEMENT GROUP. *OMG Unified Modeling Language (OMG UML), Version 2.5.1*. Needham: Object Management Group, 2017. Disponível em: https://www.omg.org/spec/UML/2.5.1/. Acesso em: 15 ago. 2026.

OBJECT MANAGEMENT GROUP. *Unified Modeling Language (UML)*. Object Management Group, 2026. Disponível em: https://www.omg.org/uml/. Acesso em: 15 ago. 2026.
