import pytest

from linux_assistant import config, mirror as m


def test_mirrorable_skips_raw_text_hosts():
    urls = ["https://raw.githubusercontent.com/x/y/README.md", "https://skarnet.org/software/s6/index.html"]
    assert m.mirrorable(urls) == ["https://skarnet.org/software/s6/index.html"]


def test_build_command_denies_all_then_allows_pages_and_assets(tmp_path):
    urls = ["https://wiki.nixos.org/wiki/Flakes", "https://nix.dev/tutorials/nix-language"]
    cmd = m.build_command(urls, tmp_path / "out", tmp_path / "cache")
    assert cmd[0] == "httrack" and cmd[1:3] == urls
    assert cmd[cmd.index("-O") + 1] == f"{tmp_path / 'out'},{tmp_path / 'cache'}"
    filters = cmd[cmd.index("-*"):cmd.index(f"-r{config.MIRROR_DEPTH}")]
    assert filters[0] == "-*"  # last match wins, so the deny-all must come first
    assert "+wiki.nixos.org/*.css" in filters and "+wiki.nixos.org/*load.php*" in filters
    assert "+nix.dev/*.woff2" in filters
    assert filters[-2:] == ["+wiki.nixos.org/wiki/Flakes", "+nix.dev/tutorials/nix-language"]
    assert f"-r{config.MIRROR_DEPTH}" in cmd and "-s2" in cmd  # robots.txt respected


def test_mirror_requires_httrack(mocker, tmp_path):
    mocker.patch("linux_assistant.mirror.ensure_httrack", return_value=False)
    with pytest.raises(SystemExit, match="HTTrack is not installed"):
        m.mirror({"x": ["https://example.com/a"]}, tmp_path, tmp_path / "c")


def test_mirror_runs_httrack_per_source_and_writes_index(mocker, tmp_path):
    mocker.patch("linux_assistant.mirror.ensure_httrack", return_value=True)
    calls = []

    def fake_run(cmd):
        calls.append(cmd)
        out = tmp_path / "out" / "alpha" / "example.com"
        out.mkdir(parents=True, exist_ok=True)
        (out / "a.html").write_text(
            "<!-- Mirrored from example.com/a by HTTrack Website Copier/3.x -->"
            "<html><head><title> Page  A </title></head></html>"
        )
        return mocker.Mock(returncode=0)

    sources = {
        "alpha": ["http://example.com/a"],
        "rawonly": ["https://raw.githubusercontent.com/x/README.md"],
    }
    done = m.mirror(sources, tmp_path / "out", tmp_path / "cache", runner=fake_run)
    assert list(done) == ["alpha"] and len(calls) == 1
    index = (tmp_path / "out" / "index.html").read_text()
    assert 'href="alpha/example.com/a.html">Page A</a>' in index
    assert 'href="http://example.com/a">original</a>' in index  # keeps the real scheme


def test_build_index_with_empty_dir(tmp_path):
    path = m.build_index(tmp_path / "none", {})
    assert "Nothing mirrored yet" in path.read_text()
