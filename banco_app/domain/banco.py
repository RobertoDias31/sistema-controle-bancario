"""Entidade agregadora Banco que coordena clientes, contas e operações."""

from __future__ import annotations

from decimal import Decimal

from .cliente import Cliente, limpar_cpf
from .conta import Conta, ContaCorrente, ContaPoupanca
from .exceptions import (
    ClienteNaoEncontradoError,
    ContaNaoEncontradaError,
    RegraNegocioError,
    ValidacaoError,
)
from .transacao import Transacao, converter_para_decimal


class Banco:
    """Fachada de domínio que gerencia clientes, contas e transações bancárias."""

    def __init__(
        self,
        nome: str = "Banco Horizonte S.A.",
        codigo: str = "001",
        agencia_padrao: str = "0001",
    ) -> None:
        nome_limpo = (nome or "").strip()
        if not nome_limpo:
            raise ValidacaoError("Nome do banco é obrigatório.")
        self.__nome: str = nome_limpo
        self.__codigo: str = (codigo or "001").strip()
        self.__agencia_padrao: str = (agencia_padrao or "0001").strip()
        self.__clientes: dict[str, Cliente] = {}
        self.__contas: dict[str, Conta] = {}
        self.__proximo_numero_conta: int = 1001

    @property
    def nome(self) -> str:
        """Nome institucional do banco."""
        return self.__nome

    @property
    def codigo(self) -> str:
        """Código bancário (COMPE/ISPB resumido)."""
        return self.__codigo

    @property
    def agencia_padrao(self) -> str:
        """Agência padrão utilizada na abertura de contas."""
        return self.__agencia_padrao

    def _gerar_numero_conta(self) -> str:
        while True:
            candidato = f"{self.__proximo_numero_conta:06d}"
            self.__proximo_numero_conta += 1
            if candidato not in self.__contas:
                return candidato

    def cadastrar_cliente(
        self, nome: str, cpf: str, email: str, telefone: str = ""
    ) -> Cliente:
        """Cria e registra um novo cliente, impedindo duplicidade de CPF."""
        cliente = Cliente(nome=nome, cpf=cpf, email=email, telefone=telefone)
        if any(c.cpf == cliente.cpf for c in self.__clientes.values()):
            raise RegraNegocioError(f"Já existe um cliente cadastrado com o CPF {cliente.cpf_formatado}.")
        self.__clientes[cliente.id] = cliente
        return cliente

    def adicionar_cliente_existente(self, cliente: Cliente) -> None:
        """Registra no banco um objeto Cliente hidratado da persistência."""
        if not isinstance(cliente, Cliente):
            raise ValidacaoError("Objeto deve ser uma instância de Cliente.")
        self.__clientes[cliente.id] = cliente

    def adicionar_conta_existente(self, conta: Conta) -> None:
        """Registra no banco um objeto Conta hidratado da persistência."""
        if not isinstance(conta, Conta):
            raise ValidacaoError("Objeto deve ser uma instância de Conta.")
        if conta.titular.id not in self.__clientes:
            self.__clientes[conta.titular.id] = conta.titular
        self.__contas[conta.numero] = conta
        if conta.numero.isdigit():
            self.__proximo_numero_conta = max(self.__proximo_numero_conta, int(conta.numero) + 1)

    def buscar_cliente_por_id(self, cliente_id: str) -> Cliente:
        """Busca um cliente pelo ID ou lança ClienteNaoEncontradoError."""
        cliente = self.__clientes.get(cliente_id)
        if not cliente:
            raise ClienteNaoEncontradoError(f"Cliente {cliente_id} não encontrado.")
        return cliente

    def buscar_cliente_por_cpf(self, cpf: str) -> Cliente:
        """Busca um cliente pelo CPF (com ou sem máscara)."""
        cpf_limpo = limpar_cpf(cpf)
        for cliente in self.__clientes.values():
            if cliente.cpf == cpf_limpo:
                return cliente
        raise ClienteNaoEncontradoError(f"Nenhum cliente encontrado com o CPF informado.")

    def listar_clientes(self) -> list[Cliente]:
        """Retorna todos os clientes ordenados alfabeticamente por nome."""
        return sorted(self.__clientes.values(), key=lambda c: c.nome.lower())

    def _validar_saldo_inicial(self, saldo_inicial: int | float | str | Decimal) -> Decimal:
        valor = converter_para_decimal(saldo_inicial, "saldo inicial")
        if valor < Decimal("0.00"):
            raise ValidacaoError("Saldo inicial não pode ser negativo na abertura da conta.")
        return valor

    def abrir_conta_corrente(
        self,
        cliente_id: str,
        saldo_inicial: int | float | str | Decimal = Decimal("0.00"),
        limite_cheque_especial: int | float | str | Decimal = Decimal("500.00"),
        tarifa_mensal: int | float | str | Decimal = Decimal("19.90"),
    ) -> ContaCorrente:
        """Abre uma nova ContaCorrente vinculada ao cliente informado."""
        titular = self.buscar_cliente_por_id(cliente_id)
        deposito_inicial = self._validar_saldo_inicial(saldo_inicial)
        numero = self._gerar_numero_conta()
        conta = ContaCorrente(
            numero=numero,
            titular=titular,
            agencia=self.__agencia_padrao,
            saldo=Decimal("0.00"),
            limite_cheque_especial=limite_cheque_especial,
            tarifa_mensal=tarifa_mensal,
        )
        if deposito_inicial > Decimal("0.00"):
            conta.depositar(deposito_inicial, "Depósito inicial de abertura")
        self.__contas[conta.numero] = conta
        return conta

    def abrir_conta_poupanca(
        self,
        cliente_id: str,
        saldo_inicial: int | float | str | Decimal = Decimal("0.00"),
        taxa_rendimento: int | float | str | Decimal = Decimal("0.006"),
        limite_saques_mensais: int = 5,
    ) -> ContaPoupanca:
        """Abre uma nova ContaPoupanca vinculada ao cliente informado."""
        titular = self.buscar_cliente_por_id(cliente_id)
        deposito_inicial = self._validar_saldo_inicial(saldo_inicial)
        numero = self._gerar_numero_conta()
        conta = ContaPoupanca(
            numero=numero,
            titular=titular,
            agencia=self.__agencia_padrao,
            saldo=Decimal("0.00"),
            taxa_rendimento=taxa_rendimento,
            limite_saques_mensais=limite_saques_mensais,
        )
        if deposito_inicial > Decimal("0.00"):
            conta.depositar(deposito_inicial, "Depósito inicial de abertura")
        self.__contas[conta.numero] = conta
        return conta

    def buscar_conta(self, numero: str) -> Conta:
        """Retorna a conta correspondente ao número informado."""
        conta = self.__contas.get((numero or "").strip())
        if not conta:
            raise ContaNaoEncontradaError(f"Conta {numero} não encontrada.")
        return conta

    def listar_contas(self, cliente_id: str | None = None) -> list[Conta]:
        """Lista todas as contas ou apenas as de um cliente específico."""
        contas = list(self.__contas.values())
        if cliente_id:
            contas = [c for c in contas if c.titular.id == cliente_id]
        return sorted(contas, key=lambda c: c.numero)

    def depositar(
        self, numero_conta: str, valor: int | float | str | Decimal, descricao: str = ""
    ) -> Transacao:
        """Executa depósito em uma conta existente."""
        conta = self.buscar_conta(numero_conta)
        return conta.depositar(valor, descricao or "Depósito em conta")

    def sacar(
        self, numero_conta: str, valor: int | float | str | Decimal, descricao: str = ""
    ) -> Transacao:
        """Executa saque polimórfico conforme a modalidade da conta."""
        conta = self.buscar_conta(numero_conta)
        return conta.sacar(valor, descricao or "Saque em conta")

    def transferir(
        self,
        numero_origem: str,
        numero_destino: str,
        valor: int | float | str | Decimal,
        descricao: str = "",
    ) -> tuple[Transacao, Transacao]:
        """Transfere valores entre duas contas ativas distintas de forma consistente."""
        origem = self.buscar_conta(numero_origem)
        destino = self.buscar_conta(numero_destino)

        if origem.numero == destino.numero:
            raise RegraNegocioError("A conta de origem e a conta de destino devem ser diferentes.")

        # Valida previamente se ambas estão ativas para evitar débito sem crédito
        origem._validar_conta_ativa()
        destino._validar_conta_ativa()

        desc_saida = (descricao or "").strip() or f"Transferência para conta {destino.numero}"
        desc_entrada = (descricao or "").strip() or f"Transferência recebida da conta {origem.numero}"

        tx_saida = origem.debitar_transferencia(valor, destino.numero, desc_saida)
        tx_entrada = destino.creditar_transferencia(valor, origem.numero, desc_entrada)
        return tx_saida, tx_entrada

    def encerrar_conta(self, numero_conta: str) -> Conta:
        """Encerra uma conta existente (exige saldo zerado)."""
        conta = self.buscar_conta(numero_conta)
        conta.encerrar()
        return conta

    def reativar_conta(self, numero_conta: str) -> Conta:
        """Reativa uma conta encerrada."""
        conta = self.buscar_conta(numero_conta)
        conta.reativar()
        return conta

    def processar_fechamento_mensal(self) -> dict[str, list[Transacao]]:
        """Executa polimorficamente a rotina mensal em todas as contas ativas."""
        resultado: dict[str, list[Transacao]] = {}
        for conta in self.listar_contas():
            if conta.ativa:
                resultado[conta.numero] = conta.aplicar_rotina_mensal()
        return resultado

    def resumo_financeiro(self) -> dict[str, object]:
        """Calcula indicadores consolidados do banco."""
        contas = list(self.__contas.values())
        ativas = [c for c in contas if c.ativa]
        saldo_total = sum((c.saldo for c in contas), Decimal("0.00"))
        saldo_corrente = sum(
            (c.saldo for c in contas if isinstance(c, ContaCorrente)), Decimal("0.00")
        )
        saldo_poupanca = sum(
            (c.saldo for c in contas if isinstance(c, ContaPoupanca)), Decimal("0.00")
        )
        total_transacoes = sum(len(c.transacoes) for c in contas)

        return {
            "nome_banco": self.__nome,
            "codigo_banco": self.__codigo,
            "total_clientes": len(self.__clientes),
            "total_contas": len(contas),
            "contas_ativas": len(ativas),
            "contas_correntes": sum(1 for c in contas if isinstance(c, ContaCorrente)),
            "contas_poupanca": sum(1 for c in contas if isinstance(c, ContaPoupanca)),
            "saldo_total": float(saldo_total),
            "saldo_corrente": float(saldo_corrente),
            "saldo_poupanca": float(saldo_poupanca),
            "total_transacoes": total_transacoes,
        }
