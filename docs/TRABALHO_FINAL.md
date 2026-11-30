# Sistema de Controle Bancário — Trabalho Final em Grupo

Projeto Final de Lógica de Programação II. Documentação de requisitos, modelagem UML, implementação, testes e apresentação.

Os exemplos e os dados bancários são fictícios. As fontes dos diagramas estão neste arquivo e podem ser copiadas e editadas em Mermaid ou PlantUML.

## 1. Análise de requisitos

### Problema e objetivo

O trabalho representa operações de um banco fictício para demonstrar orientação a objetos. A aplicação permite manter clientes e contas, movimentar valores, consultar históricos e aplicar regras distintas para conta corrente e poupança. O objetivo é oferecer um fluxo funcional que evidencie encapsulamento, herança, polimorfismo, relacionamentos entre objetos e tratamento de erros.

### Escopo

Inclui uma interface web local, API HTTP, armazenamento em SQLite e exportação CSV. O sistema cria registros fictícios no primeiro uso de um banco vazio. Não integra instituições financeiras, não executa pagamentos reais e não possui autenticação, autorização ou agendamento de tarefas. A função de importação de clientes CSV existe no módulo de infraestrutura, mas não está disponível na interface ou na API.

### Atores

| Ator | Papel |
| --- | --- |
| Operador | Usa a interface ou a API para cadastrar clientes, abrir contas, consultar dados e executar operações. |
| Sistema | Valida regras, registra transações e grava o estado no SQLite. |

O termo operador descreve quem utiliza a aplicação; o software não diferencia perfis de acesso.

### Requisitos funcionais

| ID | Requisito | Implementação |
| --- | --- | --- |
| RF01 | Cadastrar cliente com nome, CPF, e-mail e telefone opcional. | `Banco.cadastrar_cliente`, `POST /api/clientes` |
| RF02 | Consultar clientes e localizar um cliente por identificador ou CPF no domínio. | `Banco.buscar_cliente_por_id`, `Banco.buscar_cliente_por_cpf`, `GET /api/clientes` |
| RF03 | Abrir conta corrente ou poupança para cliente existente, com saldo inicial opcional. | `Banco.abrir_conta_corrente`, `Banco.abrir_conta_poupanca`, `POST /api/contas` |
| RF04 | Consultar contas, filtrá-las por cliente e obter resumo consolidado. | `GET /api/contas`, `GET /api/resumo` |
| RF05 | Depositar e sacar em conta ativa, respeitando a modalidade. | `Banco.depositar`, `Banco.sacar` |
| RF06 | Transferir entre duas contas ativas distintas, registrando saída e entrada. | `Banco.transferir` |
| RF07 | Consultar extrato completo ou por tipo de transação. | `GET /api/contas/<numero>/extrato` |
| RF08 | Exportar contas e extrato para CSV. | `GET /api/contas.csv`, `GET /api/contas/<numero>/extrato.csv` |
| RF09 | Encerrar conta com saldo zerado e reativar conta encerrada. | `Banco.encerrar_conta`, `Banco.reativar_conta` |
| RF10 | Aplicar fechamento mensal às contas ativas. | `Banco.processar_fechamento_mensal` |
| RF11 | Salvar clientes, contas e transações e recuperar esses dados após reiniciar o servidor. | `RepositorioSQLite` |

### Regras de negócio

| ID | Regra |
| --- | --- |
| RN01 | O CPF deve ter 11 dígitos válidos e não pode estar cadastrado para outro cliente. |
| RN02 | Nome precisa ter pelo menos três caracteres; e-mail deve ter formato válido; telefone preenchido deve ter ao menos oito dígitos. |
| RN03 | Saldo inicial não pode ser negativo; valores de transação devem ser maiores que zero. |
| RN04 | Conta corrente pode sacar até o saldo disponível, calculado com o limite de cheque especial. |
| RN05 | Poupança só permite saque com saldo suficiente e abaixo da cota de saques do ciclo atual. |
| RN06 | Transferência exige origem e destino distintos e ativos; registra uma transação em cada conta. |
| RN07 | Conta só pode ser encerrada com saldo exatamente zero; conta encerrada não aceita movimentação. |
| RN08 | O fechamento, acionado pelo operador, cobra juros sobre saldo negativo e tarifa na corrente; na poupança, zera o contador de saques e credita rendimento sobre saldo positivo. |
| RN09 | Cada execução do fechamento aplica novamente as regras; o código não verifica se o mês já foi processado. |

### Requisitos técnicos e limitações

- Linguagem Python 3.10 ou superior; execução local sem pacotes externos.
- Domínio organizado em `banco_app/domain/`; persistência e CSV em `banco_app/infrastructure/`; apresentação em `banco_app/web/`.
- SQLite em `data/banco.sqlite3` por padrão. A interface e a API usam um servidor HTTP com trava para acesso ao estado compartilhado.
- Dados monetários são tratados como `Decimal` no domínio e armazenados como texto no SQLite; a serialização JSON os converte em número.
- O sistema é um protótipo didático. Não atende aos requisitos de segurança ou auditoria de um banco de produção.

### Entidades e relacionamentos

| Entidade | Responsabilidade |
| --- | --- |
| `Cliente` | Dados cadastrais e validação do CPF. |
| `Conta` | Estado comum de contas, saldo, histórico, depósito, transferência e ciclo de vida. |
| `ContaCorrente` | Cheque especial, saque, tarifa e juros. |
| `ContaPoupanca` | Saques limitados e rendimento. |
| `Transacao` | Registro de valor, tipo, data, descrição e saldo após operação. |
| `Banco` | Cadastro e coordenação de clientes, contas e movimentações. |

`ContaCorrente` e `ContaPoupanca` especializam `Conta`. Cada conta possui um titular `Cliente` e um histórico de `Transacao`. O agregado `Banco` mantém os clientes e contas. Os detalhes de classes e fluxos estão nos diagramas abaixo.

## 2. Modelagem UML

### 2.1 Diagrama de classes

Representa as 6 classes principais exigidas (`Banco`, `Cliente`, `Conta`, `ContaCorrente`, `ContaPoupanca`, `Transacao`), além da enumeração `TipoTransacao` e da hierarquia de exceções `ErroBancario`.

- **Agregação (`o--`)**: `Banco` gerencia `Cliente` (clientes podem existir independentemente das contas).
- **Composição (`*--`)**: `Banco` compõe/controla o ciclo de vida das instâncias de `Conta`, e `Conta` compõe seu histórico de `Transacao` (o extrato pertence exclusivamente à conta).
- **Associação (`-->`)**: Cada `Conta` referencia um `Cliente` titular (`titular`).
- **Herança / Generalização (`<|--`)**: `ContaCorrente` e `ContaPoupanca` estendem a classe abstrata `Conta`.

```mermaid
classDiagram
    direction TB

    class Banco {
        -__nome: str
        -__codigo: str
        -__agencia_padrao: str
        -__clientes: dict~str, Cliente~
        -__contas: dict~str, Conta~
        -__proximo_numero_conta: int
        +cadastrar_cliente(nome, cpf, email, telefone) Cliente
        +buscar_cliente_por_id(cliente_id) Cliente
        +buscar_cliente_por_cpf(cpf) Cliente
        +listar_clientes() list~Cliente~
        +abrir_conta_corrente(cliente_id, saldo_inicial, limite_cheque_especial, tarifa_mensal) ContaCorrente
        +abrir_conta_poupanca(cliente_id, saldo_inicial, taxa_rendimento, limite_saques_mensais) ContaPoupanca
        +buscar_conta(numero) Conta
        +listar_contas(cliente_id) list~Conta~
        +depositar(numero_conta, valor, descricao) Transacao
        +sacar(numero_conta, valor, descricao) Transacao
        +transferir(numero_origem, numero_destino, valor, descricao) tuple~Transacao, Transacao~
        +processar_fechamento_mensal() dict~str, list~Transacao~~
        +encerrar_conta(numero_conta) Conta
        +reativar_conta(numero_conta) Conta
        +resumo_financeiro() dict
    }

    class Cliente {
        -__id: str
        -__nome: str
        -__cpf: str
        -__email: str
        -__telefone: str
        -__data_cadastro: datetime
        +id() str
        +cpf() str
        +cpf_formatado() str
        +nome() str
        +email() str
        +telefone() str
        +to_dict() dict
    }

    class Conta {
        <<abstract>>
        -__numero: str
        -__agencia: str
        -__titular: Cliente
        -__saldo: Decimal
        -__ativa: bool
        -__data_abertura: datetime
        -__transacoes: list~Transacao~
        +tipo_conta()* str
        +saldo_disponivel()* Decimal
        +depositar(valor, descricao) Transacao
        +sacar(valor, descricao)* Transacao
        +debitar_transferencia(valor, conta_destino, descricao) Transacao
        +creditar_transferencia(valor, conta_origem, descricao) Transacao
        +aplicar_rotina_mensal()* list~Transacao~
        +regras_modalidade()* dict
        +extrato(tipo) tuple~Transacao~
        +encerrar() None
        +reativar() None
        #_creditar(tipo, valor, descricao, conta_relacionada) Transacao
        #_debitar(tipo, valor, descricao, conta_relacionada) Transacao
        #_validar_conta_ativa() None
    }

    class ContaCorrente {
        -__limite_cheque_especial: Decimal
        -__tarifa_mensal: Decimal
        -__taxa_juros_cheque_especial: Decimal
        +tipo_conta() str
        +saldo_disponivel() Decimal
        +sacar(valor, descricao) Transacao
        +aplicar_rotina_mensal() list~Transacao~
        +regras_modalidade() dict
    }

    class ContaPoupanca {
        -__taxa_rendimento: Decimal
        -__limite_saques_mensais: int
        -__saques_realizados_mes: int
        +tipo_conta() str
        +saldo_disponivel() Decimal
        +sacar(valor, descricao) Transacao
        +aplicar_rotina_mensal() list~Transacao~
        +regras_modalidade() dict
    }

    class Transacao {
        -__id: str
        -__tipo: TipoTransacao
        -__valor: Decimal
        -__saldo_apos: Decimal
        -__descricao: str
        -__conta_relacionada: str
        -__data_hora: datetime
        +natureza() str
        +to_dict() dict
    }

    class TipoTransacao {
        <<enumeration>>
        DEPOSITO
        SAQUE
        TRANSFERENCIA_ENVIADA
        TRANSFERENCIA_RECEBIDA
        TARIFA
        RENDIMENTO
        +eh_credito() bool
    }

    Banco "1" o-- "0..*" Cliente : gerencia
    Banco "1" *-- "0..*" Conta : mantém
    Conta "0..*" --> "1" Cliente : titular
    Conta "1" *-- "0..*" Transacao : compõe extrato
    Transacao --> "1" TipoTransacao : classifica
    Conta <|-- ContaCorrente
    Conta <|-- ContaPoupanca
```

### 2.2 Diagrama de objetos

O cenário reproduz o teste de transferência: conta corrente com R$ 500,00, poupança com R$ 200,00, transferência de R$ 150,00 e saldos finais de R$ 350,00. Os números de conta e nomes ilustram as instâncias desse cenário.

```plantuml
@startuml
title Objetos após uma transferência de R$ 150,00
' Valores ilustrativos obtidos pelo fluxo de teste de transferência.
object "banco:Banco" as banco {
  nome = "Banco Horizonte S.A."
}
object "ana:Cliente" as ana {
  nome = "Ana Clara"
  cpf = "52998224725"
}
object "bruno:Cliente" as bruno {
  nome = "Bruno Costa"
  cpf = "11144477735"
}
object "origem:ContaCorrente" as origem {
  numero = "001001"
  saldo = "350.00"
  ativa = true
}
object "destino:ContaPoupanca" as destino {
  numero = "001002"
  saldo = "350.00"
  ativa = true
}
object "saida:Transacao" as saida {
  tipo = "TRANSFERENCIA_ENVIADA"
  valor = "150.00"
  saldo_apos = "350.00"
}
object "entrada:Transacao" as entrada {
  tipo = "TRANSFERENCIA_RECEBIDA"
  valor = "150.00"
  saldo_apos = "350.00"
}
banco -- ana : cadastra
banco -- bruno : cadastra
banco -- origem : mantém
banco -- destino : mantém
origem --> ana : titular
destino --> bruno : titular
origem *-- saida : histórico
destino *-- entrada : histórico
saida ..> destino : conta_relacionada = "001002"
entrada ..> origem : conta_relacionada = "001001"
@enduml
```

### 2.3 Diagrama de pacotes

```plantuml
@startuml
title Pacotes e dependências do projeto
package "banco_app.domain" as domain {
  class Banco
  class Cliente
  abstract class Conta
  class ContaCorrente
  class ContaPoupanca
  class Transacao
}
package "banco_app.infrastructure" as infra {
  class RepositorioSQLite
  class csv_io
}
package "banco_app.web" as web {
  class BancoHTTPServer
  class BancoRequestHandler
  class EstadoAplicacao
}
package "banco_app.web.static" as static {
  class "index.html" as html
  class "app.js" as js
  class "styles.css" as css
}
package "tests" as tests {
  class test_dominio
  class test_infra_e_web
}
class "main.py" as main
infra ..> domain : importa entidades e regras
web ..> domain : executa operações
web ..> infra : carrega e salva
web ..> static : entrega arquivos
main ..> web : inicia servidor
tests ..> domain
tests ..> infra
tests ..> web
@enduml
```

### 2.4 Diagrama de sequência

#### Saque polimórfico (`Banco.sacar`)

Demonstra como `Banco` invoca `conta.sacar(valor)` sem conhecer se a instância é `ContaCorrente` (cheque especial) ou `ContaPoupanca` (saldo estrito + cota mensal de saques).

```mermaid
sequenceDiagram
    actor Usuario as Usuário / Web UI
    participant B as Banco
    participant C as Conta (Polimórfica)
    participant T as Transacao

    Usuario->>B: sacar(numero_conta, valor)
    B->>B: buscar_conta(numero_conta)
    B->>C: sacar(valor, descricao)
    C->>C: _validar_conta_ativa()
    alt ContaCorrente
        C->>C: verificar valor <= saldo + limite_cheque_especial
        C->>C: _debitar(SAQUE, valor)
    else ContaPoupanca
        C->>C: verificar saques_realizados_mes < limite_saques_mensais
        C->>C: verificar valor <= saldo
        C->>C: incrementar saques_realizados_mes
        C->>C: _debitar(SAQUE, valor)
    end
    C->>T: <<create>> Transacao(SAQUE, valor, saldo_apos)
    C-->>B: transacao
    B-->>Usuario: transacao (ou SaldoInsuficienteError / LimiteExcedidoError)
```

#### Transferência entre contas (`Banco.transferir`)

```mermaid
sequenceDiagram
    actor Usuario as Usuário / Web UI
    participant B as Banco
    participant Origem as Conta Origem
    participant Destino as Conta Destino

    Usuario->>B: transferir(origem, destino, valor)
    B->>B: validar origem != destino
    B->>Origem: _validar_conta_ativa()
    B->>Destino: _validar_conta_ativa()
    B->>Origem: debitar_transferencia(valor, destino.numero)
    Note over Origem: Usa saldo_disponivel polimórfico
    Origem-->>B: tx_saida
    B->>Destino: creditar_transferencia(valor, origem.numero)
    Destino-->>B: tx_entrada
    B-->>Usuario: (tx_saida, tx_entrada)
```

### 2.5 Diagrama de comunicação

```plantuml
@startuml
title Comunicação — transferência entre contas
left to right direction
object "operador:HTTP" as operador
object "handler:BancoRequestHandler" as handler
object "banco:Banco" as banco
object "origem:ContaCorrente" as origem
object "destino:ContaPoupanca" as destino
object "repositorio:RepositorioSQLite" as repo
operador --> handler : 1: POST /api/operacoes/transferencia
handler --> banco : 1.1: transferir(origem, destino, valor)
banco --> origem : 1.1.1: buscar_conta(origem)
banco --> destino : 1.1.2: buscar_conta(destino)
banco --> origem : 1.1.3: _validar_conta_ativa()
banco --> destino : 1.1.4: _validar_conta_ativa()
banco --> origem : 1.1.5: debitar_transferencia(valor, destino)
banco --> destino : 1.1.6: creditar_transferencia(valor, origem)
handler --> repo : 1.2: salvar_banco(banco)
handler --> operador : 1.3: JSON com ambas transações
note bottom of banco
Valida contas distintas antes das chamadas de débito e crédito.
O servidor salva o estado após o retorno de transferir().
end note
@enduml
```

### 2.6 Diagrama de atividades

```plantuml
@startuml
title Atividades — transferência de valores
start
:Receber POST /api/operacoes/transferencia;
:Interpretar corpo JSON;
:Localizar conta de origem e destino;
if (Ambas existem?) then (sim)
  if (São contas diferentes?) then (sim)
    if (Ambas estão ativas?) then (sim)
      :Validar valor positivo;
      if (Saldo disponível na origem é suficiente?) then (sim)
        :Debitar origem e registrar transação de saída;
        :Creditar destino e registrar transação de entrada;
        :Salvar estado no SQLite;
        :Responder 200 com duas transações;
      else (não)
        :Responder 422 (saldo insuficiente);
      endif
    else (não)
      :Responder 422 (conta inativa);
    endif
  else (não)
    :Responder 422 (mesma conta);
  endif
else (não)
  :Responder 404 (conta não encontrada);
endif
stop
@enduml
```

## 3. Implementação e execução

Aplicação de demonstração para cadastro de clientes, abertura de contas e movimentações bancárias. O projeto foi desenvolvido em Python com orientação a objetos, interface web, API HTTP e persistência em SQLite. Não há dependências externas de execução.

> Projeto didático. Os dados iniciais são fictícios e a aplicação não implementa autenticação; não deve ser usada para operações bancárias reais.

### Funcionalidades

- Cadastro de clientes com validação de CPF, nome, e-mail e telefone.
- Abertura de conta corrente e poupança para clientes cadastrados.
- Depósitos, saques e transferências entre contas.
- Consulta de saldo, extrato e resumo financeiro.
- Encerramento de conta com saldo zerado e posterior reativação.
- Fechamento mensal: tarifa e juros de cheque especial na conta corrente; rendimento e reinício da contagem de saques na poupança.
- Exportação de contas e extratos em CSV.

### Executar localmente

Requer **Python 3.10 ou superior**. Na raiz do repositório:

```bash
python3 main.py
```

Abra [http://127.0.0.1:8000](http://127.0.0.1:8000). No Windows, use `python main.py` caso `python3` não esteja disponível. Encerre o servidor com `Ctrl+C`.

Na primeira execução com um banco vazio, a aplicação cria `data/banco.sqlite3` e cadastra clientes, contas e movimentações fictícias para demonstração. As alterações feitas pela interface ou pela API são salvas nesse arquivo. Para começar novamente com os dados de exemplo, encerre o servidor, remova o arquivo SQLite e inicie a aplicação. Faça uma cópia antes se quiser preservar os dados.

Para escolher endereço, porta ou arquivo do banco:

```bash
python3 main.py --host 127.0.0.1 --port 8080 --db data/outro-banco.sqlite3
```

Os valores padrão são `127.0.0.1`, `8000` e `data/banco.sqlite3`. O endereço padrão limita o acesso à máquina local.

### Regras principais

| Modalidade | Saques | Fechamento mensal |
| --- | --- | --- |
| Corrente | Permite usar o saldo e o limite de cheque especial configurado. | Cobra juros sobre saldo negativo e tarifa de manutenção. |
| Poupança | Exige saldo suficiente e respeita o limite de saques configurado. | Reinicia a contagem de saques e credita rendimento sobre saldo positivo. |

A rotina de fechamento é acionada manualmente; não existe agendamento automático. Evite executá-la mais de uma vez para o mesmo período, pois cada execução aplica novamente os lançamentos. Para encerrar uma conta, o saldo precisa estar zerado.

### Estrutura

| Caminho | Responsabilidade |
| --- | --- |
| `banco_app/domain/` | Clientes, contas, transações, regras de negócio e exceções. |
| `banco_app/infrastructure/` | Leitura e gravação no SQLite; funções de importação e exportação CSV. |
| `banco_app/web/server.py` | Servidor HTTP, rotas da API e entrega da interface. |
| `banco_app/web/static/` | Interface em HTML, CSS e JavaScript. |
| `main.py` | Argumentos de inicialização e execução do servidor. |
| `tests/` | Testes de domínio, persistência, CSV e HTTP. |

A função de importação de clientes por CSV existe em `banco_app/infrastructure/csv_io.py`, mas não possui uma rota HTTP nem controle na interface.

### API e modelagem

A API recebe JSON nas operações de escrita e responde em JSON, exceto nas rotas de download CSV. As rotas e os diagramas exigidos estão descritos nas seções seguintes deste documento.

### Testes

Na raiz do repositório:

```bash
python3 -m unittest discover -s tests -v
```

## 4. Referência da API

O servidor usa como base `http://127.0.0.1:8000`, salvo se iniciado com outra porta ou endereço. As rotas de escrita aceitam um objeto JSON; envie `Content-Type: application/json`. Os exemplos abaixo usam os dados de demonstração criados no primeiro acesso a um banco vazio.

### Consultas

| Método | Rota | Resultado |
| --- | --- | --- |
| GET | `/api/resumo` | Totais de clientes, contas, transações e saldos consolidados. |
| GET | `/api/clientes` | Lista de clientes, em `clientes`. |
| GET | `/api/contas` | Lista de contas, em `contas`. Aceita `?cliente_id=<id>`. |
| GET | `/api/contas/<numero>/extrato` | Dados da conta e lista `transacoes`. Aceita `?tipo=<tipo>`. |
| GET | `/api/contas.csv` | Download da lista de contas em CSV. |
| GET | `/api/contas/<numero>/extrato.csv` | Download do extrato em CSV. |

Os valores aceitos em `tipo` são `DEPOSITO`, `SAQUE`, `TRANSFERENCIA_ENVIADA`, `TRANSFERENCIA_RECEBIDA`, `TARIFA` e `RENDIMENTO`. O filtro se aplica ao extrato JSON.

### Operações

| Método | Rota | Campos JSON |
| --- | --- | --- |
| POST | `/api/clientes` | `nome`, `cpf`, `email`; `telefone` opcional. |
| POST | `/api/contas` | `cliente_id`, `tipo_conta` (`CORRENTE` ou `POUPANCA`); demais campos abaixo. |
| POST | `/api/operacoes/deposito` | `numero_conta`, `valor`; `descricao` opcional. |
| POST | `/api/operacoes/saque` | `numero_conta`, `valor`; `descricao` opcional. |
| POST | `/api/operacoes/transferencia` | `numero_origem`, `numero_destino`, `valor`; `descricao` opcional. |
| POST | `/api/contas/<numero>/encerrar` | Corpo JSON vazio (`{}`). Requer saldo zerado. |
| POST | `/api/contas/<numero>/reativar` | Corpo JSON vazio (`{}`). |
| POST | `/api/banco/fechamento-mensal` | Corpo JSON vazio (`{}`). Aplica a rotina a todas as contas ativas. |

Na abertura de conta, `saldo_inicial` é opcional e começa em zero. Para `CORRENTE`, podem ser enviados `limite_cheque_especial` (padrão 500) e `tarifa_mensal` (padrão 19,90). Para `POUPANCA`, podem ser enviados `taxa_rendimento` (padrão 0,006, ou 0,6%) e `limite_saques_mensais` (padrão 5). O servidor não oferece alteração posterior desses parâmetros pela API.

### Exemplo de uso

Consulte os clientes cadastrados:

```bash
curl http://127.0.0.1:8000/api/clientes
```

Escolha um `id` retornado na lista para abrir uma conta:

```bash
curl -X POST http://127.0.0.1:8000/api/contas \
  -H "Content-Type: application/json" \
  -d '{"cliente_id":"ID_DO_CLIENTE","tipo_conta":"POUPANCA","saldo_inicial":"100.00"}'
```

Depois, consulte `GET /api/contas` para obter o `numero` da conta e seu extrato em `/api/contas/<numero>/extrato`. Valores monetários podem ser enviados como strings decimais, como `"100.00"`.

### Respostas e erros

O cadastro de cliente e a abertura de conta retornam **201**. Consultas e outras operações bem-sucedidas retornam **200**. Erros de validação retornam **400**, cliente ou conta inexistente retorna **404**, e violações de regras de negócio, como saldo insuficiente, retornam **422**. Erros de domínio usam um objeto com `erro` e `tipo_erro`; rota inexistente responde com `erro`.

A aplicação não possui autenticação ou controle de permissões. Execute o servidor apenas em um ambiente de estudo confiável.

## 5. Relatório de testes e verificação

### Execução automatizada

Comando executado na raiz do repositório, em Python 3:

```bash
python3 -m unittest discover -s tests -v
```

Resultado observado em 30/11/2026: **9 testes passaram, nenhum erro ou falha**. A execução usa banco SQLite temporário nos testes de integração e não depende do arquivo `data/banco.sqlite3` da aplicação. Esse resultado corresponde ao código do projeto usado para preparar esta documentação; esta documentação não altera a lógica executável.

| Arquivo | Testes | Casos cobertos |
| --- | ---: | --- |
| `tests/test_dominio.py` | 6 | Cadastro e CPF, encapsulamento, conta corrente, poupança, transferência, encerramento e buscas inválidas. |
| `tests/test_infra_e_web.py` | 3 | Persistência e exportação/importação CSV; interface estática e fluxo HTTP com cadastro, abertura, saque inválido, fechamento, extrato e CSV. |

### Exemplos com valores verificáveis

| Caso | Entrada | Resultado esperado e verificado |
| --- | --- | --- |
| Corrente usa cheque especial | Saldo R$ 100,00, limite R$ 300,00, saque R$ 250,00 | Saldo R$ -150,00; tentativa posterior de sacar R$ 200,00 gera `SaldoInsuficienteError`. |
| Fechamento da corrente | Saldo R$ -150,00, juros de 5%, tarifa R$ 20,00 | Duas transações; saldo final R$ -177,50. |
| Limite da poupança | Saldo R$ 1.000,00; dois saques de R$ 100,00; limite de dois saques | Terceiro saque gera `LimiteExcedidoError`. Fechamento a 1% credita R$ 8,00 e saldo passa a R$ 808,00. |
| Transferência | Corrente R$ 500,00 → poupança R$ 200,00; valor R$ 150,00 | Duas transações; saldos finais R$ 350,00 em ambas. |
| Encerramento | Conta com R$ 50,00 | Erro até zerar saldo; após encerrar, depósito gera `ContaInativaError`; reativação volta a permitir operações. |
| HTTP: saque inválido | Saque de R$ 999,00 em poupança recém-aberta com R$ 300,00 | HTTP 422 e `SaldoInsuficienteError`. |
| Persistência | Gravar banco, carregar de novo e consultar contas | Cliente, modalidades, saldos e histórico são recuperados. |

Os testes de HTTP invocam o handler com um socket simulado. Eles verificam as respostas do servidor, mas não equivalem a um teste manual em navegador. Também não há teste automatizado para cada rota e cada erro possível.

### Verificação manual para a apresentação

Execute em Linux ou em ambiente com Python 3.10+:

```bash
python3 main.py --db data/apresentacao.sqlite3
```

Abra `http://127.0.0.1:8000`. Em um arquivo novo, o sistema carrega dados fictícios de demonstração. Na interface:

1. Mostre clientes e contas pré-cadastrados; escolha uma conta e abra o extrato.
2. Cadastre um cliente com CPF válido ainda não usado, abra uma conta e faça um depósito.
3. Efetue saque e transferência; confira os dois lançamentos de transferência nos extratos das contas envolvidas.
4. Tente sacar acima do saldo disponível ou cadastrar CPF duplicado e explique a mensagem de erro.
5. Exporte CSV e execute o fechamento mensal **uma vez**; confira a tarifa ou o rendimento.
6. Encerre o servidor e reinicie com o mesmo caminho de banco para mostrar a persistência.

A sequência acima é um **roteiro proposto**, não uma execução manual já concluída. Use apenas dados fictícios e um arquivo de banco separado para a apresentação. O fechamento não controla período; repetir a operação gera novas cobranças ou rendimentos.

### Divisão sugerida da explicação individual

Cada integrante deve conseguir explicar um objeto, uma operação que altera seu estado, um relacionamento, a regra aplicada e um erro. Uma divisão possível para três pessoas:

| Pessoa | Demonstração | Código e diagramas |
| --- | --- | --- |
| 1 | Cadastrar cliente e abrir conta; tentar CPF inválido. | `Cliente`, `Banco`, associação titular–conta, diagrama de classes e objetos. |
| 2 | Sacar em corrente e poupança; mostrar limite e saldo insuficiente. | `Conta`, subclasses, encapsulamento, polimorfismo e diagrama de sequência. |
| 3 | Transferir, consultar extratos e reiniciar o servidor. | `Banco.transferir`, `Transacao`, SQLite, diagramas de comunicação e atividades. |

Antes da entrega, o grupo deve executar o roteiro no ambiente da apresentação e conferir a renderização ou exportação dos diagramas PlantUML abaixo. A apresentação individual ainda depende de cada integrante.

## 6. Roteiro de apresentação

Roteiro sugerido para uma apresentação de 10 a 15 minutos. Adaptem o tempo e a divisão de falas ao número real de integrantes. Os exemplos usam dados fictícios.

### 1. Problema e objetivo

**Na tela:** nome do projeto, operações disponíveis e foco da disciplina.

**Explicação:** “Criamos um banco fictício para cadastrar clientes, abrir contas, movimentar valores e consultar extratos. A regra de saque e de fechamento muda conforme a modalidade da conta.”

### 2. Requisitos e organização

**Na tela:** a seção de requisitos e a estrutura `domain/`, `infrastructure/`, `web/`.

**Explicação:** “O domínio concentra as regras. A infraestrutura salva no SQLite e exporta CSV. A camada web recebe as requisições e mostra a interface.”

### 3. Classes e objetos

**Na tela:** diagramas de classes (a seção de UML) e objetos (o diagrama de objetos).

**Demonstração:** crie um `Cliente` com CPF válido e abra uma conta. Mostre que `Conta` mantém referência ao titular e registra transações. Explique por que `Conta` é abstrata e por que existem `ContaCorrente` e `ContaPoupanca`.

### 4. Polimorfismo e erros

**Na tela:** diagrama de sequência de saque.

**Demonstração:** saque em cada modalidade. Mostre que a corrente usa o limite do cheque especial e a poupança respeita saldo e cota de saques. Tente um valor acima do disponível e explique a exceção. Mostre no código que `Banco.sacar` chama `conta.sacar`, e cada subclasse aplica a própria regra.

### 5. Transferência e persistência

**Na tela:** diagramas de comunicação e atividades.

**Demonstração:** transfira entre contas, consulte os dois extratos e mostre as transações de saída e entrada. Reinicie o servidor com o mesmo arquivo SQLite e confirme a permanência dos dados. Aponte a sequência de validação, débito, crédito e gravação.

### 6. Testes e conclusão

**Na tela:** o relatório de testes e a saída do comando:

```bash
python3 -m unittest discover -s tests -v
```

**Explicação:** “A suíte cobre validações, contas, transferência, SQLite, CSV e um fluxo HTTP.” Mostre um caso inválido na interface. Conclua mencionando que o sistema é didático e não tem autenticação nem controle automático de período no fechamento.

### Perguntas que cada integrante deve saber responder

- Qual objeto é criado por um construtor e quais dados são validados nele?
- Qual método altera o saldo ou o estado da conta?
- Como uma conta se relaciona com seu titular e com as transações?
- Em que trecho aparece herança ou polimorfismo?
- Que decisão do diagrama corresponde a uma validação no código?
- O que acontece quando a regra de negócio é violada?

A divisão entre pessoas deve ser combinada pelo grupo. Cada integrante precisa conseguir demonstrar individualmente os pontos exigidos no enunciado, mesmo que apresente uma seção principal diferente.

## 7. Conferência para a entrega

- Revisar os seis diagramas e exportá-los se o professor solicitar imagens.
- Executar os testes no computador usado pelo grupo.
- Ensaiar os casos válidos e inválidos e combinar quem demonstra cada item.
- Informar os nomes dos integrantes e os dados acadêmicos exigidos pela instituição.
- Entregar o código-fonte completo junto deste documento.
