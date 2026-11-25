"""Entidade Transacao e enumeração TipoTransacao para registros financeiros."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum

from .exceptions import ValidacaoError


def converter_para_decimal(valor: int | float | str | Decimal, nome_campo: str = "valor") -> Decimal:
    """Converte um valor numérico para Decimal com 2 casas decimais."""
    if isinstance(valor, bool):
        raise ValidacaoError(f"{nome_campo.capitalize()} inválido.")
    try:
        dec = Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        raise ValidacaoError(f"{nome_campo.capitalize()} deve ser um número válido.") from exc
    return dec


class TipoTransacao(str, Enum):
    """Modalidades de movimentação financeira registradas no extrato."""

    DEPOSITO = "DEPOSITO"
    SAQUE = "SAQUE"
    TRANSFERENCIA_ENVIADA = "TRANSFERENCIA_ENVIADA"
    TRANSFERENCIA_RECEBIDA = "TRANSFERENCIA_RECEBIDA"
    TARIFA = "TARIFA"
    RENDIMENTO = "RENDIMENTO"

    @property
    def eh_credito(self) -> bool:
        """Indica se a movimentação aumenta o saldo da conta."""
        return self in {
            TipoTransacao.DEPOSITO,
            TipoTransacao.TRANSFERENCIA_RECEBIDA,
            TipoTransacao.RENDIMENTO,
        }


class Transacao:
    """Registro imutável de uma operação financeira realizada em uma conta."""

    def __init__(
        self,
        tipo: TipoTransacao,
        valor: int | float | str | Decimal,
        saldo_apos: int | float | str | Decimal,
        descricao: str,
        conta_relacionada: str | None = None,
        transacao_id: str | None = None,
        data_hora: datetime | None = None,
    ) -> None:
        if not isinstance(tipo, TipoTransacao):
            raise ValidacaoError("Tipo de transação inválido.")

        valor_dec = converter_para_decimal(valor, "valor")
        if valor_dec <= Decimal("0.00"):
            raise ValidacaoError("O valor da transação deve ser maior que zero.")

        saldo_dec = converter_para_decimal(saldo_apos, "saldo_apos")
        texto_desc = (descricao or "").strip()
        if not texto_desc:
            raise ValidacaoError("A descrição da transação é obrigatória.")

        self.__id: str = transacao_id or str(uuid.uuid4())
        self.__tipo: TipoTransacao = tipo
        self.__valor: Decimal = valor_dec
        self.__saldo_apos: Decimal = saldo_dec
        self.__descricao: str = texto_desc
        self.__conta_relacionada: str | None = conta_relacionada
        self.__data_hora: datetime = data_hora or datetime.now(timezone.utc)

    @property
    def id(self) -> str:
        """Identificador único da transação."""
        return self.__id

    @property
    def tipo(self) -> TipoTransacao:
        """Tipo da operação financeira."""
        return self.__tipo

    @property
    def valor(self) -> Decimal:
        """Valor movimentado (sempre positivo)."""
        return self.__valor

    @property
    def saldo_apos(self) -> Decimal:
        """Saldo resultante da conta imediatamente após a transação."""
        return self.__saldo_apos

    @property
    def descricao(self) -> str:
        """Descrição legível da operação."""
        return self.__descricao

    @property
    def conta_relacionada(self) -> str | None:
        """Número da conta de contrapartida em transferências, se houver."""
        return self.__conta_relacionada

    @property
    def data_hora(self) -> datetime:
        """Momento do registro da transação (UTC)."""
        return self.__data_hora

    @property
    def natureza(self) -> str:
        """Retorna 'CREDITO' ou 'DEBITO'."""
        return "CREDITO" if self.__tipo.eh_credito else "DEBITO"

    def to_dict(self) -> dict[str, str | float | None]:
        """Serializa a transação para dicionário."""
        return {
            "id": self.__id,
            "tipo": self.__tipo.value,
            "natureza": self.natureza,
            "valor": float(self.__valor),
            "saldo_apos": float(self.__saldo_apos),
            "descricao": self.__descricao,
            "conta_relacionada": self.__conta_relacionada,
            "data_hora": self.__data_hora.isoformat(),
        }

    def __repr__(self) -> str:
        return (
            f"Transacao(tipo={self.__tipo.value!r}, valor={self.__valor}, "
            f"saldo_apos={self.__saldo_apos})"
        )
