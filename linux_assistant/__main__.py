import argparse

from . import config


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="python -m linux_assistant",
        description="Harvest Linux docs, index them for RAG, fine-tune a model, and chat.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    h = sub.add_parser("harvest", help="download docs into data/raw/")
    h.add_argument("--only", nargs="+", metavar="SOURCE", choices=sorted(config.SOURCES),
                   help="harvest only these sources (default: all)")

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
        sources = {k: config.SOURCES[k] for k in args.only} if args.only else None
        harvest(sources)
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
