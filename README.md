> [!IMPORTANT]
> O presente repositório é referente a um trabalho desenvolvido sob a disciplina de Trabalho de Conclusão de Curso (TCC), no curso técnico em Desenvolvimento de Sistemas. 
> <br>Professores orientadores: Ronildo Aparecido Ferreira e Luciana Ferreira Baptista
> <br>Escola Técnica Estadual Vasco Antônio Venchiarutti (ETECVAV)

## Estagify
O sistema aqui desenvolvido, *Estagify,* tem por fim digitalizar e centralizar o processo de registro e acompanhamento de estágios curriculares.

Atualmente, nossa instituição conta com um fluxo de validação de estágios inteiramente em papel, concentrado em uma única pessoa responsável pela gestão administrativa — que, no entanto, não possui autonomia para autorizar os registros. A validação formal depende exclusivamente da assinatura do diretor, o que torna o processo suscetível a atrasos consideráveis: nem sempre o diretor se encontra na escola, e não há mecanismo alternativo que permita dar continuidade à aprovação em sua ausência.

Esse gargalo afeta diretamente alunos estagiários, empresas parceiras e a instituição escolar. Relatórios preenchidos corretamente aguardam validação por tempo indeterminado; documentos se perdem ou chegam rasurados; e a ausência de rastreabilidade impede qualquer auditoria sobre o histórico do processo. O que deveria ser uma formalidade torna-se, na prática, um obstáculo recorrente à conclusão regular dos estágios.

## Introdução
O **Estagify** desburocratiza e digitaliza todo o fluxo de acompanhamento de estágios curriculares entre os três pilares do processo:
1. **Aluno (Estagiário)**: Cadastra o estágio, preenche e envia relatórios.
2. **Empresa (Supervisor)**: Avalia o desempenho do estagiário e aprova relatórios com rubrica visual.
3. **Instituição de Ensino (Escola/Coordenador)**: Homologa os termos de estágio, aprova relatórios finais e aplica a **assinatura digital criptográfica PAdES (ISO 32000)** via **pyHanko**.

## Arquitetura e *tech stack*
- **Backend**: Python 3.12, Flask 3.0 (Application Factory), SQLAlchemy, Flask-Migrate.
- **Banco de Dados**: SQLite (`estagify/instance/estagify.db`).
- **Assinatura Digital**: **pyHanko** (PAdES / ISO 32000-1) + **cryptography** (Certificados X.509 A1 PKCS#12) + **Pillow** (QR Code).
- **Geração de PDFs**: ReportLab com layout institucional e QR Code de validação.
- **Autenticação e Segurança**: JWT (`Flask-JWT-Extended`), senhas em hash `bcrypt`, controle de acesso RBAC e `Flask-Limiter`.
- **Painel Administrativo**: Flask-Admin.
- **Documentação de API**: Swagger/OpenAPI via Flasgger.

## Instalação
```bash
# 1. Clone e acesse o diretório do Estagify
cd estagify

# 2. Crie e ative o ambiente virtual (opcional)
python -m venv .venv
.venv\Scripts\Activate.ps1   # No Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure variáveis de ambiente
cp .env.example .env
# Configure SECRET_KEY, JWT_SECRET_KEY, PYHANKO_PASSPHRASE no arquivo .env se necessário

# 5. Crie o banco SQLite e aplique migrações
flask --app run db init
flask --app run db migrate -m "Initial migration"
flask --app run db upgrade

# 6. Inicie o servidor
python run.py
```

A aplicação estará disponível em `http://localhost:5001`.
- **Documentação Swagger**: `http://localhost:5001/apidocs`
- **Painel Admin**: `http://localhost:5001/admin`

Para mais detalhes sobre endpoints, modelos de dados e a arquitetura de assinatura criptográfica, consulte a [Documentação do Projeto].

## Sistema de assinatura digital nativa (pyHanko)
O Estagify conta com um motor de assinatura digital **100% local**, eliminando a dependência de serviços pagos de terceiros:
- **Conformidade PAdES**: Garantia de integridade e não repúdio legal.
- **Assinaturas Incrementais**: Suporte ao fluxo tripartite (Aluno → Supervisor → Escola) no mesmo PDF sem quebrar assinaturas anteriores.
- **Carimbo**: Fusão dos dados individuais com o selo criptográfico X.509.
- **Validação Pública por QR Code**: Verificação instantânea da autenticidade do PDF através da leitura do QR Code impresso no rodapé.

## Demonstração

### Homepage
<p align="center">
  <img src="images/homepage.png"
       alt="Homepage"
       width="800">
</p>

### Painel Principal (Aluno)
<p align="center">
  <img src="images/dashboard.png"
       alt="Dashboard"
       width="800">
</p>

### Painel Administrativo
<p align="center">
  <img src="images/paineladmin.png"
       alt="PainelAdmin"
       width="800">
</p>

### Documentação da API
<p align="center">
  <img src="images/apidocs.png"
       alt="APIdocs"
       width="800">
</p>

### Página de Validação
<p align="center">
  <img src="images/validacao.png"
       alt="Validacao"
       width="800">
</p>

### Exemplo de Documento Gerado e Assinado
<p align="center">
  <img src="images/documento.png"
       alt="ExemploDocumento"
       width="600">
</p>

## Declaração de uso de inteligência artificial
O presente projeto fez uso do Claude Sonnet 4.6, Gemini versões 3.1 Pro e 3.8 Flash, NotebookLM e do GitHub Copilot para nomeação de *commits*, a fim de auxiliar no desenvolvimento e na documentação da plataforma, com revisão de código e comparação de possíveis soluções. O código foi integralmente analisado, verificado e testado pelos alunos.

| Ferramenta                 | Etapa           | Finalidade                                      | Validação                               |
| -------------------------- | --------------- | ----------------------------------------------- | --------------------------------------- |
| Claude Sonnet 4.6          | Desenvolvimento | Auxílio na criação do código de backend         | Código analisado e testado pelos alunos |
| Gemini 3.1 Pro e 3.8 Flash | Desenvolvimento | Revisão geral do código afim de minimizar erros | Alterações revisadas pelos alunos       |
| NotebookLM                 | Artigo          | Pesquisa guiada para preparação do artigo       | Usado apenas como fonte de informações  |
| GitHub Copilot             | Documentação    | Nomeação de parte das *commits*                 | Nomes revisados pelos alunos            |

## Colaboradores
<div align="center">

| [<img src="https://github.com/seczaple.png" width="100">](https://github.com/seczaple) | [<img src="https://github.com/hepatoscopist.png" width="100">](https://github.com/hepatoscopist) | [<img src="https://github.com/Lucenalitz.png" width="100">](https://github.com/Lucenalitz) |
|---|---|---|
| *Aladar P. Batista* | *João A. Marini* | *Luigi F. C. de Lucena* |

</div>
