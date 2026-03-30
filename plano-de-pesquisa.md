**Título do projeto:** Desenvolvimento de Plataforma Web para Gestão e Validação Digital de Estágios Curriculares

**Categoria:**

- [ ] Ciências da natureza e exatas;
- [x] Informática;
- [ ] Ciências humanas e linguagens;
- [ ] Engenharias.

**Resumo:** O presente projeto propõe o desenvolvimento de uma plataforma, denominada *Estagify*, que servirá como sistema digital voltado à integração e comunicação entre instituições de ensino, companhias de estágio, e alunos, habilitando a transferência de relatórios em tempo real.

**Palavras-chave:** Estágios; Comunicação; Gestão; Plataforma.

## Plano de pesquisa.

### Introdução.
O estágio supervisionado é uma etapa fundamental na formação acadêmica, principalmente àqueles já cursando uma graduação técnica, pois permite que o estudante aplique diversos conhecimentos teóricos em situações reais de trabalho. Há, no entanto, uma variedade de procedimentos à serem realizados -- tanto pela companhia e pela escola, quanto pelo próprio estagiário -- no processo de contratação. Conforme o "Procedimento do aluno/estagiário" disponibilizado pela Etec Vasco Antônio Venchiarutti (Jundiaí, SP) em seu *website*, espera-se que o aluno contratado apresente, em diversas datas, relatórios distintos constatando elementos como:[^1]

1. A data, horário, e quantidade de horas referentes a uma determinada atividade (para cada atividade exercida, acrescenta-se outro campo no relatório);
2. Avaliações e sugestões por parte do contratado acerca do estágio realizado;
3. Relatos de contato com técnicas e equipamentos no decorrer do período registrado;
4. Etc.[^2]

Todo o trâmite de impressão, emissão e entrega destes relatórios, além de gerar gastos desnecessários e uma inconveniência à todas as partes interessadas, deve ser repetido inúmeras vezes para cada estagiário.

### Objetivos.
#### Objetivo geral.
A fim de auxiliar os procedimentos abarcados pela contratação e manutenção de estagiários, o presente projeto pretende desenvolver uma plataforma digital que integre empresa, aluno e instituição de ensino, facilitando a comunicação e o acompanhamento das atividades de estágio.

#### Objetivos específicos.

- A princípio, modelar um banco de dados a partir dos *layouts* apresentados nos relatórios de estágio[^3] para armazenar:
	1. Dados da empresa (razão social, endereço, dept., supervisor (nome, CPF, formação), etc.);
	2. Dados da instituição de ensino (razão social, endereço, telefone, período do estágio, etc.);
	3. Dados do aluno;
	4. Registro diiário do estágio (data, atividades, horário e qtd. de horas);
- Determinar a arquitetura do sistema, i.e., frontend e backend;
- Adicionar métodos de verificação para cada uma das partes (empresa, escola, aluno), p. ex.: carimbo digitalizado com o CNPJ da companhia (mesmo método empregado atualmente, porém sem a necessidade de um carimbo físico);
- Integrar notificações referentes ao estágio, como avisos de prazo, mensagens entre responsáveis e atualizações acerca de horários;
- Criar um módulo de exportação dos relatórios para PDF;
- Permitir o envio dos relatórios *on-line* por meio de caixas de texto;
- Implementar sistemas de autenticação e controle de acesso (para cada uma das partes);
- Desenvolver uma interface de usuário (UI) acessível.

### Metodologia.
A identificação da necessidade de uma plataforma neste respeito se deu através de uma entrevista com um colega de classe.[^4] Já o desenvolvimento da plataforma será realizado, primariamente, em PHP, HTML, CSS (c/Bootstrap), JavaScript, e um banco de dados MySQL. A pesquisa, por sua vez, é de natureza qualitativa e quantitativa,[^5] partindo de um levantamento bibliográfico (disponível na seção de referências) sobre (a) sistemas de gestão acadêmica, e (b) plataformas de estágio. Também serão realizados testes de usabilidade para avaliar a eficiência da plataforma, coletando *feedback* de indivíduos já envolvidos no processo de estágio.

### Referências.

[^1]: Cf. *Procedimento do aluno/estagiário.* **Etec Vasco Antônio Venchiarutti.** Disponível em: https://etevav.com.br/new1/procedimento-do-alunoestagiario.
[^2]: Obs.: Dados retirados do relatório inicial, intermediário e final presentes no link em ibid., loc. cit.
[^3]: V. Ibid.
[^4]: Cf. SOUZA LIMA, Gustavo Antônio. 3ºC D.S., ETECVAV.
[^5]: MORETTI, Isabella. **Pesquisa Quali-Quantitativa: o que é, como fazer e exemplos.** Regras para TCC, 30 jul. 2020. Disponível em: https://regrasparatcc.com.br/pesquisa-quali-quantitativa. Acesso em: 15 mar. 2026.
