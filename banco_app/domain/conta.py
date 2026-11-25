"""Hierarquia de contas bancárias com herança, encapsulamento e polimorfismo."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from .cliente import Cliente
from .exceptions import (
    ContaInativaError,
    LimiteExcedidoError,
    RegraNegocioError,
    SaldoInsuficienteError,
    ValidacaoError,
)
from .transacao import TipoTransacao, Transacao, converter_para_decimal


class Conta(ABC):
    """Classe abstrata base para todas as modalidades de conta bancária."""

    def __init__(
        self,
        numero: str,
        titular: Cliente,
        agencia: str = "0001",
        saldo: int | float | str | Decimal = Decimal("0.00"),
        ativa: bool = True,
        data_abertura: datetime | None = None,
        transacoes: list[Transacao] | None = None,
    ) -> None:
        if not isinstance(titular, Cliente):
            raise ValidacaoError("Titular da conta deve ser uma instância de Cliente.")
        numero_limpo = (numero or "").strip()
        if not numero_limpo:
            raise ValidacaoError("Número da conta é obrigatório.")
        agencia_limpa = (agencia or "").strip()
        if not agencia_limpa:
            raise ValidacaoError("Agência da conta é obrigatória.")

        self.__numero: str = numero_limpo
        self.__agencia: str = agencia_limpa
        self.__titular: Cliente = titular
        self.__saldo: Decimal = converter_para_decimal(saldo, "saldo")
        self.__ativa: bool = bool(ativa)
        self.__data_abertura: datetime = data_abertura or datetime.now(timezone.utc)
        self.__transacoes: list[Transacao] = list(transacoes) if transacoes else []

    @property
    def numero(self) -> str:
        """Número identificador da conta."""
        return self.__numero

    @property
    def agencia(self) -> str:
        """Código da agência da conta."""
        return self.__agencia

    @property
    def titular(self) -> Cliente:
        """Cliente titular associado à conta."""
        return self.__titular

    @property
    def saldo(self) -> Decimal:
        """Saldo contábil atual da conta (alterado apenas por operações válidas)."""
        return self.__saldo

    @property
    def ativa(self) -> bool:
        """Indica se a conta está ativa para movimentações."""
        return self.__ativa

    @property
    def data_abertura(self) -> datetime:
        """Data e hora de abertura da conta (UTC)."""
        return self.__data_abertura

    @property
    def transacoes(self) -> tuple[Transacao, ...]:
        """Visão imutável das transações que compõem a conta."""
        return tuple(self.__transacoes)

    @property
    @abstractmethod
    def tipo_conta(self) -> str:
        """Identificador da modalidade da conta (polimórfico)."""

    @property
    @abstractmethod
    def saldo_disponivel(self) -> Decimal:
        """Saldo disponível considerando limites da modalidade (polimórfico)."""

    @abstractmethod
    def sacar(self, valor: int | float | str | Decimal, descricao: str = "Saque em conta") -> Transacao:
        """Realiza um saque conforme as regras específicas da modalidade."""

    @abstractmethod
    def aplicar_rotina_mensal(self) -> list[Transacao]:
        """Executa o fechamento mensal da modalidade (tarifas ou rendimentos)."""

    @abstractmethod
    def regras_modalidade(self) -> dict[str, str | float | int]:
        """Retorna parâmetros específicos da modalidade da conta."""

    def _validar_conta_ativa(self) -> None:
        if not self.__ativa:
            raise ContaInativaError(f"A conta {self.__numero} está encerrada/inativa.")

    @staticmethod
    def _validar_valor_positivo(
        valor: int | float | str | Decimal, nome_campo: str = "valor"
    ) -> Decimal:
        valor_dec = converter_para_decimal(valor, nome_campo)
        if valor_dec <= Decimal("0.00"):
            raise ValidacaoError(f"O {nome_campo} deve ser maior que zero.")
        return valor_dec

    def _creditar(
        self,
        tipo: TipoTransacao,
        valor: Decimal,
        descricao: str,
        conta_relacionada: str | None = None,
    ) -> Transacao:
        self.__saldo = (self.__saldo + valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        transacao = Transacao(
            tipo=tipo,
            valor=valor,
            saldo_apos=self.__saldo,
            descricao=descricao,
            conta_relacionada=conta_relacionada,
        )
        self.__transacoes.append(transacao)
        return transacao

    def _debitar(
        self,
        tipo: TipoTransacao,
        valor: Decimal,
        descricao: str,
        conta_relacionada: str | None = None,
    ) -> Transacao:
        self.__saldo = (self.__saldo - valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        transacao = Transacao(
            tipo=tipo,
            valor=valor,
            saldo_apos=self.__saldo,
            descricao=descricao,
            conta_relacionada=conta_relacionada,
        )
        self.__transacoes.append(transacao)
        return transacao

    def depositar(
        self, valor: int | float | str | Decimal, descricao: str = "Depósito em conta"
    ) -> Transacao:
        """Credita um valor positivo na conta ativa e registra a transação."""
        self._validar_conta_ativa()
        valor_dec = self._validar_valor_positivo(valor, "valor do depósito")
        texto = (descricao or "").strip() or "Depósito em conta"
        return self._creditar(TipoTransacao.DEPOSITO, valor_dec, texto)

    def debitar_transferencia(
        self,
        valor: int | float | str | Decimal,
        conta_destino: str,
        descricao: str = "",
    ) -> Transacao:
        """Debita transferência respeitando o saldo disponível polimórfico da modalidade."""
        self._validar_conta_ativa()
        valor_dec = self._validar_valor_positivo(valor, "valor da transferência")
        if valor_dec > self.saldo_disponivel:
            raise SaldoInsuficienteError(
                f"Saldo disponível insuficiente na conta {self.__numero} "
                f"(disponível: R$ {self.saldo_disponivel:.2f})."
            )
        texto = (descricao or "").strip() or f"Transferência enviada para conta {conta_destino}"
        return self._debitar(
            TipoTransacao.TRANSFERENCIA_ENVIADA,
            valor_dec,
            texto,
            conta_relacionada=conta_destino,
        )

    def creditar_transferencia(
        self,
        valor: int | float | str | Decimal,
        conta_origem: str,
        descricao: str = "",
    ) -> Transacao:
        """Credita transferência recebida na conta ativa."""
        self._validar_conta_ativa()
        valor_dec = self._validar_valor_positivo(valor, "valor da transferência")
        texto = (descricao or "").strip() or f"Transferência recebida da conta {conta_origem}"
        return self._creditar(
            TipoTransacao.TRANSFERENCIA_RECEBIDA,
            valor_dec,
            texto,
            conta_relacionada=conta_origem,
        )

    def extrato(self, tipo: TipoTransacao | None = None) -> tuple[Transacao, ...]:
        """Retorna o histórico de transações da conta, opcionalmente filtrado por tipo."""
        if tipo is None:
            return tuple(self.__transacoes)
        return tuple(t for t in self.__transacoes if t.tipo == tipo)

    def encerrar(self) -> None:
        """Encerra a conta, exigindo saldo zerado."""
        if not self.__ativa:
            raise ContaInativaError(f"A conta {self.__numero} já está encerrada.")
        if self.__saldo != Decimal("0.00"):
            raise RegraNegocioError(
                f"Não é possível encerrar a conta {self.__numero} com saldo diferente de zero "
                f"(saldo atual: R$ {self.__saldo:.2f})."
            )
        self.__ativa = False

    def reativar(self) -> None:
        """Reativa uma conta previamente encerrada."""
        if self.__ativa:
            raise RegraNegocioError(f"A conta {self.__numero} já está ativa.")
        self.__ativa = True

    def to_dict(self, incluir_transacoes: bool = False) -> dict:
        """Serializa os dados da conta e parâmetros da modalidade."""
        dados = {
            "numero": self.__numero,
            "agencia": self.__agencia,
            "tipo_conta": self.tipo_conta,
            "titular_id": self.__titular.id,
            "titular_nome": self.__titular.nome,
            "titular_cpf": self.__titular.cpf_formatado,
            "saldo": float(self.__saldo),
            "saldo_disponivel": float(self.saldo_disponivel),
            "ativa": self.__ativa,
            "data_abertura": self.__data_abertura.isoformat(),
            "total_transacoes": len(self.__transacoes),
            "regras": self.regras_modalidade(),
        }
        if incluir_transacoes:
            dados["transacoes"] = [t.to_dict() for t in self.__transacoes]
        return dados

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(numero={self.__numero!r}, "
            f"titular={self.__titular.nome!r}, saldo={self.__saldo})"
        )


class ContaCorrente(Conta):
    """Conta corrente com cheque especial, tarifa mensal e juros sobre saldo negativo."""

    def __init__(
        self,
        numero: str,
        titular: Cliente,
        agencia: str = "0001",
        saldo: int | float | str | Decimal = Decimal("0.00"),
        limite_cheque_especial: int | float | str | Decimal = Decimal("500.00"),
        tarifa_mensal: int | float | str | Decimal = Decimal("19.90"),
        taxa_juros_cheque_especial: int | float | str | Decimal = Decimal("0.05"),
        ativa: bool = True,
        data_abertura: datetime | None = None,
        transacoes: list[Transacao] | None = None,
    ) -> None:
        super().__init__(
            numero=numero,
            titular=titular,
            agencia=agencia,
            saldo=saldo,
            ativa=ativa,
            data_abertura=data_abertura,
            transacoes=transacoes,
        )
        self.limite_cheque_especial = limite_cheque_especial
        self.tarifa_mensal = tarifa_mensal
        self.taxa_juros_cheque_especial = taxa_juros_cheque_especial

        if self.saldo < -self.__limite_cheque_especial:
            raise ValidacaoError("Saldo inicial não pode ultrapassar o limite do cheque especial.")

    @property
    def tipo_conta(self) -> str:
        return "CORRENTE"

    @property
    def limite_cheque_especial(self) -> Decimal:
        """Limite de crédito emergencial disponível além do saldo."""
        return self.__limite_cheque_especial

    @limite_cheque_especial.setter
    def limite_cheque_especial(self, valor: int | float | str | Decimal) -> None:
        limite = converter_para_decimal(valor, "limite do cheque especial")
        if limite < Decimal("0.00"):
            raise ValidacaoError("Limite do cheque especial não pode ser negativo.")
        self.__limite_cheque_especial = limite

    @property
    def tarifa_mensal(self) -> Decimal:
        """Tarifa mensal de manutenção da conta corrente."""
        return self.__tarifa_mensal

    @tarifa_mensal.setter
    def tarifa_mensal(self, valor: int | float | str | Decimal) -> None:
        tarifa = converter_para_decimal(valor, "tarifa mensal")
        if tarifa < Decimal("0.00"):
            raise ValidacaoError("Tarifa mensal não pode ser negativa.")
        self.__tarifa_mensal = tarifa

    @property
    def taxa_juros_cheque_especial(self) -> Decimal:
        """Taxa de juros mensal aplicada caso o saldo esteja negativo."""
        return self.__taxa_juros_cheque_especial

    @taxa_juros_cheque_especial.setter
    def taxa_juros_cheque_especial(self, valor: int | float | str | Decimal) -> None:
        taxa = Decimal(str(valor))
        if taxa < Decimal("0") or taxa > Decimal("1"):
            raise ValidacaoError("Taxa de juros deve estar entre 0 e 1 (ex.: 0.05 para 5%).")
        self.__taxa_juros_cheque_especial = taxa

    @property
    def saldo_disponivel(self) -> Decimal:
        """Saldo contábil somado ao limite de cheque especial."""
        return (self.saldo + self.__limite_cheque_especial).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def sacar(
        self, valor: int | float | str | Decimal, descricao: str = "Saque em conta corrente"
    ) -> Transacao:
        """Saca permitindo uso do cheque especial até o limite configurado."""
        self._validar_conta_ativa()
        valor_dec = self._validar_valor_positivo(valor, "valor do saque")
        if valor_dec > self.saldo_disponivel:
            raise SaldoInsuficienteError(
                f"Saldo e cheque especial insuficientes na conta {self.numero} "
                f"(disponível: R$ {self.saldo_disponivel:.2f})."
            )
        texto = (descricao or "").strip() or "Saque em conta corrente"
        return self._debitar(TipoTransacao.SAQUE, valor_dec, texto)

    def aplicar_rotina_mensal(self) -> list[Transacao]:
        """Cobra juros sobre saldo devedor (se negativo) e tarifa mensal de manutenção."""
        self._validar_conta_ativa()
        registradas: list[Transacao] = []

        if self.saldo < Decimal("0.00") and self.__taxa_juros_cheque_especial > Decimal("0"):
            juros = (abs(self.saldo) * self.__taxa_juros_cheque_especial).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if juros > Decimal("0.00"):
                registradas.append(
                    self._debitar(
                        TipoTransacao.TARIFA,
                        juros,
                        f"Juros de cheque especial ({self.__taxa_juros_cheque_especial * 100:.2f}%)",
                    )
                )

        if self.__tarifa_mensal > Decimal("0.00"):
            registradas.append(
                self._debitar(
                    TipoTransacao.TARIFA,
                    self.__tarifa_mensal,
                    "Tarifa mensal de manutenção - Conta Corrente",
                )
            )
        return registradas

    def regras_modalidade(self) -> dict[str, str | float | int]:
        return {
            "modalidade": "Conta Corrente",
            "limite_cheque_especial": float(self.__limite_cheque_especial),
            "tarifa_mensal": float(self.__tarifa_mensal),
            "taxa_juros_cheque_especial": float(self.__taxa_juros_cheque_especial),
        }


class ContaPoupanca(Conta):
    """Conta poupança sem cheque especial, com limite de saques mensais e rendimento."""

    def __init__(
        self,
        numero: str,
        titular: Cliente,
        agencia: str = "0001",
        saldo: int | float | str | Decimal = Decimal("0.00"),
        taxa_rendimento: int | float | str | Decimal = Decimal("0.006"),
        limite_saques_mensais: int = 5,
        saques_realizados_mes: int = 0,
        ativa: bool = True,
        data_abertura: datetime | None = None,
        transacoes: list[Transacao] | None = None,
    ) -> None:
        super().__init__(
            numero=numero,
            titular=titular,
            agencia=agencia,
            saldo=saldo,
            ativa=ativa,
            data_abertura=data_abertura,
            transacoes=transacoes,
        )
        if self.saldo < Decimal("0.00"):
            raise ValidacaoError("Conta poupança não admite saldo negativo.")

        self.taxa_rendimento = taxa_rendimento
        self.limite_saques_mensais = limite_saques_mensais
        if saques_realizados_mes < 0:
            raise ValidacaoError("Quantidade de saques realizados no mês não pode ser negativa.")
        self.__saques_realizados_mes: int = int(saques_realizados_mes)

    @property
    def tipo_conta(self) -> str:
        return "POUPANCA"

    @property
    def taxa_rendimento(self) -> Decimal:
        """Taxa de rendimento mensal aplicada sobre o saldo positivo."""
        return self.__taxa_rendimento

    @taxa_rendimento.setter
    def taxa_rendimento(self, valor: int | float | str | Decimal) -> None:
        taxa = Decimal(str(valor))
        if taxa < Decimal("0") or taxa > Decimal("0.5"):
            raise ValidacaoError("Taxa de rendimento deve estar entre 0 e 0.5 (50%).")
        self.__taxa_rendimento = taxa

    @property
    def limite_saques_mensais(self) -> int:
        """Número máximo de saques permitidos por mês na poupança."""
        return self.__limite_saques_mensais

    @limite_saques_mensais.setter
    def limite_saques_mensais(self, valor: int) -> None:
        if int(valor) < 1:
            raise ValidacaoError("Limite de saques mensais deve ser ao menos 1.")
        self.__limite_saques_mensais = int(valor)

    @property
    def saques_realizados_mes(self) -> int:
        """Quantidade de saques já realizados no ciclo mensal corrente."""
        return self.__saques_realizados_mes

    @property
    def saldo_disponivel(self) -> Decimal:
        """Na poupança o saldo disponível é exatamente o saldo positivo em conta."""
        return self.saldo

    def sacar(
        self, valor: int | float | str | Decimal, descricao: str = "Saque em conta poupança"
    ) -> Transacao:
        """Saca respeitando saldo positivo e cota mensal de saques."""
        self._validar_conta_ativa()
        if self.__saques_realizados_mes >= self.__limite_saques_mensais:
            raise LimiteExcedidoError(
                f"Limite mensal de {self.__limite_saques_mensais} saques atingido na conta {self.numero}."
            )
        valor_dec = self._validar_valor_positivo(valor, "valor do saque")
        if valor_dec > self.saldo:
            raise SaldoInsuficienteError(
                f"Saldo insuficiente na conta poupança {self.numero} "
                f"(disponível: R$ {self.saldo:.2f})."
            )
        self.__saques_realizados_mes += 1
        texto = (descricao or "").strip() or "Saque em conta poupança"
        return self._debitar(TipoTransacao.SAQUE, valor_dec, texto)

    def aplicar_rotina_mensal(self) -> list[Transacao]:
        """Reinicia o contador mensal de saques e credita rendimento sobre saldo positivo."""
        self._validar_conta_ativa()
        self.__saques_realizados_mes = 0
        registradas: list[Transacao] = []
        if self.saldo > Decimal("0.00") and self.__taxa_rendimento > Decimal("0"):
            rendimento = (self.saldo * self.__taxa_rendimento).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if rendimento > Decimal("0.00"):
                registradas.append(
                    self._creditar(
                        TipoTransacao.RENDIMENTO,
                        rendimento,
                        f"Rendimento mensal poupança ({self.__taxa_rendimento * 100:.2f}%)",
                    )
                )
        return registradas

    def regras_modalidade(self) -> dict[str, str | float | int]:
        return {
            "modalidade": "Conta Poupança",
            "taxa_rendimento": float(self.__taxa_rendimento),
            "limite_saques_mensais": self.__limite_saques_mensais,
            "saques_realizados_mes": self.__saques_realizados_mes,
        }
