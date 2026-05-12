sql_to_relational_algebra = {
    "SELECT": "π",  
    "FROM": "R",  
    "WHERE": "σ", 
    "JOIN": "⨝",
    "AND": "∧",
    "OR": "∨",
    "NOT": "¬",
    "UNION": "∪",
    "INTERSECT": "∩",
    "DIFFERENCE": "−",
    "INNER JOIN": "⨝",
    "LEFT JOIN": "⟕",
    "RIGHT JOIN": "⨝",
    "FULL JOIN": "⟗",
    "CROSS JOIN": "×"
}

def join_statements_to_relational(from_statement):
    join_types = ["inner join", "left join", "right join", "full join", "cross join"]
    on_index = from_statement.find(" on ")
    if on_index == -1:
        return from_statement.strip()
    before_on = from_statement[:on_index].strip()
    after_on = from_statement[on_index + 4:].strip()
    for join_type in join_types:
        join_index = before_on.lower().find(join_type)
        if join_index != -1:
            table1 = before_on[:join_index].strip()
            table2 = before_on[join_index + len(join_type):].strip()
            formatted_statement = f"{table1} {sql_to_relational_algebra[join_type.upper()]}_{{{after_on}}} {table2}"
            return formatted_statement
    return from_statement.strip()

def selection_operator(sql_statement):
    # SELECT {} FROM table_name WHERE condition;
    sql_statement = sql_statement.lower();
    final_ans = ""
    first_instance_opening_parenthesis = sql_statement.find("(")
    last_instance_closing_parenthesis = sql_statement.rfind(")")
    if first_instance_opening_parenthesis != -1 and last_instance_closing_parenthesis != -1:
        sql_statement = sql_statement[first_instance_opening_parenthesis + 1:last_instance_closing_parenthesis].strip()
        final_ans += " ("
        final_ans += selection_operator(sql_statement)
        final_ans += ") "

    select_index = sql_statement.find("select")
    from_index = sql_statement.find("from")
    where_index = sql_statement.find("where")
    if select_index == -1:
        print("No SELECT clause found.")
        return
    if from_index == -1:
        print("No FROM clause found.")
        return
    conditional_logic = ""
    from_logic = sql_statement[from_index + 5: where_index].strip() if where_index != -1 else sql_statement[from_index + 5:].strip()
    project_logic = sql_statement[select_index + 6: from_index].strip()
    if where_index == -1:
        print("No WHERE clause found.")
    else:
        conditional_logic = sql_statement[sql_statement.find("where") + 6: ]

        
        for key, value in sql_to_relational_algebra.items():
            if key in ["AND", "OR", "NOT"]:
                conditional_logic = conditional_logic.replace(f" {key.lower()} ", f" {value} ")
        conditional_logic = conditional_logic.strip()

    print("FROM Logic:", from_logic)
    # print("Conditional Logic:", conditional_logic)
    # print("Project Logic:", project_logic)
    formatted_from = join_statements_to_relational(from_logic)
    # print("Formatted FROM Logic:", formatted_from)

    formatted_relational_algebra = "";
    if conditional_logic:
        formatted_relational_algebra = f"σ_{{{conditional_logic}}} ({{{formatted_from}}})"
    else:
        formatted_relational_algebra = f"σ{{{formatted_from}}}"
    final_ans = f"π_{{{project_logic}}} ({formatted_relational_algebra})"
    return final_ans


def set_to_relational_algebra(sql_statement):
    sql_statement = sql_statement.strip().rstrip(';').lower()
    final_relational_algebra = ""
    for key in ["UNION", "INTERSECT", "DIFFERENCE"]:
        key_index = sql_statement.find(f" {key.lower()} ")
        if key_index != -1:
            current_sql_statement = sql_statement[:key_index].strip()
            next_sql_statement = sql_statement[key_index + len(key) + 2:].strip()
            formatted_current = selection_operator(current_sql_statement)
            formatted_next = selection_operator(next_sql_statement)
            final_relational_algebra =f"({formatted_current}) {sql_to_relational_algebra[key]} ({formatted_next})"

    if final_relational_algebra == "":
        final_relational_algebra = selection_operator(sql_statement)
    print("Final Relational Algebra Expression:", final_relational_algebra)
    

# set_to_relational_algebra("SELECT column1, column2 FROM table INNER JOIN table2 ON table.id = table2.id WHERE value1 < value2 or value3 = value4")


# set_to_relational_algebra("SELECT * from table1 UNION SELECT * from table2;")
# set_to_relational_algebra("SELECT c1, c2 from table1 INTERSECT SELECT * from table2 WHERE table1.c1 = table2.c1;")
set_to_relational_algebra("SELECT column1, column2 FROM table1 WHERE column1 operator (SELECT column1 FROM table2 WHERE condition) WHERE condition);")



#set_to_relational_algebra("SELECT * from table1")



