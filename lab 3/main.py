# write a program to implement conflict serializability you may take at least three transactions as a input file and check all the necessary conditions whether it is a complete serializability or not. 
from collections import defaultdict

def is_conflict(op1, op2):
    t1, type1, item1 = op1
    t2, type2, item2 = op2

    if t1 != t2 and item1 == item2:
        if type1 == 'W' or type2 == 'W':
            return True
    return False


def build_graph(schedule):
    graph = defaultdict(set)

    for i in range(len(schedule)):
        for j in range(i + 1, len(schedule)):
            if is_conflict(schedule[i], schedule[j]):
                t1 = schedule[i][0]
                t2 = schedule[j][0]
                graph[t1].add(t2)

    return graph


def has_cycle(graph):
    visited = set()
    rec_stack = set()

    def dfs(node):
        visited.add(node)
        rec_stack.add(node)

        for neighbor in graph[node]:
            if neighbor not in visited:
                if dfs(neighbor):
                    return True
            elif neighbor in rec_stack:
                return True

        rec_stack.remove(node)
        return False

    for node in list(graph.keys()):
        if node not in visited:
            if dfs(node):
                return True

    return False

def read_schedule_from_file(filename):
    schedule = []
    with open(filename, 'r') as file:
        for line in file:
            parts = line.strip().split()
            if len(parts) == 3:
                t, op, item = parts
                schedule.append((t, op, item))
    return schedule

def check_conflict_serializable(schedule):
    graph = build_graph(schedule)

    print("Precedence Graph:")
    for k, v in graph.items():
        print(f"{k} -> {list(v)}")

    if has_cycle(graph):
        print("\n❌ Schedule is NOT conflict serializable")
    else:
        print("\n✅ Schedule IS conflict serializable")


schedule = read_schedule_from_file("noConf.txt")
# schedule = read_schedule_from_file("conf.txt")

check_conflict_serializable(schedule)