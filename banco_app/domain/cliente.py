"""Entidade Cliente com encapsulamento e validação de CPF e dados cadastrais."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from .exceptions import ValidacaoError


def limpar_cpf(cpf: str) -> str:
    """Remove pontuação e retorna apenas os dígitos do CPF."""
    return re.sub(r"\D", "", cpf or "")


def validar_cpf(cpf: str) -> str:
    """Valida um CPF brasileiro (11 dígitos e dígitos verificadores módulo 11)."""
    digitos = limpar_cpf(cpf)
    if len(digitos) != 11:
        raise ValidacaoError("CPF deve conter exatamente 11 dígitos.")
    if digitos == digitos[0] * 11:
        raise ValidacaoError("CPF inválido: todos os dígitos são iguais.")

    for pos in (9, 10):
        soma = sum(int(digitos[i]) * ((pos + 1) - i) for i in range(pos))
        resto = (soma * 10) % 11
        dv = 0 if resto == 10 else resto
        if int(digitos[pos]) != dv:
            raise ValidacaoError("CPF inválido: dígito verificador não confere.")

    return digitos


class Cliente:
    """Representa um cliente titular de contas bancárias."""

    _EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def __init__(
        self,
        nome: str,
        cpf: str,
        email: str,
        telefone: str = "",
        cliente_id: str | None = None,
        data_cadastro: datetime | None = None,
    ) -> None:
        self.__id: str = cliente_id or str(uuid.uuid4())
        self.__cpf: str = validar_cpf(cpf)
        self.nome = nome
        self.email = email
        self.telefone = telefone
        self.__data_cadastro: datetime = data_cadastro or datetime.now(timezone.utc)

    @property
    def id(self) -> str:
        """Identificador único imutável do cliente."""
        return self.__id

    @property
    def cpf(self) -> str:
        """CPF normalizado (11 dígitos), imutável após criação."""
        return self.__cpf

    @property
    def cpf_formatado(self) -> str:
        """Retorna o CPF formatado no padrão XXX.XXX.XXX-XX."""
        c = self.__cpf
        return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}"

    @property
    def nome(self) -> str:
        """Nome completo do cliente."""
        return self.__nome

    @nome.setter
    def nome(self, valor: str) -> None:
        texto = (valor or "").strip()
        if len(texto) < 3:
            raise ValidacaoError("Nome do cliente deve ter pelo menos 3 caracteres.")
        self.__nome = texto

    @property
    def email(self) -> str:
        """Endereço de e-mail do cliente."""
        return self.__email

    @email.setter
    def email(self, valor: str) -> None:
        texto = (valor or "").strip().lower()
        if not self._EMAIL_REGEX.match(texto):
            raise ValidacaoError("E-mail inválido.")
        self.__email = texto

    @property
    def telefone(self) -> str:
        """Telefone de contato do cliente."""
        return self.__telefone

    @telefone.setter
    def telefone(self, valor: str) -> None:
        texto = (valor or "").strip()
        if texto and len(re.sub(r"\D", "", texto)) < 8:
            raise ValidacaoError("Telefone inválido: informe ao menos 8 dígitos.")
        self.__telefone = texto

    @property
    def data_cadastro(self) -> datetime:
        """Data e hora de cadastro do cliente (UTC)."""
        return self.__data_cadastro

    def to_dict(self) -> dict[str, str]:
        """Serializa os dados públicos do cliente."""
        return {
            "id": self.__id,
            "nome": self.__nome,
            "cpf": self.__cpf,
            "cpf_formatado": self.cpf_formatado,
            "email": self.__email,
            "telefone": self.__telefone,
            "data_cadastro": self.__data_cadastro.isoformat(),
        }

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Cliente):
            return False
        return self.__cpf == other.__cpf

    def __repr__(self) -> str:
        return f"Cliente(id={self.__id!r}, nome={self.__nome!r}, cpf={self.cpf_formatado!r})"
