# automated-infra-auditor

[English](#english) · [Español](#español)

[![DevSecOps](https://github.com/jorgemusin2005-droid/automated-infra-auditor/actions/workflows/devsecops.yml/badge.svg)](https://github.com/jorgemusin2005-droid/automated-infra-auditor/actions/workflows/devsecops.yml)
[![Release v1.0.0](https://img.shields.io/badge/release-v1.0.0-blue.svg)](https://github.com/jorgemusin2005-droid/automated-infra-auditor/releases/tag/v1.0.0)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## English

A repeatable audit needs traceable evidence and targeted remediation. The CLI evaluates six checks in the Linux and Docker sample, generates JSON or Markdown reports, and includes an Ansible playbook to restrict access to kernel messages.

```mermaid
flowchart LR
    A["/proc/sys or exported evidence"] --> C["Evaluate controls"]
    B["docker inspect evidence"] --> C
    C --> D["JSON / Markdown"]
    D --> E["Ansible check mode"]
    E --> F["Apply the change and re-audit"]
```

### Published image on GHCR

```bash
docker pull ghcr.io/jorgemusin2005-droid/automated-infra-auditor:v1.0.0
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges ghcr.io/jorgemusin2005-droid/automated-infra-auditor:v1.0.0 --format markdown
```

Writes a Markdown report from the sample. Exit code `1` is expected because one of six checks fails. [Container package on GHCR](https://github.com/jorgemusin2005-droid/automated-infra-auditor/pkgs/container/automated-infra-auditor)

### Run from source

```bash
docker compose up --build --abort-on-container-exit --exit-code-from app
python main.py --input examples/evidence.json --format markdown
python main.py --live-linux --format json
python main.py --live-linux --live-docker --format json
```

The sample returns five passing checks and one failed check. Exit code 1 is expected for this example. An input error returns 2. Missing evidence is reported as unknown and affects the exit code.

To audit Docker live, run `--live-docker` with read access and the Docker context for each node. You can also export each node’s `HostConfig.Privileged`, `HostConfig.ReadonlyRootfs`, and `Config.User` into the JSON `containers` list. The example file shows the minimum schema. Run `--live-linux` directly on the host to read its three kernel settings.

### Security considerations

The CLI covers a subset of CIS-inspired hardening controls. Each result covers the specific control tested. The container runs without access to the Docker socket. List authorized hosts in the Ansible inventory’s `audit_targets` group.

```bash
ansible-playbook -i inventory.ini ansible/remediate.yml --check --diff
ansible-playbook -i inventory.ini ansible/remediate.yml
```

The playbook persists and applies `kernel.dmesg_restrict=1`. Recheck the setting with the CLI after it runs.

### CI and delivery

GitHub Actions runs Ruff, strict mypy, unit tests, Bandit, and Trivy scans of the repository and container image. Pushing a `vX.Y.Z` tag publishes the scanned image to GHCR.

## Español

Una auditoría repetible necesita evidencia trazable y remediaciones acotadas. La CLI evalúa seis controles en la muestra Linux y Docker, produce JSON o Markdown y ofrece un playbook Ansible para restringir el acceso a los mensajes del kernel.

```mermaid
flowchart LR
    A["/proc/sys o evidencia exportada"] --> C["Evaluación de controles"]
    B["Evidencia docker inspect"] --> C
    C --> D["JSON / Markdown"]
    D --> E["Ansible check mode"]
    E --> F["Aplicación y nueva auditoría"]
```

### Imagen publicada en GHCR

```bash
docker pull ghcr.io/jorgemusin2005-droid/automated-infra-auditor:v1.0.0
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges ghcr.io/jorgemusin2005-droid/automated-infra-auditor:v1.0.0 --format markdown
```

Genera un informe Markdown de la muestra. Sale con código `1` porque detecta un incumplimiento entre seis controles. [Paquete en GHCR](https://github.com/jorgemusin2005-droid/automated-infra-auditor/pkgs/container/automated-infra-auditor)

### Arranque rápido

```bash
docker compose up --build --abort-on-container-exit --exit-code-from app
python main.py --input examples/evidence.json --format markdown
python main.py --live-linux --format json
python main.py --live-linux --live-docker --format json
```

La muestra devuelve 5 controles conformes y 1 incumplimiento. El código 1 es el resultado esperado del ejemplo. Un error de entrada devuelve 2. La evidencia ausente aparece como desconocida y afecta al código de salida.

Para evaluar Docker en vivo, usa `--live-docker` con las credenciales de lectura y el contexto Docker de cada nodo. También puedes exportar por nodo `HostConfig.Privileged`, `HostConfig.ReadonlyRootfs` y `Config.User` en la lista `containers` del JSON. El archivo de ejemplo muestra el esquema mínimo. Ejecuta `--live-linux` directamente en el host para obtener sus tres valores de kernel.

### Consideraciones de seguridad

La CLI usa un subconjunto de controles de hardening inspirado en CIS. Los resultados no constituyen una certificación. El contenedor carece de acceso al socket Docker. El inventario Ansible debe contener los hosts autorizados en el grupo `audit_targets`.

```bash
ansible-playbook -i inventory.ini ansible/remediate.yml --check --diff
ansible-playbook -i inventory.ini ansible/remediate.yml
```

El playbook persiste y aplica `kernel.dmesg_restrict=1`. Revalida el valor con la CLI tras la ejecución.

### CI y entrega

GitHub Actions ejecuta Ruff, mypy en modo estricto, pruebas unitarias, Bandit y escaneos de repositorio e imagen con Trivy. Los tags `vX.Y.Z` publican en GHCR la imagen que superó el escaneo.
