import argparse

from . import config


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="python -m linux_assistant",
        description="Harvest Linux docs, index them for RAG, fine-tune a model, and chat.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    h = sub.add_parser("harvest", help="download docs into data/raw/")
    h.add_argument("--only", nargs="+", metavar="SOURCE",
                   choices=sorted(config.SOURCES) + sorted(config.GROUPS),
                   help="harvest only these sources or groups, e.g. `--only nixos inits` "
                        "(default: all). Groups: " + ", ".join(sorted(config.GROUPS)))

    m = sub.add_parser("mirror", help="save styled, browsable copies of the docs (needs HTTrack)")
    m.add_argument("--only", nargs="+", metavar="SOURCE",
                   choices=sorted(config.SOURCES) + sorted(config.GROUPS),
                   help="mirror only these sources or groups (default: all)")
    m.add_argument("-y", "--yes", action="store_true",
                   help="install HTTrack from your distro's repos without asking, if it is missing")

    sv = sub.add_parser("serve", help="serve the mirrored docs in a browser")
    sv.add_argument("--port", type=int, default=8000)
    sv.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to share on your network")

    sub.add_parser("ingest", help="build/refresh the ChromaDB vector index (RAG)")

    t = sub.add_parser("train", help="LoRA fine-tune TinyLlama on the harvested docs")
    t.add_argument("--epochs", type=int, default=1)

    c = sub.add_parser("chat", help="talk to the assistant")
    c.add_argument("--backend", choices=["ollama", "lora"], default="ollama")
    c.add_argument("--no-rag", action="store_true", help="disable retrieval")

    sub.add_parser("update", help="harvest + ingest (what a weekly cron job should run)")

    args = p.parse_args(argv)

    if args.command == "harvest":
        from .harvest import harvest
        sources = config.resolve_sources(args.only) if args.only else None
        harvest(sources)
    elif args.command == "mirror":
        from .mirror import mirror
        mirror(config.resolve_sources(args.only) if args.only else None, assume_yes=args.yes)
    elif args.command == "serve":
        from .mirror import serve
        serve(port=args.port, host=args.host)
    elif args.command == "ingest":
        from .ingest import build_index
        build_index()
    elif args.command == "train":
        from .train import train
        train(epochs=args.epochs)
    elif args.command == "chat":
        from .chat import chat
        chat(args.backend, use_rag=not args.no_rag)
    elif args.command == "update":
        from .harvest import harvest
        from .ingest import build_index
        harvest()
        build_index()


if __name__ == "__main__":
    main()
