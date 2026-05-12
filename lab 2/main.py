import json
import math
def load_database_stats(filename):
    with open(filename, 'r') as f:
        data = json.load(f)
    return data['tables']

def display_tables(tables):
    print("Available tables:")
    for table in tables:
        print(f"- {table['name']}: {table['rows']} rows, {table['blocks']} blocks")


def external_sort_cost(b, m):
    val = b/m
    log_val = math.log(val, m - 1)
    return 2 * b * (1 + math.ceil(log_val))

def linear_search_cost(table):
        return table['blocks']

def binary_search_cost(table):
    return math.ceil(math.log2(table['blocks']))

def get_join_costs(table1, table2):
    costs = {}
    cost_nl1 = table1['blocks'] + table1['rows'] * table2['blocks']
    costs['Nested Loop ({} outer, {} inner)'.format(table1['name'], table2['name'])] = cost_nl1
    
    cost_nl2 = table1['blocks'] + table1['blocks'] * table2['blocks']
    costs['Block Nested Loop ({} outer, {} inner)'.format(table1['name'], table2['name'])] = cost_nl2
    cost_sort = external_sort_cost(table1['blocks'], 100) + external_sort_cost(table2['blocks'], 100)
    cost_indexed = table1['blocks'] + table1['rows'] * 3
    costs['Indexed Join'] = cost_indexed
    cost_merge = cost_sort + table1['blocks'] + table2['blocks']
    costs['Merge Join'] = cost_merge
    cost_hash = table1['blocks'] + table2['blocks']
    costs['Hash Join'] = cost_hash
    
    return costs

def main():
    filename = 'database_stats.json'
    tables = load_database_stats(filename)
    
    if tables is None or len(tables) < 5:
        print("Error: At least 5 tables required in the database stats.")
        return
    
    display_tables(tables)
    
    table_dict = {table['name']: table for table in tables}
    
    table1_name = input("Enter first table name: ").strip()
    table2_name = input("Enter second table name: ").strip()
    
    if table1_name not in table_dict:
        print(f"Error: Table '{table1_name}' not found.")
        return
    if table2_name not in table_dict:
        print(f"Error: Table '{table2_name}' not found.")
        return
    if table1_name == table2_name:
        print("Error: Cannot join a table with itself.")
        return
    
    table1 = table_dict[table1_name]
    table2 = table_dict[table2_name]
    
    costs = get_join_costs(table1, table2)
    
    print(f"\nJoin costs for {table1_name} and {table2_name}:")
    for method, cost in costs.items():
        print(f"- {method}: {cost}")
    
    min_cost = min(costs.values())
    best_methods = [method for method, cost in costs.items() if cost == min_cost]
    
    print(f"\nMost cost-effective join method(s): {', '.join(best_methods)} with cost {min_cost}")

    for table in tables:
        print(f"\nAccess costs for table: {table['name']}")
        cost_external = external_sort_cost(table['blocks'], 100)
        print(f"Table: {table['name']}, External Sort Cost: {cost_external} blocks")
        cost_linear = linear_search_cost(table)
        print(f"Table: {table['name']}, Linear Search Cost: {cost_linear} blocks")
        cost_binary = binary_search_cost(table)
        print(f"Table: {table['name']}, Binary Search Cost: {cost_binary} blocks")

if __name__ == "__main__":
    main()
