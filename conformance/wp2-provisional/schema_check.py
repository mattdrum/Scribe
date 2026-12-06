"""Deterministic schema-property coverage for the review-only record model."""
import random
from check import TableBudget, pack_record, unpack_record


def checked_count(n, method):
    budget = TableBudget()
    charge=getattr(budget,method)
    charge(n)
    try:
        charge(1)
    except ValueError:
        return
    raise AssertionError((method,n))


def main():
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
    print(f"{n:,} constructively generated schema round trips and {n:,} trailing-byte rejections; counters at/one-past.")


if __name__ == "__main__":
    main()
