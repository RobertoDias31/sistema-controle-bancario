# Apresentação do projeto

Roteiro sugerido para uma apresentação de 10 a 15 minutos. Adaptem o tempo e a divisão de falas ao número real de integrantes. Os exemplos usam dados fictícios.

## 1. Problema e objetivo

**Na tela:** nome do projeto, operações disponíveis e foco da disciplina.

**Explicação:** “Criamos um banco fictício para cadastrar clientes, abrir contas, movimentar valores e consultar extratos. A regra de saque e de fechamento muda conforme a modalidade da conta.”

## 2. Requisitos e organização

**Na tela:** `docs/REQUISITOS.md` e a estrutura `domain/`, `infrastructure/`, `web/`.

**Explicação:** “O domínio concentra as regras. A infraestrutura salva no SQLite e exporta CSV. A camada web recebe as requisições e mostra a interface.”

## 3. Classes e objetos

**Na tela:** diagramas de classes (`docs/UML.md`) e objetos (`docs/uml/objetos.puml`).

**Demonstração:** crie um `Cliente` com CPF válido e abra uma conta. Mostre que `Conta` mantém referência ao titular e registra transações. Explique por que `Conta` é abstrata e por que existem `ContaCorrente` e `ContaPoupanca`.

## 4. Polimorfismo e erros

**Na tela:** diagrama de sequência de saque.

**Demonstração:** saque em cada modalidade. Mostre que a corrente usa o limite do cheque especial e a poupança respeita saldo e cota de saques. Tente um valor acima do disponível e explique a exceção. Mostre no código que `Banco.sacar` chama `conta.sacar`, e cada subclasse aplica a própria regra.

## 5. Transferência e persistência

**Na tela:** diagramas de comunicação e atividades.

**Demonstração:** transfira entre contas, consulte os dois extratos e mostre as transações de saída e entrada. Reinicie o servidor com o mesmo arquivo SQLite e confirme a permanência dos dados. Aponte a sequência de validação, débito, crédito e gravação.

## 6. Testes e conclusão

**Na tela:** `docs/TESTES_E_APRESENTACAO.md` e a saída do comando:

```bash
python3 -m unittest discover -s tests -v
```

**Explicação:** “A suíte cobre validações, contas, transferência, SQLite, CSV e um fluxo HTTP.” Mostre um caso inválido na interface. Conclua mencionando que o sistema é didático e não tem autenticação nem controle automático de período no fechamento.

## Perguntas que cada integrante deve saber responder

- Qual objeto é criado por um construtor e quais dados são validados nele?
- Qual método altera o saldo ou o estado da conta?
- Como uma conta se relaciona com seu titular e com as transações?
- Em que trecho aparece herança ou polimorfismo?
- Que decisão do diagrama corresponde a uma validação no código?
- O que acontece quando a regra de negócio é violada?

A divisão entre pessoas deve ser combinada pelo grupo. Cada integrante precisa conseguir demonstrar individualmente os pontos exigidos no enunciado, mesmo que apresente uma seção principal diferente.
