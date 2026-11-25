"""Exceções de domínio para validação e regras de negócio bancárias."""


class ErroBancario(Exception):
    """Exceção base para todos os erros de domínio do sistema bancário."""


class ValidacaoError(ErroBancario):
    """Lançada quando um dado de entrada viola restrições de formato ou domínio."""


class SaldoInsuficienteError(ErroBancario):
    """Lançada quando o saldo disponível não cobre a operação solicitada."""


class ContaInativaError(ErroBancario):
    """Lançada ao tentar movimentar uma conta encerrada ou inativa."""


class ContaNaoEncontradaError(ErroBancario):
    """Lançada quando o número da conta não existe no banco."""


class ClienteNaoEncontradoError(ErroBancario):
    """Lançada quando o cliente solicitado não está cadastrado."""


class LimiteExcedidoError(ErroBancario):
    """Lançada quando um limite operacional (ex.: saques mensais) é excedido."""


class RegraNegocioError(ErroBancario):
    """Lançada quando uma operação viola uma regra de negócio do banco."""
