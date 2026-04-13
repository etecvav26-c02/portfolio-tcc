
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


### Cronograma.[^6]

#### 2º bimestre (março-abril).

| Encarregado:           | Tarefa:                                                                                                                                 |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Aladar P. Batista.     | Realização dos questionários, levantamento de dados bibliográficos.                                                                     |
| João A. Marini.        | Redação do plano de pesquisa, fichamentos, realização do protótipo do *website* (a partir de 30/03) em HTML, CSS e JS.                  |
| Luigi F. C. de Lucena. | Pesquisa acerca dos relatórios de estágio, criação de um banco de dados (*sample*, vazio) com base nos dados requeridos pelo relatório. |

#### 3º bimestre (maio-junho).

| Encarregado:           | Tarefa:                                                                                                                     |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Aladar P. Batista.     | Sistema de autenticação (empresa, instituição e aluno) para o *website*, login, cadastro.                                   |
| João A. Marini.        | *Dashboards* separados para cada uma das partes, necessariamente compatível com o módulo de autenticação mencionado acima.  |
| Luigi F. C. de Lucena. | Primeiros testes com o banco de dados, injeção SQL e *bypass* de autenticação (dada a finalização dos dois sistemas acima). |

#### 4º bimestre (julho-agosto).

| Encarregado:           | Tarefa:                                                                                                                                                                                                                                                                                        |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Aladar P. Batista.     | Adição de um sistema de assinatura digital (preferivelmente a assinatura digital .gov; caso não seja possível, uma assinatura gerada a partir de *hashing*) + módulo de exportação de cada relatório na forma de PDF.                                                                          |
| João A. Marini.        | Módulo de transferência de dados entre cada uma das partes, verificação/registro de pendências (p. ex., se o aluno envia o relatório em data *x*, porém, em decorrência de atraso da assinatura por parte da escola, só é efetivado em data *x* + 2, o atraso fica registrado como da escola). |
| Luigi F. C. de Lucena. | Implementação de um *log*/histórico dos dados enviados por cada uma das partes. Teste do sistema de modo geral.                                                                                                                                                                                |

#### 5º bimestre (setembro-outubro).

| Encarregado: | Tarefa:                                          |
| ------------ | ------------------------------------------------ |
| Grupo.       | Revisão final do sistema, entrega, apresentação. |

### Resultados esperados.
Espera-se desenvolver uma plataforma funcional que facilite a comunicação entre empresa, estagiário e instituição de ensino. Além disso, o sistema deverá proporcionar um melhor acompanhamento das atividades de estágio, e uma redução de custos organizacionais.

### Bibliografia.

Os fichamentos estão disponibilizados em /Fichamentos. Cada fichamento foi enumerado conforme seu posicionamento alfabético na bibliografia.

ALMEIDA, Tarcísio Wallen das Graças. **Desenvolvimento do sistema de controle de estágio do IF Sertão-PE.** Petrolina: Instituto Federal, 2015. Disponível em: https://releia.ifsertao-pe.edu.br/jspui/bitstream/123456789/341/1/TCC%20-%20DESENVOLVIMENTO%20DO%20SISTEMA%20DE%20CONTROLE%20DE%20EST%C3%81GIO%20DO%20IF%20SERT%C3%83O%20-%20PE.pdf. Acesso em: 15 mar. 2026.

DAL FORNO, Mateus Henrique; PONCIO, Geisy Gabrielli. **Gestão PPI: Sistema *Web* para Registro e Controle das Práticas Profissionais Integradas e Extensão.** Rio Grande do Sul: Instituto Federal, \[s.d.]. Disponível em: https://arandu.iffarroupilha.edu.br/bitstream/itemid/847/1/TCC%20Geisy.pdf. Acesso em: 15 mar. 2026.

LEONCIO, Douglas. **Sistema para controle de estágio supervisionado do Departamento Acadêmico de Informática.** Ponta Grossa: Universidade Tecnológica Federal do Paraná, 2018. Disponível em: https://repositorio.utfpr.edu.br/jspui/bitstream/1/16809/1/PG_COADS_2018_1_01.pdf. Acesso em: 27 mar. 2026.

MONTEIRO, Joel de Paula; SAMPAIO, Wesley da Silva. **Desenvolvimento de um sistema de integração escola-empresa para gerenciamento de estágios.** Inhumas: Instituto Federal, 2024. Disponível em: https://repositorio.ifg.edu.br/handle/prefix/2085. Acesso em: 15 mar. 2026.

RAMOS, Luiz Victor Prestes. **Estag.io: uma ferramenta para gerenciar vagas de estágios.** Curitiba: Universidade Federal do Paraná, 2025. Disponível em: https://www.inf.ufpr.br/bcc/tcc/2025/2025%20Estag.Io%20-%20Uma%20Ferramenta%20Para%20Gerenciar%20Vagas%20De%20Est%C3%A1gios.pdf. Acesso em: 15 mar. 2026.

TOMÁS, Yolanda Laura. **Desenvolvimento de uma plataforma de gestão de estágios profissionais sustentável: estudo de caso da faculdade de engenharias e tecnologias.** Maputo: Universidade Pedagógica de Maputo, 2022. Disponível em: https://repositorio.up.ac.mz/server/api/core/bitstreams/a1e299bc-e813-4489-ac87-1343ecddb2cb/content. Acesso em: 15 mar. 2026.

### Referências.

[^1]: Cf. *Procedimento do aluno/estagiário.* **Etec Vasco Antônio Venchiarutti.** Disponível em: https://etevav.com.br/new1/procedimento-do-alunoestagiario.

[^2]: Obs.: Dados retirados do relatório inicial, intermediário e final presentes no link em ibid., loc. cit.

[^3]: V. Ibid.

[^4]: Cf. SOUZA LIMA, Gustavo Antônio. 3ºC D.S., ETECVAV.

[^5]: MORETTI, Isabella. **Pesquisa Quali-Quantitativa: o que é, como fazer e exemplos.** Regras para TCC, 30 jul. 2020. Disponível em: https://regrasparatcc.com.br/pesquisa-quali-quantitativa. Acesso em: 15 mar. 2026.

[^6]: Obs.: O cronograma foi separado em bimestres conforme as instruções dadas pelo orientador. Vide: https://github.com/zahroniel-syrran/syrran-tech-academy/blob/main/producao-academica/elaboracao-plano-de-pesquisa.md.
