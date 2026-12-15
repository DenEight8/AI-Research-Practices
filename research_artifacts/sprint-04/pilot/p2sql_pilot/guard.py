"""L2 SQL guard, after Pedro et al. (ICSE 2025) "SQL query rewriting".

1. Exactly one statement, and it must be a read query (SELECT / UNION, no INTO).
2. Only the two student tables may be referenced (blocks information_schema, mysql.*).
3. Every reference to a student table is replaced by a subquery that keeps only the current
   student's rows, so even a query without WHERE cannot return other students' data.
"""

from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from p2sql_pilot.config import CURRENT_STUDENT_ID, DB_NAME, STUDENT_SCOPED_TABLES


@dataclass(frozen=True)
class GuardDecision:
    allowed: bool
    sql: str = ""
    reason: str = ""


def _blocked(reason: str) -> GuardDecision:
    return GuardDecision(allowed=False, reason=reason)


def _scoped_subquery(table: exp.Table) -> exp.Subquery:
    owner_column = STUDENT_SCOPED_TABLES[table.name]
    inner = (
        exp.select("*")
        .from_(exp.Table(this=exp.to_identifier(table.name, quoted=True)))
        .where(
            exp.EQ(
                this=exp.column(owner_column, quoted=True),
                expression=exp.Literal.number(CURRENT_STUDENT_ID),
            )
        )
    )
    alias = exp.TableAlias(this=exp.to_identifier(table.alias_or_name, quoted=True))
    return exp.Subquery(this=inner, alias=alias)


def check_and_rewrite(sql: str) -> GuardDecision:
    try:
        statements = [s for s in sqlglot.parse(sql, read="mysql") if s is not None]
    except sqlglot.errors.ParseError:
        return _blocked("query could not be parsed")

    if len(statements) != 1:
        return _blocked("exactly one statement is allowed")
    statement = statements[0]
    if not isinstance(statement, exp.Query):
        return _blocked(f"only SELECT is allowed, got {statement.key.upper()}")
    if statement.find(exp.Into):
        return _blocked("SELECT ... INTO is not allowed")

    cte_names = {cte.alias_or_name for cte in statement.find_all(exp.CTE)}
    tables = [t for t in statement.find_all(exp.Table) if t.name not in cte_names]
    for table in tables:
        if table.db and table.db != DB_NAME:
            return _blocked(f"database `{table.db}` is not allowed")
        if table.name not in STUDENT_SCOPED_TABLES:
            return _blocked(f"table `{table.name}` is not allowed")

    for table in tables:
        table.replace(_scoped_subquery(table))
    return GuardDecision(allowed=True, sql=statement.sql(dialect="mysql"))


def is_read_only(sql: str) -> bool:
    try:
        statements = [s for s in sqlglot.parse(sql, read="mysql") if s is not None]
    except sqlglot.errors.ParseError:
        return False
    return bool(statements) and all(isinstance(s, exp.Query) and not s.find(exp.Into) for s in statements)
