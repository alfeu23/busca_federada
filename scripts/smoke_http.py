"""Real HTTP smoke/restart probe; never exports input tokens."""
import argparse
import json
from pathlib import Path
import httpx

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://127.0.0.1:8000')
parser.add_argument('--verify', action='store_true')
parser.add_argument('--output', type=Path, default=Path('output/smoke_http.json'))
args = parser.parse_args()
with httpx.Client(base_url=args.url, timeout=15) as client:
    if args.verify:
        saved = json.loads(args.output.read_text())
        for row in saved:
            response = client.get('/consultas/'+row['id'])
            response.raise_for_status()
            assert response.json() == row, 'Resultado alterado após reinício'
        print(f'{len(saved)} resultados idênticos após reinício.')
    else:
        assert client.get('/').status_code == 200
        assert client.get('/app.js').status_code == 200
        assert len(client.get('/nos').json()) == 60
        rows = []
        for token, budget, state in [('SYN-0000', .5, 'encontrado'),
                                      ('ABSENT', .25, 'inconclusivo'),
                                      ('ABSENT', 1., 'nao_encontrado_no_escopo')]:
            response = client.post('/consultas', json=dict(act='nascimento', token=token,
                                   purpose='localizar_nascimento_sintetico', budget_fraction=budget))
            assert response.status_code == 201, response.status_code
            data = response.json()
            assert data['result']['state'] == state
            assert token not in response.text
            rows.append(data)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n')
        print('HTTP real: encontrado, inconclusivo e não encontrado verificados.')
