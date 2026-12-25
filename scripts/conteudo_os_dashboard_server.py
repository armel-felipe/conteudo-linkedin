#!/usr/bin/env python3
"""Serve conteudo_os locally and open validated artifacts in Orca."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ORCA_BUNDLE_CLI = Path(
    "/Applications/Orca.app/Contents/Resources/bin/orca"
)
MAX_REQUEST_BYTES = 4096

sys.path.insert(0, str(ROOT))

from scripts.conteudo_os_data import (  # noqa: E402
    DashboardInputError,
    collect_dashboard_data,
    dashboard_artifact_relative_path,
    dashboard_openable_paths,
)


class OrcaUnavailableError(RuntimeError):
    """Orca could not accept the requested file."""


class DefaultAppUnavailableError(RuntimeError):
    """The macOS default application could not accept the requested file."""


def _is_orca_browser(user_agent: str) -> bool:
    """Identify Orca's embedded Electron browser; keep other browsers external."""
    return "Electron/" in (user_agent or "")


def resolve_openable_artifact(root: Path, relative_path: str) -> Path:
    """Resolve a path only when the current dashboard exposes that artifact."""
    root = Path(root).resolve()
    if not isinstance(relative_path, str) or not relative_path:
        raise ValueError("caminho relativo inválido")
    if "\\" in relative_path:
        raise ValueError("caminho relativo inválido")

    candidate = Path(relative_path)
    if (
        candidate.is_absolute()
        or candidate.as_posix() != relative_path
        or any(part in {"", ".", ".."} for part in candidate.parts)
    ):
        raise ValueError("caminho relativo inválido")

    candidate_path = root / candidate
    try:
        candidate_path.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise FileNotFoundError(relative_path) from error

    resolved_relative = dashboard_artifact_relative_path(candidate_path, root)
    if resolved_relative is None:
        raise ValueError("artefato fora dos caminhos suportados")
    if resolved_relative != relative_path:
        raise ValueError("caminho não canônico")

    data = collect_dashboard_data(root)
    if relative_path not in dashboard_openable_paths(data, root):
        raise ValueError("artefato não está disponível no painel atual")
    return root / resolved_relative


def open_artifact(
    root: Path,
    relative_path: str,
    *,
    user_agent: str = "",
    orca_executable: str | None = None,
    run: Callable[..., Any] | None = None,
    popen: Callable[..., Any] | None = None,
) -> str:
    """Open a current dashboard artifact in Orca or in the default app.

    Inside Orca's embedded Electron browser the artifact opens as a native
    Orca file tab. Any other browser uses the macOS default application.
    """
    target = resolve_openable_artifact(root, relative_path)
    if not _is_orca_browser(user_agent):
        command = ["/usr/bin/open", str(target)]
        try:
            launcher = popen or subprocess.Popen
            launcher(command, close_fds=True)
        except OSError as error:
            raise DefaultAppUnavailableError(
                "não foi possível abrir o artefato no aplicativo padrão"
            ) from error
        return "default_app"

    executable = orca_executable or shutil.which("orca")
    if not executable and ORCA_BUNDLE_CLI.is_file():
        executable = str(ORCA_BUNDLE_CLI)
    if not executable:
        raise OrcaUnavailableError("orca CLI indisponível")

    command = [
        executable,
        "file",
        "open",
        str(target),
        "--focus",
        "--json",
    ]
    try:
        runner = run or subprocess.run
        runner(
            command,
            cwd=Path(root).resolve(),
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise OrcaUnavailableError("não foi possível abrir o artefato no Orca") from error
    return "orca"


def create_server(
    root: Path, port: int = 8766
) -> ThreadingHTTPServer:
    """Create the loopback-only dashboard server."""
    root = Path(root).resolve()
    dashboard_path = root / "research/topics/conteudo_os.html"

    class DashboardHandler(BaseHTTPRequestHandler):
        def _expected_host(self) -> str:
            return f"127.0.0.1:{self.server.server_address[1]}"

        def _host_is_local(self) -> bool:
            return self.headers.get_all("Host", []) == [self._expected_host()]

        def _origin_is_local(self) -> bool:
            return self.headers.get_all("Origin", []) == [
                f"http://{self._expected_host()}"
            ]

        def _send_json(self, status: int, payload: dict[str, str]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if not self._host_is_local():
                self._send_json(403, {"detail": "host não autorizado"})
                return
            if urlsplit(self.path).path != "/":
                self._send_json(404, {"detail": "rota não encontrada"})
                return
            try:
                resolved = dashboard_path.resolve(strict=True)
                resolved.relative_to(root)
                if not resolved.is_file():
                    raise FileNotFoundError(dashboard_path)
                body = resolved.read_bytes()
            except (OSError, RuntimeError, ValueError):
                self._send_json(404, {"detail": "painel não encontrado"})
                return

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            if not self._host_is_local() or not self._origin_is_local():
                self._send_json(403, {"detail": "origem não autorizada"})
                return
            if self.path != "/api/open":
                self._send_json(404, {"detail": "rota não encontrada"})
                return
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"detail": "content-type inválido"})
                return

            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) != 1:
                self._send_json(400, {"detail": "corpo da requisição inválido"})
                return
            try:
                length = int(lengths[0])
            except ValueError:
                self._send_json(400, {"detail": "corpo da requisição inválido"})
                return
            if length <= 0:
                self._send_json(400, {"detail": "corpo da requisição vazio"})
                return
            if length > MAX_REQUEST_BYTES:
                self._send_json(413, {"detail": "corpo da requisição muito grande"})
                return

            try:
                payload = json.loads(self.rfile.read(length))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"detail": "JSON inválido"})
                return
            if (
                not isinstance(payload, dict)
                or set(payload) != {"path"}
                or not isinstance(payload["path"], str)
            ):
                self._send_json(400, {"detail": "caminho de artefato inválido"})
                return

            try:
                opener = open_artifact(
                    root,
                    payload["path"],
                    user_agent=self.headers.get("User-Agent", ""),
                )
            except DashboardInputError:
                self._send_json(503, {"detail": "dados do painel inválidos"})
            except (FileNotFoundError, ValueError):
                self._send_json(404, {"detail": "artefato indisponível"})
            except OrcaUnavailableError:
                self._send_json(503, {"detail": "não foi possível abrir o artefato no Orca"})
            except DefaultAppUnavailableError:
                self._send_json(
                    503,
                    {"detail": "não foi possível abrir o artefato no aplicativo padrão"},
                )
            else:
                self._send_json(202, {"status": "opening", "opener": opener})

    return ThreadingHTTPServer(("127.0.0.1", port), DashboardHandler)


def main() -> int:
    try:
        server = create_server(ROOT)
    except OSError as error:
        print(f"não foi possível iniciar o painel local: {error}", file=sys.stderr)
        return 1
    print("conteudo_os disponível em http://127.0.0.1:8766/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
