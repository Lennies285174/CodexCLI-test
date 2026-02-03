# Codex Agent PoC (local)

PoC orkiestratora multi-agentowego, ktory uruchamia lokalnie `codex exec` jako subprocess.
Role: lead, backend, frontend, unit_tester, integration_tester, e2e_tester, documentation.

Najwazniejsze cechy:
- lead rozbija feature na taski z rolami
- kazdy agent dostaje pelny handoff (feature + task + aktualny kod)
- handoffy moga tworzyc kolejne taski (np. e2e -> frontend)
- na stdout widzisz na zywo ktory agent pracuje
- prompty, handoffy i raw outputy sa zapisywane do katalogu run

## Wymagania
- Python 3.10+
- `uv` dostepny w PATH
- lokalny `codex` dostepny w PATH lub ustawiony `CODEX_EXEC_CMD`

## Uruchomienie

Przyklad:

```bash
uv run python poc.py --feature "one pager portfolio"
```

Opcjonalnie ogranicz liczbe taskow (wlacznie z handoffami):

```bash
uv run python poc.py --feature "one pager portfolio" --max-tasks 15
```

Jesli `codex exec` wymaga innej skladni, ustaw komende (Twoj przypadek):

```bash
CODEX_EXEC_CMD="/opt/homebrew/bin/codex exec --skip-git-repo-check {prompt}" \
uv run python poc.py --feature "one pager portfolio"
```

## Wynik
Po uruchomieniu powstaje katalog `runs/<timestamp>/`:
- `workspace/` - wygenerowany projekt (backend + frontend + testy)
- `report.md` - raport wykonania
- `plan.json` - plan od leada
- `prompts/` - prompty lead/worker (pelny podglad co zostalo wyslane)
- `handoff/` - handoff JSON miedzy agentami
- `lead_raw.txt` i `task_raw/*.txt` - surowe outputy z Codexa
- `agent_log.md` - log na zywo ktory agent wykonywal task
- `tests/` - logi uruchamianych testow (auto-run po kazdym tasku)

`report.md` zawiera referencje do promptow, handoffow i surowych outputow.

Testy sa uruchamiane automatycznie po kazdym tasku, z walidacja zaleznosci.
Mozesz to wylaczyc:

```bash
uv run python poc.py --feature "one pager portfolio" --skip-tests
```

## Tryb testowy (bez Codexa)

```bash
uv run python poc.py --feature "one pager portfolio" --dry-run
```

Uzywa prostych fallbackow wbudowanych w PoC.
