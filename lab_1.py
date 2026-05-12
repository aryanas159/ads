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

def parse_where_clause(where_clause):
    """Convert WHERE clause conditions to relational algebra notation."""
    if not where_clause:
        return ""
    # Replace logical operators with relational algebra symbols (case-insensitive)
    where_clause = where_clause.strip()
    where_clause = where_clause.replace(" and ", " ∧ ")
    where_clause = where_clause.replace(" or ", " ∨ ")
    where_clause = where_clause.replace(" not ", " ¬ ")
    return where_clause

def join_statements_to_relational(from_statement):
    """Convert JOIN statements to relational algebra notation."""
    join_types = ["inner join", "left join", "right join", "full join", "cross join"]
    on_index = from_statement.lower().find(" on ")
    
    if on_index == -1:
        return from_statement.strip()
    
    before_on = from_statement[:on_index].strip()
    after_on = from_statement[on_index + 4:].strip()
    
    for join_type in join_types:
        join_index = before_on.lower().find(join_type)
        if join_index != -1:
            table1 = before_on[:join_index].strip()
            table2 = before_on[join_index + len(join_type):].strip()
            
            join_symbol = sql_to_relational_algebra.get(join_type.upper())
            if not join_symbol:
                raise ValueError(f"Unknown join type: {join_type}")
            
            formatted_statement = f"{table1} {join_symbol}_{{{after_on}}} {table2}"
            return formatted_statement
    
    return from_statement.strip()

def selection_operator(sql_statement):
    """Convert SQL SELECT statement to relational algebra expression."""
    # Remove trailing semicolon and normalize
    sql_statement = sql_statement.strip().rstrip(';')
    sql_lower = sql_statement.lower()
    
    select_index = sql_lower.find("select")
    from_index = sql_lower.find("from")
    where_index = sql_lower.find("where")
    
    if select_index == -1:
        raise ValueError("No SELECT clause found.")
    if from_index == -1:
        raise ValueError("No FROM clause found.")
    
    # Extract clauses preserving original case
    project_logic = sql_statement[select_index + 6: from_index].strip()
    from_logic = sql_statement[from_index + 5: where_index if where_index != -1 else len(sql_statement)].strip()
    
    conditional_logic = ""
    if where_index != -1:
        conditional_logic = sql_statement[where_index + 5:].strip()
        conditional_logic = parse_where_clause(conditional_logic)
    
    print("Project Logic:", project_logic)
    print("FROM Logic:", from_logic)
    print("Conditional Logic:", conditional_logic)
    
    formatted_from = join_statements_to_relational(from_logic)
    print("Formatted FROM Logic:", formatted_from)
    
    # Build relational algebra expression
    if conditional_logic:
        formatted_relational_algebra = f"σ_{{{conditional_logic}}} ({{{formatted_from}}})"
    else:
        formatted_relational_algebra = f"R_{{{formatted_from}}}"
    
    formatted_relational_algebra = f"π_{{{project_logic}}} ({formatted_relational_algebra})"
    print("Relational Algebra Expression:", formatted_relational_algebra)
    
    return formatted_relational_algebra

if __name__ == "__main__":
    selection_operator("SELECT column1, column2 FROM table INNER JOIN table2 ON table.id = table2.id WHERE value1 < value2 OR value3 = value4")