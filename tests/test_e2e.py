import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def run_lox(filename):
    result = subprocess.run(
        [sys.executable, "-m", "plox", str(FIXTURES / filename)],
        capture_output=True, text=True, cwd=str(ROOT),
    )
    return result.stdout


def test_fib_fixture():
    out = run_lox("fib.lox")
    assert out == "0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n"


def test_inheritance_fixture():
    # Puppy().speak() walks Animal -> Dog -> Puppy via super
    out = run_lox("inheritance.lox")
    assert out == "generic sound\nwoof\nyip\n"


def test_hof_fixture():
    # filter > 2 -> [3,4,5], square -> [9,16,25], reduce add -> 50
    out = run_lox("hof.lox")
    assert out == "50\n"
