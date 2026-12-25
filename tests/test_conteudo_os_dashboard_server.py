import http.client
import importlib
import json
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

import pytest


def _service_module():
    try:
        return importlib.import_module("scripts.conteudo_os_dashboard_server")
    except ModuleNotFoundError as error:
        if error.name != "scripts.conteudo_os_dashboard_server":
            raise
        pytest.fail("local dashboard server is not implemented yet", pytrace=False)


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def service_root(tmp_path):
    root = tmp_path / "projeto com espaço"
    _write(
        root / "research/topics/topics_2026-12-24.yaml",
        "topics:\n"
        "  - id: active_topic\n"
        "    title: Active topic\n"
        "    status: ready_for_research\n"
        "    signals: [attached_signal, unicode_signal]\n"
        "    evidence_brief_path: research/briefs/current.md\n"
        "    draft_file: content/drafts/current.md\n",
    )
    _write(
        root / "research/signals/signals_2026-12-24.yaml",
        "signals:\n"
        "  - {id: attached_signal, title: Attached}\n"
        "  - {id: unassigned_signal, title: Unassigned, status: discovered}\n",
    )
    _write(
        root / "research/signals/signals_2026-12-24 café.yaml",
        "signals:\n- {id: unicode_signal, title: Unicode path}\n",
    )
    _write(root / "research/briefs/current.md", "brief")
    _write(root / "content/drafts/current.md", "draft")
    _write(root / "content/backlog.md", "backlog")
    _write(root / "research/topics/conteudo_os.html", "<!doctype html><title>dashboard</title>")
    _write(root / "research/topics/archive/unlinked.yaml", "topics: []\n")
    return root


@contextmanager
def _running_server(module, root: Path):
    server = module.create_server(root, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


ORCA_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/156.0.8078.129 Electron/45.6.1 Safari/537.36"
)
EXTERNAL_BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Safari/605.1.15"
)


def _request(server, method: str, path: str, *, body=None, headers=None):
    host, port = server.server_address
    connection = http.client.HTTPConnection(host, port, timeout=3)
    request_headers = {
        "Host": f"{host}:{port}",
        "Origin": f"http://{host}:{port}",
        "User-Agent": ORCA_USER_AGENT,
    }
    if body is not None:
        request_headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode("utf-8")
    request_headers.update(headers or {})
    connection.request(method, path, body=body, headers=request_headers)
    response = connection.getresponse()
    payload = response.read()
    result = (response.status, payload, response.getheader("Content-Type"))
    connection.close()
    return result


def test_server_binds_to_loopback_by_default(service_root):
    module = _service_module()

    server = module.create_server(service_root, port=0)
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()


def test_server_serves_dashboard_at_root(service_root):
    module = _service_module()

    with _running_server(module, service_root) as server:
        status, body, content_type = _request(server, "GET", "/")

    assert status == 200
    assert body == b"<!doctype html><title>dashboard</title>"
    assert content_type.startswith("text/html")


def test_open_route_invokes_orca_for_current_artifact(service_root, monkeypatch):
    module = _service_module()
    calls = []
    monkeypatch.setattr(module.shutil, "which", lambda name: "/opt/homebrew/bin/orca")
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **kwargs: calls.append((command, kwargs)),
    )

    with _running_server(module, service_root) as server:
        status, body, _ = _request(
            server,
            "POST",
            "/api/open",
            body={"path": "research/topics/topics_2026-12-24.yaml"},
        )

    assert status == 202
    assert json.loads(body) == {"status": "opening", "opener": "orca"}
    assert calls == [
        (
            [
                "/opt/homebrew/bin/orca",
                "file",
                "open",
                str((service_root / "research/topics/topics_2026-12-24.yaml").resolve()),
                "--focus",
                "--json",
            ],
            {
                "cwd": service_root,
                "check": True,
                "capture_output": True,
                "text": True,
            },
        )
    ]


def test_open_route_rejects_artifact_after_topic_leaves_dashboard(
    service_root, monkeypatch
):
    module = _service_module()
    process_calls = []
    topic_path = service_root / "research/topics/topics_2026-12-24.yaml"
    monkeypatch.setattr(module.shutil, "which", lambda name: "/opt/homebrew/bin/orca")
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **kwargs: process_calls.append((command, kwargs)),
    )

    with _running_server(module, service_root) as server:
        initially_openable = _request(
            server,
            "POST",
            "/api/open",
            body={"path": "content/drafts/current.md"},
        )[0]
        topic_text = topic_path.read_text(encoding="utf-8")
        topic_path.write_text(
            topic_text.replace(
                "status: ready_for_research", "status: approved", 1
            ),
            encoding="utf-8",
        )
        no_longer_openable = _request(
            server,
            "POST",
            "/api/open",
            body={"path": "content/drafts/current.md"},
        )[0]

    assert initially_openable == 202
    assert no_longer_openable == 404
    assert len(process_calls) == 1


def test_open_route_preserves_spaced_unicode_path(service_root, monkeypatch):
    module = _service_module()
    calls = []
    relative_path = "research/signals/signals_2026-12-24 café.yaml"
    monkeypatch.setattr(module.shutil, "which", lambda name: "/opt/homebrew/bin/orca")
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **kwargs: calls.append((command, kwargs)),
    )

    with _running_server(module, service_root) as server:
        status, _, _ = _request(
            server,
            "POST",
            "/api/open",
            body={"path": relative_path},
        )

    assert status == 202
    expected_path = str((service_root / relative_path).resolve())
    assert calls[0][0][3] == expected_path
    assert calls[0][0][3].endswith("signals_2026-12-24 café.yaml")


def test_open_route_rejects_missing_unlisted_traversing_absolute_and_external_symlink_paths(
    service_root, tmp_path, monkeypatch
):
    module = _service_module()
    outside = _write(tmp_path / "outside.yaml", "topics: []\n")
    symlink = service_root / "research/topics/topics_external.yaml"
    symlink.symlink_to(outside)
    process_calls = []
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **kwargs: process_calls.append((command, kwargs)),
    )
    paths = [
        "research/topics/topics_missing.yaml",
        "research/topics/archive/unlinked.yaml",
        "../outside.yaml",
        str(service_root / "research/topics/topics_2026-12-24.yaml"),
        "research/topics/topics_external.yaml",
    ]

    with _running_server(module, service_root) as server:
        statuses = [
            _request(server, "POST", "/api/open", body={"path": path})[0]
            for path in paths
        ]

    assert statuses == [404, 404, 404, 404, 404]
    assert process_calls == []


def test_open_route_rejects_foreign_host_and_origin(service_root, monkeypatch):
    module = _service_module()
    process_calls = []
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **kwargs: process_calls.append((command, kwargs)),
    )

    with _running_server(module, service_root) as server:
        host, port = server.server_address
        path = "research/topics/topics_2026-12-24.yaml"
        bad_host = _request(
            server,
            "POST",
            "/api/open",
            body={"path": path},
            headers={"Host": f"evil.example:{port}"},
        )[0]
        bad_origin = _request(
            server,
            "POST",
            "/api/open",
            body={"path": path},
            headers={"Origin": "https://evil.example"},
        )[0]

    assert bad_host == 403
    assert bad_origin == 403
    assert process_calls == []


def test_open_route_uses_orca_bundle_cli_when_not_in_path(service_root, monkeypatch):
    module = _service_module()
    embedded_cli = service_root / "Orca.app/Contents/Resources/bin/orca"
    embedded_cli.parent.mkdir(parents=True)
    embedded_cli.write_text("#!/bin/sh\n", encoding="utf-8")
    calls = []
    monkeypatch.setattr(module.shutil, "which", lambda name: None)
    monkeypatch.setattr(module, "ORCA_BUNDLE_CLI", embedded_cli, raising=False)
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **kwargs: calls.append((command, kwargs)),
    )

    with _running_server(module, service_root) as server:
        status, _, _ = _request(
            server,
            "POST",
            "/api/open",
            body={"path": "research/topics/topics_2026-12-24.yaml"},
        )

    assert status == 202
    assert calls[0][0][0] == str(embedded_cli)
    assert calls[0][1]["cwd"] == service_root


def test_open_route_reports_missing_or_failing_orca_without_fallback(
    service_root, monkeypatch
):
    module = _service_module()
    process_calls = []
    fallback_calls = []
    monkeypatch.setattr(module.shutil, "which", lambda name: None)
    monkeypatch.setattr(
        module,
        "ORCA_BUNDLE_CLI",
        service_root / "Orca.app/Contents/Resources/bin/orca",
        raising=False,
    )
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda command, **kwargs: process_calls.append((command, kwargs)),
    )
    monkeypatch.setattr(
        module.subprocess,
        "Popen",
        lambda *args, **kwargs: fallback_calls.append((args, kwargs)),
    )

    with _running_server(module, service_root) as server:
        unavailable = _request(
            server,
            "POST",
            "/api/open",
            body={"path": "research/topics/topics_2026-12-24.yaml"},
        )[0]

        embedded_cli = service_root / "Orca.app/Contents/Resources/bin/orca"
        embedded_cli.parent.mkdir(parents=True)
        embedded_cli.write_text("#!/bin/sh\n", encoding="utf-8")
        process_calls.clear()
        monkeypatch.setattr(module.shutil, "which", lambda name: "/opt/homebrew/bin/orca")

        def fail(command, **kwargs):
            process_calls.append((command, kwargs))
            raise subprocess.CalledProcessError(1, command)

        monkeypatch.setattr(module.subprocess, "run", fail)
        failed = _request(
            server,
            "POST",
            "/api/open",
            body={"path": "research/topics/topics_2026-12-24.yaml"},
        )[0]

    assert unavailable == 503
    assert failed == 503
    assert len(process_calls) == 1
    assert process_calls[0][0][0] == "/opt/homebrew/bin/orca"
    assert fallback_calls == []


def test_open_route_uses_default_app_outside_orca_browser(service_root, monkeypatch):
    module = _service_module()
    launched = []
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda *args, **kwargs: pytest.fail("não deve chamar o Orca fora do Orca"),
    )
    monkeypatch.setattr(
        module.shutil,
        "which",
        lambda name: "/opt/homebrew/bin/orca" if name == "orca" else None,
    )
    monkeypatch.setattr(
        module.subprocess,
        "Popen",
        lambda command, **kwargs: launched.append((command, kwargs)),
    )
    path = "research/topics/topics_2026-12-24.yaml"

    with _running_server(module, service_root) as server:
        status, body, _ = _request(
            server,
            "POST",
            "/api/open",
            body={"path": path},
            headers={"User-Agent": EXTERNAL_BROWSER_USER_AGENT},
        )

    assert status == 202
    assert json.loads(body) == {"status": "opening", "opener": "default_app"}
    assert launched == [
        (
            ["/usr/bin/open", str((service_root / path).resolve())],
            {"close_fds": True},
        )
    ]


def test_open_route_reports_default_app_failure(service_root, monkeypatch):
    module = _service_module()

    def fail(command, **kwargs):
        raise OSError("open indisponível")

    monkeypatch.setattr(module.subprocess, "Popen", fail)

    with _running_server(module, service_root) as server:
        status, body, _ = _request(
            server,
            "POST",
            "/api/open",
            body={"path": "research/topics/topics_2026-12-24.yaml"},
            headers={"User-Agent": EXTERNAL_BROWSER_USER_AGENT},
        )

    assert status == 503
    assert json.loads(body) == {
        "detail": "não foi possível abrir o artefato no aplicativo padrão"
    }
