"""Central configuration shared by every stage of the pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --- Sources -----------------------------------------------------------------
# name -> list of URLs. Each source becomes data/raw/<name>.txt
# A URL may be an HTML page (MediaWiki, man pages, manuals) or a raw text/markdown
# file (e.g. raw.githubusercontent.com); both are handled by harvest.py.


def _pages(base: str, *names: str) -> list:
    """base + each name, for sites with many sibling pages (man pages, wikis)."""
    return [base + n for n in names]


_ALPINE = "https://wiki.alpinelinux.org/wiki/"
_ARCH = "https://wiki.archlinux.org/title/"
_GENTOO = "https://wiki.gentoo.org/wiki/"
_NIXWIKI = "https://wiki.nixos.org/wiki/"
_SYSTEMD = "https://www.freedesktop.org/software/systemd/man/latest/"
_RUNIT = "http://smarden.org/runit/"
_S6 = "https://skarnet.org/software/"
_DINIT = "https://davmac.org/projects/dinit/manpages/"

SOURCES = {
    # --- Distributions -------------------------------------------------------
    "gentoo": [
        "https://wiki.gentoo.org/wiki/Handbook:AMD64/Full/Installation",
        "https://wiki.gentoo.org/wiki/AMD64/CPU_Flags",
        "https://wiki.gentoo.org/wiki/Kernel/Configuration",
    ],
    "arch": ["https://wiki.archlinux.org/title/Installation_guide"],
    "alpine": _pages(
        _ALPINE,
        "Installation",
        "Alpine_setup_scripts",
        "Alpine_Linux_package_management",
        "Enable_Community_Repository",
        "Alpine_Linux:FAQ",
        "Comparison_with_other_distros",
        "Networking",
        "Setting_up_a_new_user",
        "Upgrading_Alpine",
        "Alpine_Linux_in_a_chroot",
        "Writing_Init_Scripts",
        "OpenRC",
    ),
    "nixos": [
        "https://nixos.org/manual/nixos/stable/",  # the full NixOS manual (single page)
        "https://nix.dev/tutorials/nix-language",
        *_pages(
            _NIXWIKI,
            "NixOS",
            "NixOS_system_configuration",
            "Flakes",
            "Home_Manager",
            "Nixpkgs",
            "Overlays",
            "Networking",
            "Bootloader",
            "FAQ",
        ),
    ],
    "chimera": [
        *_pages(
            "https://chimera-linux.org/docs/",
            "",
            "history",
            "installation",
            "installation/images",
            "installation/prepare",
            "installation/boot",
            "installation/partitioning",
            "installation/partitioning/encrypted",
            "installation/partitioning/zfs",
            "installation/filesystems",
            "installation/install",
            "apk",
            "apk/world",
            "apk/mirrors",
            "configuration",
            "configuration/post-installation",
            "configuration/services",
            "configuration/dbus",
            "configuration/seat",
            "configuration/sound",
            "configuration/bluetooth",
            "configuration/xorg",
            "configuration/desktops",
            "configuration/network",
            "configuration/network/firewall",
            "configuration/microcode",
            "configuration/ntp",
            "configuration/flatpak",
            "configuration/containers",
            "configuration/games",
            "configuration/musl",
            "faq",
        ),
        # Chimera's dinit service suite and user-service manager
        "https://raw.githubusercontent.com/chimera-linux/dinit-chimera/master/README.md",
        "https://raw.githubusercontent.com/chimera-linux/turnstile/master/README.md",
    ],
    "lfs": ["https://www.linuxfromscratch.org/lfs/view/stable/chapter01/introduction.html"],
    "crux": ["https://crux.nu/Main/Handbook3-7"],
    "slackware": ["https://docs.slackware.com/slackware:install"],

    # --- Init systems / service managers ---------------------------------------
    "systemd": [
        *_pages(
            _SYSTEMD,
            "systemd.html",
            "systemd.unit.html",
            "systemd.service.html",
            "systemd.exec.html",
            "systemd.kill.html",
            "systemd.resource-control.html",
            "systemd.timer.html",
            "systemd.socket.html",
            "systemd.mount.html",
            "systemd.path.html",
            "systemd.target.html",
            "systemd.special.html",
            "systemctl.html",
            "journalctl.html",
        ),
        *_pages(_ARCH, "Systemd", "Systemd/User", "Systemd/Timers", "Systemd/Journal"),
    ],
    "openrc": [
        *_pages(_GENTOO, "OpenRC", "OpenRC_to_systemd_Cheatsheet", "Handbook:AMD64/Working/Initscripts"),
        _ARCH + "OpenRC",
        _ALPINE + "OpenRC",
        *_pages(
            "https://raw.githubusercontent.com/OpenRC/openrc/master/",
            "README.md",
            "user-guide.md",
            "service-script-guide.md",
        ),
    ],
    "runit": [
        *_pages(
            _RUNIT,
            "",
            "faq.html",
            "runscripts.html",
            "useinit.html",
            "replaceinit.html",
            "runit.8.html",
            "runsvdir.8.html",
            "runsv.8.html",
            "sv.8.html",
            "chpst.8.html",
            "svlogd.8.html",
            "runsvchdir.8.html",
        ),
        "https://docs.voidlinux.org/config/services/index.html",
        "https://docs.voidlinux.org/config/services/logging.html",
        _ARCH + "Runit",
    ],
    "s6": [
        *_pages(
            _S6,
            "s6/index.html",
            "s6/overview.html",
            "s6/s6-svscan.html",
            "s6/s6-svscanctl.html",
            "s6/s6-supervise.html",
            "s6/s6-svc.html",
            "s6/s6-svstat.html",
            "s6/servicedir.html",
            "s6/scandir.html",
            "s6/s6-log.html",
            "s6-rc/index.html",
            "s6-rc/overview.html",
            "s6-rc/s6-rc-compile.html",
            "s6-rc/s6-rc.html",
            "s6-rc/s6-rc-init.html",
            "s6-rc/s6-rc-update.html",
            "s6-linux-init/index.html",
            "s6-linux-init/quickstart.html",
            "s6-linux-init/s6-linux-init-maker.html",
            "execline/index.html",
        ),
        _ARCH + "S6",
    ],
    "dinit": [
        "https://raw.githubusercontent.com/davmac314/dinit/master/README.md",
        *_pages(
            _DINIT,
            "dinit.8.html",
            "dinit-service.5.html",
            "dinitctl.8.html",
            "dinit-check.8.html",
            "dinit-monitor.8.html",
        ),
        "https://wiki.artixlinux.org/Main/Dinit",
    ],
    # Other inits you might meet in the wild
    "sysvinit": [
        "https://manpages.debian.org/bookworm/sysvinit-core/init.8.en.html",
        "https://manpages.debian.org/bookworm/sysvinit-core/inittab.5.en.html",
        "https://manpages.debian.org/bookworm/sysvinit-core/telinit.8.en.html",
    ],
    "busybox": ["https://busybox.net/downloads/BusyBox.html"],  # busybox init + inittab
    "upstart": [
        "http://upstart.ubuntu.com/getting-started.html",
        "http://upstart.ubuntu.com/cookbook/",
    ],
    "shepherd": ["https://www.gnu.org/software/shepherd/manual/shepherd.html"],  # GNU Guix's init
    "finit": [
        "https://raw.githubusercontent.com/troglobit/finit/master/README.md",
        "https://raw.githubusercontent.com/troglobit/finit/master/doc/config.md",
    ],
    "daemontools": [
        "https://cr.yp.to/daemontools.html",
        *_pages(
            "https://cr.yp.to/daemontools/",
            "supervise.html",
            "svscan.html",
            "svc.html",
            "svstat.html",
            "multilog.html",
        ),
    ],
    "init-overview": [
        _ARCH + "Init",
        "https://en.wikipedia.org/wiki/Init",
    ],
}

# Handy bundles for `harvest --only <group>`
GROUPS = {
    "inits": [
        "systemd", "openrc", "runit", "s6", "dinit", "sysvinit", "busybox",
        "upstart", "shepherd", "finit", "daemontools", "init-overview",
    ],
    "distros": ["gentoo", "arch", "alpine", "nixos", "chimera", "lfs", "crux", "slackware"],
}


def resolve_sources(names) -> dict:
    """Expand source and group names into {source: urls}. Raises KeyError if unknown."""
    selected = {}
    for name in names:
        for source in GROUPS.get(name, [name]):
            selected[source] = SOURCES[source]
    return selected


# Local, static documents that are always included (name -> path)
LOCAL_DOCS = {"gentoo_guide": ROOT / "data" / "base_guide.txt"}

# --- Paths -------------------------------------------------------------------
RAW_DIR = ROOT / "data" / "raw"
MIRROR_DIR = ROOT / "data" / "mirror"  # browsable, styled HTML copies (published as-is)
MIRROR_CACHE_DIR = ROOT / "data" / "mirror-cache"  # httrack cache/logs, kept out of MIRROR_DIR
VECTOR_DB_DIR = ROOT / "gentoo_db"
COLLECTION_NAME = "linux_knowledge"
LORA_OUTPUT_DIR = ROOT / "linux_expert_model"
TRAIN_RESULTS_DIR = ROOT / "linux_ai_results"

# --- Harvesting --------------------------------------------------------------
REQUEST_TIMEOUT = 30  # some doc sites (skarnet, davmac) are slow
REQUEST_DELAY_SECONDS = 2  # be polite to the wikis
USER_AGENT = "linux-assistant/0.1 (personal docs harvester)"

# --- Mirroring (HTTrack) -----------------------------------------------------
# Raw text/markdown hosts have no CSS to preserve, so they are not mirrored.
MIRROR_SKIP_HOSTS = {"raw.githubusercontent.com"}
# Besides the listed pages, only these asset types (plus MediaWiki's load.php, which
# serves the wiki CSS/JS) are fetched, so the mirror never crawls the whole site.
MIRROR_ASSET_EXTENSIONS = (
    "css", "js", "png", "jpg", "jpeg", "gif", "svg", "ico", "webp", "woff", "woff2", "ttf",
)
MIRROR_DEPTH = 3  # page -> stylesheet -> images/fonts that the stylesheet references
MIRROR_MAX_RATE = 100_000  # bytes/second, to be polite to the doc sites

# --- Chunking (kept small for 8GB RAM machines) ------------------------------
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 100

# --- Models ------------------------------------------------------------------
OLLAMA_MODEL = "phi3:mini"
BASE_MODEL = "TinyLlama/TinyLlama-1.1B-intermediate-step-1431k-3T"
MAX_TRAIN_TOKENS = 256
RAG_RESULTS = 3  # TinyLlama only has a 2048-token window, so fewer chunks than before
