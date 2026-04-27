import sys


def main():
    if len(sys.argv) < 2:
        print("usage: python -m plox <file>")
        sys.exit(1)
    print("got file:", sys.argv[1])


if __name__ == "__main__":
    main()
