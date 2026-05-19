from pathlib import Path

from catboost import CatBoostClassifier


def main() -> None:
    # Minimal synthetic starter dataset. Replace with reviewed safe JSONL data later.
    x = [
        [1, 0, 0, 20, 0.0, 1, 0, 0, 0],
        [0, 1, 0, 20, 0.0, 0, 0, 0, 0],
        [0, 0, 2, 60, 0.4, 0, 0, 0, 0],
        [0, 0, 0, 60, 0.0, 0, 0, 0, 0],
    ]
    y = [1, 1, 0, 0]
    model = CatBoostClassifier(iterations=20, depth=2, learning_rate=0.2, verbose=False)
    model.fit(x, y)
    output = Path("models/final_privacy_catboost.cbm")
    output.parent.mkdir(parents=True, exist_ok=True)
    model.save_model(output)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
