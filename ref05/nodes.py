"""Local operator configuration of simulated failures (no public write endpoint)."""
import argparse
from .db import Node, database

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('id')
    parser.add_argument('--behavior', choices=['normal','indisponivel','erro','parcial'], default='normal')
    parser.add_argument('--delay-ms', type=int, default=2)
    args = parser.parse_args()
    if not 0 <= args.delay_ms <= 10000:
        parser.error('delay-ms deve estar entre 0 e 10000')
    engine, sessions = database()
    try:
        with sessions.begin() as session:
            node = session.get(Node, args.id)
            if not node:
                parser.error('nó inexistente')
            node.metadata_json = dict(node.metadata_json, behavior=args.behavior, delay_ms=args.delay_ms)
        print('Configuração do nó atualizada.')
    finally:
        engine.dispose()
