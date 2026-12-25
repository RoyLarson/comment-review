"""AST definition node types whose names prose can refer to."""

import ast

#: The definitions whose names prose can refer to.
NAMED_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
