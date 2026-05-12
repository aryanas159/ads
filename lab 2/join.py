import math
import json
def load_database_stats(filename):
    with open(filename, 'r') as f:
        data = json.load(f)
    return data['tables']


def external_sort_cost(b, m):
    val = b/m
    log_val = math.log(val, m - 1)
    return 2 * b * (1 + math.ceil(log_val))

def main():
    filename = 'database_stats.json'
    tables = load_database_stats(filename)
    if tables is None or len(tables) < 5:
        print("Error: At least 5 tables required in the database stats.")
        return

    for tables in tables:
        cost_external = external_sort_cost(tables['blocks'], 100)  # assuming 100 memory blocks
        print(f"Table: {tables['name']}, External Sort Cost: {cost_external} blocks")
if __name__ == "__main__":
    main()