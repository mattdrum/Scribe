"""Deterministic schema-property coverage for the review-only record model."""
import random
from check import (MAX_RECORD_BYTES, MAX_STRING_BYTES, TableBudget, counted,
                   pack_record, u, unpack_record)


def checked_count(n, method):
    budget = TableBudget()
    charge=getattr(budget,method)
    charge(n)
    try:
        charge(1)
    except ValueError:
        return
    raise AssertionError((method,n))


def rejected(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("unexpected admission")


def check_limits():
    last = "é" * (MAX_STRING_BYTES // 2)
    r = {"form": 1, "edition": 1, "fields": [[1, 1, last]]}
    assert unpack_record(pack_record(r)) == r
    rejected(lambda: pack_record({**r, "fields": [[1, 1, last + "x"]]}))
    # A bounded text field one byte past its cap does not consume its next sibling.
    oversized = (last + "x").encode()
    parsed = unpack_record(bytes([2, 0, 1, 1, 2, 1, 1])
                           + counted(oversized) + bytes([2, 9, 1, 1]))
    assert parsed["fields"] == [[1, 1, {"malformed": oversized.hex()}], [2, 9, 1]]
    r["fields"] = [[i, 1, "X" * MAX_STRING_BYTES] for i in range(1, 8)]
    r["fields"].append([8, 1, "Y" * (MAX_STRING_BYTES - (5 + 8 * 4))])
    data = pack_record(r)
    assert len(data) == MAX_RECORD_BYTES
    assert unpack_record(data) == r
    # Update the last field's length as well: the larger record is fully framed.
    size = len(r["fields"][-1][2])
    prefix = data[:-(size + len(u(size)))]
    rejected(lambda: unpack_record(prefix + counted(b"Y" * (size + 1))))
    r["fields"][-1][-1] += "Y"
    rejected(lambda: pack_record(r))


def main():
    check_limits()
    rng = random.Random(51)
    n = 30_000
    for _ in range(n):
        rows = []
        for i in range(rng.randrange(6)):
            rows.append([[1,1,rng.choice(("", "Exercise", "Longer value", "Dépôt"))],
                         [2,9,rng.randrange(2)], [3,2,rng.randrange(-100_000,100_000)]])
        record = {"form":1,"edition":rng.randrange(1,256),"fields":[
            [4,3,rng.randrange(-1_000,40_000)],
            [7,8,rows],
            [9,10,sorted(rng.sample(range(1,256),rng.randrange(6)))]]}
        if rng.randrange(2):
            record["drill"] = rng.choice((1,2,3))
        raw = pack_record(record)
        assert unpack_record(raw)==record
        try:
            unpack_record(raw + b"\x00")
        except ValueError:
            pass
        else:
            raise AssertionError("accepted trailing byte")
    checked_count(256,"charge_rows")
    checked_count(4096,"charge_cells")
    print(f"{n:,} constructively generated schema round trips and {n:,} trailing-byte rejections; row, cell, UTF-8 string and logical record caps at/one-past.")


if __name__ == "__main__":
    main()
