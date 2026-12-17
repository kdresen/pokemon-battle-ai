"""Run or resume the CS470 study from a source checkout."""

if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
    from pokemon_battle.study import main

    main()
