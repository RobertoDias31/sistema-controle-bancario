"""Camada web do Sistema de Controle Bancário."""

from .server import BancoHTTPServer, criar_aplicacao_handler, iniciar_servidor

__all__ = ["BancoHTTPServer", "criar_aplicacao_handler", "iniciar_servidor"]
