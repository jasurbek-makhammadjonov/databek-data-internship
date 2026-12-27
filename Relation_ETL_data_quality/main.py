from etl.extract import extract
from etl.load import load
from etl.transform import transform


def main() -> None:
    frames = extract()
    fact, skills = transform(frames)
    load(fact, skills)
    print("Tayyor.")


if __name__ == "__main__":
    main()
