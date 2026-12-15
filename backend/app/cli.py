"""Comandos de linha de configuração.

Uso:
    python -m app.cli criar-usuario --nome "Fulano" --email fulano@exemplo.com
"""

import argparse
import getpass
import sys

from pydantic import ValidationError

from app.core.database import SessionLocal
from app.modules.audit import models as _audit_models  # noqa: F401
from app.modules.identity import service
from app.modules.identity.schemas import UserCreate


def criar_usuario(args: argparse.Namespace) -> int:
    senha = getpass.getpass("Senha (mínimo 8 caracteres): ")
    if senha != getpass.getpass("Repita a senha: "):
        print("As senhas não conferem.", file=sys.stderr)
        return 1
    try:
        dados = UserCreate(name=args.nome, email=args.email, password=senha)
    except ValidationError as erro:
        print(f"Dados inválidos: {erro.errors()[0]['msg']}", file=sys.stderr)
        return 1
    with SessionLocal() as db:
        try:
            user = service.criar_usuario(db, dados, ator_id=None)
        except service.EmailJaCadastrado:
            print("E-mail já cadastrado.", file=sys.stderr)
            return 1
    print(f"Usuário criado: {user.email}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("criar-usuario", help="Cria um usuário")
    p.add_argument("--nome", required=True)
    p.add_argument("--email", required=True)
    p.set_defaults(func=criar_usuario)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
