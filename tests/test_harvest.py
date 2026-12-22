from unittest.mock import MagicMock

import requests

from linux_assistant import harvest as h


def _resp(html, content_type="text/html"):
    r = MagicMock()
    r.text = html
    r.content = html.encode("utf-8")
    r.headers = {"Content-Type": content_type}
    r.raise_for_status.return_value = None
    return r


def test_extract_mediawiki_content():
    html = '<html><body><nav>menu</nav><div id="mw-content-text">Hello World</div></body></html>'
    assert h.extract_text(html) == "Hello World"


def test_extract_falls_back_to_body_for_non_mediawiki():
    html = "<html><body><header>x</header><p>LFS intro</p><script>bad()</script></body></html>"
    assert h.extract_text(html) == "LFS intro"


def test_extract_strips_edit_markers_and_keeps_paragraph_lines():
    html = '<div id="mw-content-text"><p>One [edit]</p><p>Two   spaced</p></div>'
    assert h.extract_text(html) == "One\nTwo spaced"


def test_extract_empty_returns_none():
    assert h.extract_text('<html><body><div id="mw-content-text"></div></body></html>') is None


def test_fetch_success(mocker):
    get = mocker.patch("requests.get", return_value=_resp('<div id="mw-content-text">Hi</div>'))
    assert h.fetch("http://x") == "Hi"
    get.assert_called_once_with("http://x", timeout=h.config.REQUEST_TIMEOUT)


def test_fetch_reads_utf8_when_the_server_names_no_charset(mocker):
    res = requests.models.Response()
    res.status_code = 200
    res.headers["Content-Type"] = "text/html"
    res.encoding = "ISO-8859-1"  # what requests sets for text/html without a charset
    res._content = "<body><p>unit\u2019s \u201cstate\u201d</p></body>".encode("utf-8")
    mocker.patch("requests.get", return_value=res)
    assert h.fetch("http://x") == "unit\u2019s \u201cstate\u201d"


def test_extract_prefers_main_element():
    html = "<html><body><p>outside</p><main><p>inside</p></main></body></html>"
    assert h.extract_text(html) == "inside"


def test_fetch_plain_text_keeps_angle_brackets(mocker):
    md = "Run dinitctl start <service-name>\n\nDone"
    mocker.patch("requests.get", return_value=_resp(md, "text/plain; charset=utf-8"))
    assert h.fetch("http://x/README.md") == "Run dinitctl start <service-name>\nDone"


def test_fetch_request_exception(mocker):
    mocker.patch("requests.get", side_effect=requests.exceptions.RequestException("boom"))
    assert h.fetch("http://x") is None


def test_fetch_bad_status(mocker):
    r = MagicMock()
    r.raise_for_status.side_effect = requests.exceptions.HTTPError("404")
    mocker.patch("requests.get", return_value=r)
    assert h.fetch("http://x") is None


def test_harvest_writes_files_and_keeps_old_on_failure(tmp_path, mocker):
    def fake_get(url, timeout):
        if "bad" in url:
            raise requests.exceptions.RequestException("down")
        return _resp('<div id="mw-content-text">page for %s</div>' % url)

    mocker.patch("requests.Session.get", side_effect=lambda url, timeout: fake_get(url, timeout))
    (tmp_path / "broken.txt").write_text("old content")

    written = h.harvest(
        sources={"good": ["http://good/1", "http://good/2"], "broken": ["http://bad/1"]},
        out_dir=tmp_path,
        delay=0,
    )
    assert set(written) == {"good"}
    assert "page for http://good/1" in (tmp_path / "good.txt").read_text()
    assert (tmp_path / "broken.txt").read_text() == "old content"


def test_load_corpus_merges_raw_and_local(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "arch.txt").write_text("arch text")
    guide = tmp_path / "guide.txt"
    guide.write_text("guide text")
    corpus = h.load_corpus(raw, {"gentoo_guide": guide})
    assert corpus == {"arch": "arch text", "gentoo_guide": "guide text"}


def test_sources_cover_requested_docs_and_are_valid():
    from linux_assistant import config

    for name in ["alpine", "nixos", "dinit", "openrc", "runit", "systemd", "s6"]:
        assert config.SOURCES[name], name
    assert set(config.GROUPS["inits"]) <= set(config.SOURCES)
    assert set(config.GROUPS["distros"]) <= set(config.SOURCES)
    for name, urls in config.SOURCES.items():
        assert len(urls) == len(set(urls)), f"duplicate URL in {name}"
        assert all(u.startswith(("http://", "https://")) and ".." not in u for u in urls), name


def test_resolve_sources_expands_groups():
    from linux_assistant import config

    assert set(config.resolve_sources(["inits"])) == set(config.GROUPS["inits"])
    assert list(config.resolve_sources(["nixos"])) == ["nixos"]
