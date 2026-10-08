from types import SimpleNamespace

from linux_assistant import installer as inst


def fake_which(*present):
    return lambda name: f"/usr/bin/{name}" if name in present else None


def runner(lookup_rc=0, lookup_out="found", install_rc=0, installed=None, log=None):
    """Fake subprocess.run: lookups answer from the args, installs mark httrack present."""
    def run(cmd, **kwargs):
        if log is not None:
            log.append(cmd)
        if kwargs.get("capture_output"):
            return SimpleNamespace(returncode=lookup_rc, stdout=lookup_out)
        if installed is not None and install_rc == 0:
            installed.append("httrack")
        return SimpleNamespace(returncode=install_rc, stdout="")
    return run


def test_detect_package_manager():
    assert inst.detect_package_manager(fake_which("pacman"))["name"] == "pacman"
    assert inst.detect_package_manager(fake_which("apt-get", "pacman"))["name"] == "apt"
    assert inst.detect_package_manager(fake_which()) is None


def test_privileged_prefixes_sudo_unless_root():
    assert inst.privileged(["apt-get", "install"], euid=0) == ["apt-get", "install"]
    assert inst.privileged(["x"], euid=1000, which=fake_which("sudo")) == ["sudo", "x"]
    assert inst.privileged(["x"], euid=1000, which=fake_which("doas")) == ["doas", "x"]
    assert inst.privileged(["x"], euid=1000, which=fake_which()) is None


def test_already_installed_does_nothing():
    assert inst.ensure_httrack(which=fake_which("httrack"), run=lambda *a, **k: 1 / 0)


def test_asks_then_installs_on_yes():
    installed, log = [], []
    which = lambda n: "/x" if n in ("apt-get", "sudo") or (n == "httrack" and installed) else None
    prompts = []
    ok = inst.ensure_httrack(
        input_fn=lambda q: prompts.append(q) or "y", run=runner(installed=installed, log=log),
        which=which, interactive=True, euid=1000, is_nixos=False)
    assert ok and prompts and log[-1] == ["sudo", "apt-get", "install", "-y", "httrack"]


def test_no_means_no_install():
    log = []
    ok = inst.ensure_httrack(
        input_fn=lambda q: "n", run=runner(log=log), which=fake_which("pacman", "sudo"),
        interactive=True, euid=1000, is_nixos=False)
    assert not ok and all(c[0] != "sudo" for c in log)  # only the repo lookup ran


def test_non_interactive_needs_yes_flag():
    log = []
    kw = dict(run=runner(log=log), which=fake_which("dnf", "sudo"), interactive=False, euid=1000, is_nixos=False)
    assert not inst.ensure_httrack(**kw)
    assert all(c[0] != "sudo" for c in log)


def test_assume_yes_skips_prompt():
    installed = []
    which = lambda n: "/x" if n in ("apk",) or (n == "httrack" and installed) else None
    ok = inst.ensure_httrack(
        assume_yes=True, input_fn=lambda q: 1 / 0, run=runner(installed=installed),
        which=which, interactive=False, euid=0, is_nixos=False)
    assert ok


def test_not_in_repos_is_not_offered():
    log = []
    ok = inst.ensure_httrack(
        assume_yes=True, run=runner(lookup_rc=1, log=log), which=fake_which("apt-get", "sudo"),
        interactive=True, euid=1000, is_nixos=False)
    assert not ok and len(log) == 1  # lookup only, never an install


def test_apk_lookup_needs_output():
    pm = inst.detect_package_manager(fake_which("apk"))
    assert not inst.in_repos(pm, runner(lookup_out=""))
    assert inst.in_repos(pm, runner(lookup_out="httrack-3.49"))


def test_nixos_never_installs_imperatively():
    ok = inst.ensure_httrack(assume_yes=True, run=lambda *a, **k: 1 / 0,
                             which=fake_which("nix", "apt-get"), is_nixos=True)
    assert not ok
