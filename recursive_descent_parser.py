# ==========================================================
#   RECURSIVE DESCENT PARSER
#   Works together with lexical_analyzer.py
#
#   Entry point:  run_parser(tokens, source_lines)
#     tokens       -> list of Token objects (last one is the "$" marker)
#     source_lines -> list of the user's original source lines
#
#   The parser follows the CFG exactly (left recursion removed / left
#   factored form is implemented as loops where the grammar is of the
#   form  X -> op Y X' | epsilon).
#
#   ALL syntax errors are collected (panic-mode recovery) and printed
#   at the end.  If there are none: "Code Parsed Correctly".
# ==========================================================

# ----------------------------------------------------------
#  Human friendly names for tokens (used in error messages)
# ----------------------------------------------------------
TOKEN_NAMES = {
    'IFTITAH': "'iftitah'",
    'IKHTITAM': "'ikhtitam'",
    'DOHRAO': "'dohrao'",
    'SHART': "'shart'",
    'MUTABADIL': "'mutabadil'",
    'DEGAR': "'degar'",
    'INDRAJ': "'indraj'",
    'IKHRAJ': "'ikhraj'",
    'DT': "a data type (adad / asharia / jumla)",
    'IDENTIFIER': "an identifier (e.g. .abc)",
    'FLOAT': "a float number",
    'DIGIT': "an integer number",
    'LETTER': "a string literal (\"...\")",
    'ARROW': "'->'",
    'EQUAL_EQUAL': "'=='",
    'NOT_EQUAL': "'!='",
    'LESS_EQUAL': "'<='",
    'GREATER_EQUAL': "'>='",
    'PLUS': "'+'",
    'MINUS': "'-'",
    'MULTIPLY': "'*'",
    'DIVIDE': "'/'",
    'MODULO': "'%'",
    'LPAREN': "'('",
    'RPAREN': "')'",
    'LBRACE': "'{'",
    'RBRACE': "'}'",
    'SEMICOLON': "';'",
    'COMMA': "','",
    'DOT': "'.'",
    'LESS': "'<'",
    'GREATER': "'>'",
    'NOT': "'!'",
    'AND': "'&'",
    'OR': "'|'",
    '$': "end of code",
}

# Tokens that can start a statement
STMT_START = ('DT', 'SHART', 'DOHRAO', 'INDRAJ', 'IKHRAJ')

# FIRST sets used for decisions
FIRST_H = ('IDENTIFIER', 'DIGIT', 'FLOAT', 'LETTER')
FIRST_COND = ('NOT',) + FIRST_H
FIRST_VALUE = ('LETTER', 'IDENTIFIER', 'DIGIT', 'FLOAT', 'LPAREN')

# Tokens that clearly start a value (used to detect a forgotten '->')
VALUE_START = ('DIGIT', 'FLOAT', 'LETTER')

# Error text used whenever a string takes part in an arithmetic operation
STRING_IN_ARITH_MSG = "String not allowed in arithmetic operations."

# Tokens at which panic-mode skipping must stop
SYNC_STOP = set(STMT_START) | {'SEMICOLON', 'LBRACE', 'RBRACE', '$',
                               'MUTABADIL', 'DEGAR', 'IKHTITAM'}

# Arithmetic operators allowed in a loop counter
ARITH_OPS = ('PLUS', 'MINUS', 'MULTIPLY', 'DIVIDE', 'MODULO')

class SyntaxIssue:
    def __init__(self, line_no, code, message):
        self.line_no = line_no
        self.code = code
        self.message = message
        self._cond_ops = 0


class RecursiveDescentParser:

    def __init__(self, tokens, source_lines):
        self.tokens = list(tokens)
        # safety: make sure the end marker exists
        if not self.tokens or self.tokens[-1].token_type != '$':
            end_line = self.tokens[-1].line_no if self.tokens else 1
            self.tokens.append(_make_end_token(end_line))
        self.source_lines = source_lines
        self.pos = 0
        self.errors = []
        self._error_positions = set()
        self._error_keys = set()

    # ------------------------------------------------------
    #  Basic helpers
    # ------------------------------------------------------
    @property
    def cur(self):
        return self.tokens[self.pos]

    @property
    def cur_type(self):
        return self.tokens[self.pos].token_type

    def advance(self):
        if self.cur_type != '$':
            self.pos += 1

    def found_text(self):
        tok = self.cur
        if tok.token_type == '$':
            return "end of code"
        return f"'{tok.lexeme}'"

    def source_line(self, line_no):
        if 1 <= line_no <= len(self.source_lines):
            return self.source_lines[line_no - 1].strip()
        return ""

    def report(self, message, use_prev_line=False, force=False):
        """Record a syntax error (cascade errors on the same token are
        suppressed so only the real cause is shown)."""
        tok = self.cur
        line_no = tok.line_no

        # A missing token is normally noticed on the NEXT line, but the
        # mistake is at the end of the previous one.
        if use_prev_line and self.pos > 0:
            prev = self.tokens[self.pos - 1]
            if prev.line_no < tok.line_no:
                line_no = prev.line_no

        key = (line_no, message)
        if key in self._error_keys:
            return
        if not force and tok.token_type != '$' and self.pos in self._error_positions:
            return

        self._error_keys.add(key)
        self._error_positions.add(self.pos)
        self.errors.append(
            SyntaxIssue(line_no, self.source_line(line_no), message))

    def expect(self, ttype, context="", sync=False, force=False):
        """Consume token of type `ttype`.  If it is not there, report a
        'missing' error (token is virtually inserted, nothing consumed).
        With sync=True, junk tokens before the expected one are skipped."""
        if self.cur_type == ttype:
            tok = self.cur
            self.advance()
            return tok

        want = TOKEN_NAMES.get(ttype, ttype)
        msg = f"Missing {want}"
        if context:
            msg += f" {context}"
        msg += f". Found {self.found_text()} instead."
        self.report(msg, use_prev_line=True, force=force)

        if sync:
            while self.cur_type != ttype and self.cur_type not in SYNC_STOP:
                self.advance()
            if self.cur_type == ttype:
                self.advance()
        return None

    def missing_comma_here(self):
        """True when an identifier directly follows the previous token on
        the SAME line, i.e. a ',' was most likely forgotten between
        variables. (If the identifier is on a new line, a missing ';' is
        the more likely mistake, so that case is not treated as a comma.)"""
        if self.cur_type != 'IDENTIFIER' or self.pos == 0:
            return False
        return self.tokens[self.pos - 1].line_no == self.cur.line_no

    def report_missing_comma(self, context):
        self.report(f"Missing ',' {context}. Found {self.found_text()} instead.")
    

    # ------------------------------------------------------
    #  <start> -> iftitah { <stmts> } ikhtitam
    # ------------------------------------------------------
    def parse_start(self):
        self.expect('IFTITAH', "at the beginning of the program")
        self.expect('LBRACE', "after 'iftitah' to open the program block", force=True)
        self.parse_stmts()
        self.expect('RBRACE', "to close the program block before 'ikhtitam'")
        self.expect('IKHTITAM', "at the end of the program")

        if self.cur_type != '$':
            self.report(
                f"Unexpected {self.found_text()} after 'ikhtitam'. "
                f"Nothing is allowed after the end of the program.")
            while self.cur_type != '$':
                self.advance()

    # ------------------------------------------------------
    #  <stmts> -> <decl><stmts> | <if-else><stmts> | <loop><stmts>
    #           | <input><stmts> | <output><stmts> | epsilon
    # ------------------------------------------------------
    def parse_stmts(self):
        while True:
            t = self.cur_type
            if t == 'DT':
                self.parse_decl()
            elif t == 'SHART':
                self.parse_if_else()
            elif t == 'DOHRAO':
                self.parse_loop()
            elif t == 'INDRAJ':
                self.parse_input()
            elif t == 'IKHRAJ':
                self.parse_output()
            elif t in ('MUTABADIL', 'DEGAR'):
                self.report(
                    f"'{self.cur.lexeme}' block found without a preceding "
                    f"'shart' block. 'mutabadil'/'degar' can only follow "
                    f"a 'shart' block.", force=True)
                self.parse_else_part()
            elif t in ('RBRACE', '$', 'IKHTITAM'):
                return                                  # epsilon
            elif t == 'IDENTIFIER':
                self.parse_init()          # <-- NEW: id , id ... -> value ;
            elif t == 'ARROW':
                # trying to declare / initialize a variable without a type
                self.report(
                    f"Expected a declaration (adad / asharia / jumla) or a "
                    f"variable name before '->' but found {self.found_text()}.",
                    force=True)
                self.recover_statement()
            else:
                self.report(
                    f"Invalid statement start {self.found_text()}. Expected "
                    f"a declaration (adad/asharia/jumla), 'shart', 'dohrao', "
                    f"'indraj', 'ikhraj'.",
                    force=True)
                self.recover_statement()

    def recover_statement(self):
        """Panic mode: skip to the end of the broken statement."""
        while True:
            t = self.cur_type
            if t == 'SEMICOLON':
                self.advance()
                return
            if t in STMT_START or t in ('RBRACE', '$', 'MUTABADIL', 'DEGAR', 'IKHTITAM'):
                return
            self.advance()

    # ------------------------------------------------------
    #  <decl> -> dt <var> ;
    # ------------------------------------------------------
    def parse_decl(self):
        self.expect('DT')
        self.parse_var()
        self.expect('SEMICOLON', "at the end of the declaration", sync=True)

    # <var>   -> id <var'>
    # <var'>  -> , <var> | -> <value> <var''> | epsilon
    # <var''> -> , <var> | epsilon
    def parse_var(self):
        self.expect('IDENTIFIER', "in declaration (variable name expected)")
        if self.cur_type == 'COMMA':
            self.advance()
            self.parse_var()
        elif self.missing_comma_here():                 # adad .a .b ...
            self.report_missing_comma("between variables in declaration")
            self.parse_var()                            # act as if ',' was there
        elif self.cur_type == 'ARROW' or self.cur_type in VALUE_START:
            if self.cur_type == 'ARROW':
                self.advance()
            else:                                       # adad .a 5;
                self.report(
                    f"Missing '->' in declaration (use  id -> value). "
                    f"Found {self.found_text()} instead.",
                    use_prev_line=True)
                # act as if '->' was there: fall through and parse the value
            self.parse_value("after '->' in declaration")
            if self.cur_type == 'COMMA':
                self.advance()
                self.parse_var()
            elif self.missing_comma_here():             # adad .a -> 5 .b ...
                self.report_missing_comma("between variables in declaration")
                self.parse_var()

    # ------------------------------------------------------
    #  <init>  -> id <init'>
    #  <init'> -> -> <value> ;
    #           | , id <ids> -> <value> ;
    #  (several ids share ONE value;  "id->v , id->v" is NOT allowed)
    # ------------------------------------------------------
    def parse_init(self):
        self.expect('IDENTIFIER', "in initialization (variable name expected)")

        # id , id , id ...
                # id , id , id ...   (a missing ',' between ids is reported as such)
        while True:
            if self.cur_type == 'COMMA':
                self.advance()
                self.expect('IDENTIFIER',
                            "after ',' in initialization (variable name expected)")
            elif self.missing_comma_here():             # .y .i -> 8;
                self.report_missing_comma("between variables in initialization")
                self.advance()                          # take the identifier
            else:
                break

        # ->  (if missing, skip the broken statement)
        if self.expect('ARROW', "in initialization (use  id -> value)") is None:
            self.recover_statement()
            return

        self.parse_value("after '->' in initialization")

        # "id -> v , id -> v" form is intentionally not supported
        if self.cur_type == 'COMMA':
            self.report(
                "Only one value can be assigned per initialization "
                "statement. Use  id , id -> value;  to give several "
                "variables the same value.")
            self.recover_statement()
            return

        self.expect('SEMICOLON', "at the end of the initialization", sync=True)

    # ------------------------------------------------------
    #  <input> -> indraj ( <input'>
    #  <input'> -> letter ) ; | ) ;
    # ------------------------------------------------------
    def parse_input(self):
        self.expect('INDRAJ')
        self.expect('LPAREN', "after 'indraj'")
        if self.cur_type == 'LETTER':
            self.advance()
        self.expect('RPAREN', "to close 'indraj'", sync=True)
        self.expect('SEMICOLON', "at the end of 'indraj' statement", sync=True)

    # ------------------------------------------------------
    #  <output> -> ikhraj ( <c-exp> ) ;
    #  <c-exp>  -> <value> <c-exp'>
    #  <c-exp'> -> , <c-exp> | epsilon
    # ------------------------------------------------------
    def parse_output(self):
        self.expect('IKHRAJ')
        self.expect('LPAREN', "after 'ikhraj'")
        self.parse_value("inside 'ikhraj'")
        while self.cur_type == 'COMMA':
            self.advance()
            self.parse_value("after ',' inside 'ikhraj'")
        self.expect('RPAREN', "to close 'ikhraj'", sync=True)
        self.expect('SEMICOLON', "at the end of 'ikhraj' statement", sync=True)

    # ------------------------------------------------------
    #  { <stmts> }  - shared by shart / mutabadil / degar / dohrao
    #  If the opening '{' is missing:
    #    * a statement follows  -> the body is there, only '{' is missing,
    #                              so still parse it and its closing '}'
    #    * anything else follows -> the block is absent; nothing is consumed,
    #                              so the next '}' is NOT stolen from the
    #                              enclosing block.
    # ------------------------------------------------------
    def parse_block(self, name):
        if self.cur_type == 'LBRACE':
            self.advance()
            self.parse_stmts()
            self.expect('RBRACE', f"to close '{name}' block")
        else:
            self.expect('LBRACE', f"to open '{name}' block")
            if self.cur_type in STMT_START:
                # body is there, only '{' is missing
                self.parse_stmts()
                self.expect('RBRACE', f"to close '{name}' block")
            # otherwise the block is absent: consume nothing, so the next
            # '}' is not stolen from the enclosing block

    # ------------------------------------------------------
    #  <if-else>  -> shart ( <cond> ) { <stmts> } <if-else'>
    #  <if-else'> -> <Mutabadil> degar { <stmts> } | epsilon
    #  <Mutabadil>-> mutabadil ( <cond> ) { <stmts> } <Mutabadil> | epsilon
    # ------------------------------------------------------
    def parse_if_else(self):
        self.expect('SHART')
        self.expect('LPAREN', "after 'shart'")
        self.parse_condition("in 'shart' condition")
        self.expect('RPAREN', "to close 'shart' condition", sync=True)
        self.parse_block('shart')
        if self.cur_type in ('MUTABADIL', 'DEGAR'):
            self.parse_else_part()

    def parse_else_part(self):
        """<Mutabadil> degar { <stmts> }"""
        while self.cur_type == 'MUTABADIL':
            self.advance()
            self.expect('LPAREN', "after 'mutabadil'")
            self.parse_condition("in 'mutabadil' condition")
            self.expect('RPAREN', "to close 'mutabadil' condition", sync=True)
            self.parse_block('mutabadil')

        if self.cur_type == 'DEGAR':
            self.advance()
            self.parse_block('degar')
        else:
            self.expect('DEGAR', "- a 'mutabadil' block must end with a "
                                 "'degar' block")

    # ------------------------------------------------------
    #  <loop> -> dohrao ( <initialize> ; <l-cond> ; <counter> ) { <stmts> }
    # ------------------------------------------------------
    def parse_loop(self):
        self.expect('DOHRAO')
        self.expect('LPAREN', "after 'dohrao'")

        # <initialize> -> dt id -> <value> | id -> <value> | epsilon
        if self.cur_type == 'DT':
            self.advance()
            self.expect('IDENTIFIER', "in loop initialization")
            self.expect('ARROW', "in loop initialization")
            self.parse_value("in loop initialization")
        elif self.cur_type == 'IDENTIFIER':
            self.advance()
            self.expect('ARROW', "in loop initialization")
            self.parse_value("in loop initialization")
        self.expect("SEMICOLON", "after loop initialization")

        # <l-cond> -> <cond> | epsilon
        if self.cur_type in FIRST_COND:
            self.parse_condition("in loop condition")
        self.expect("SEMICOLON", "after loop condition")

        # <counter> -> id -> id <arith-op> <value'>
        self.parse_counter()

        self.expect('RPAREN', "to close 'dohrao' header", sync=True)
        self.parse_block('dohrao')

    # ------------------------------------------------------
    #  <counter> -> id -> id <arith-op> <value'>
    #  The right-hand identifier can be any variable.
    # ------------------------------------------------------
    def parse_counter(self):
        self.expect('IDENTIFIER', "in loop counter")
        self.expect('ARROW', "in loop counter")

        hint = "id -> id <operator> value"

        # right side must start with a variable
        if self.cur_type == 'IDENTIFIER':
            self.advance()
        else:
            self.report(
                f"Invalid loop counter: a variable is required after '->'. "
                f"Found {self.found_text()}. Use  {hint}.",
                use_prev_line=True)
            # skip a constant / expression so it doesn't cascade
            if self.cur_type in FIRST_VALUE:
                self.parse_value_prime("in loop counter")
            return

        # arithmetic operator
        if self.cur_type in ARITH_OPS:
            self.advance()
            self.parse_value_prime("after the operator in loop counter")
        else:
            self.report(
                f"Missing arithmetic operator (+, -, *, /, %) in loop "
                f"counter. Found {self.found_text()} instead. Use  {hint}.",
                use_prev_line=True)

    # ------------------------------------------------------
    #  A condition used by shart / mutabadil / dohrao must contain at
    #  least one relational or logical operator.
    # ------------------------------------------------------
    def parse_condition(self, ctx=""):
        start = self.pos
        self._cond_ops = 0
        errors_before = len(self.errors)

        self.parse_cond(ctx)

        # no operator, no other error already reported, and not empty
        if (self._cond_ops == 0 and len(self.errors) == errors_before
                and self.pos > start):
            text = " ".join(t.lexeme for t in self.tokens[start:self.pos])
            end = self.pos
            self.pos = start            # report at the start of the condition
            self.report(
                f"Invalid condition '{text}'. A condition must contain a "
                f"comparison or logical operator (==, !=, <, >, <=, >=, "
                f"&, |), e.g. .i > 5.",
                force=True)
            self.pos = end

    # ------------------------------------------------------
    #  Conditions
    #  <cond>  -> <A><cond'>      <cond'> -> | <A><cond'> | epsilon
    #  <A>     -> <B><A'>         <A'>    -> & <B><A'> | epsilon
    #  <B>     -> <C><B'>         <B'>    -> != <C><B'> | == <C><B'> | eps
    #  <C>     -> <G><C'>         <C'>    -> < | > | <= | >= <G><C'> | eps
    #  <G>     -> ! <G> | <H>
    #  <H>     -> id | digit | float | letter
    # ------------------------------------------------------
    def parse_cond(self, ctx=""):
        self.parse_A(ctx)
        while self.cur_type == 'OR':
            self._cond_ops += 1
            self.advance()
            self.parse_A(ctx)

    def parse_A(self, ctx=""):
        self.parse_B(ctx)
        while self.cur_type == 'AND':
            self._cond_ops += 1
            self.advance()
            self.parse_B(ctx)

    def parse_B(self, ctx=""):
        self.parse_C(ctx)
        while self.cur_type in ('NOT_EQUAL', 'EQUAL_EQUAL'):
            self._cond_ops += 1
            self.advance()
            self.parse_C(ctx)

    def parse_C(self, ctx=""):
        self.parse_G(ctx)
        while self.cur_type in ('LESS', 'GREATER', 'LESS_EQUAL',
                                'GREATER_EQUAL'):
            self._cond_ops += 1
            self.advance()
            self.parse_G(ctx)

    def parse_G(self, ctx=""):
        while self.cur_type == 'NOT':
            self._cond_ops += 1
            self.advance()
        self.parse_H(ctx)

    def parse_H(self, ctx=""):
        if self.cur_type in FIRST_H:
            self.advance()
        else:
            where = f" {ctx}" if ctx else ""
            self.report(
                f"Missing operand{where}. Expected an identifier, number, "
                f"float or string but found {self.found_text()}.",
                use_prev_line=True)

    # ------------------------------------------------------
    #  Values / expressions
    #  <value>   -> letter <LETTER> | <value'>
    #  <LETTER>  -> + letter <LETTER> | epsilon
    #  <value'>  -> <E><value''>
    #  <value''> -> + <E><value''> | - <E><value''> | epsilon
    #  <E>       -> <T><E'>
    #  <E'>      -> * <T><E'> | / <T><E'> | % <T><E'> | epsilon
    #  <T>       -> id | digit | float | ( <value'> )
    # ------------------------------------------------------
    def parse_value(self, ctx=""):
        if self.cur_type == 'LETTER':
            self.advance()
            while self.cur_type == 'PLUS':
                self.advance()
                if self.cur_type == 'LETTER':
                    self.advance()
                elif self.cur_type in ('IDENTIFIER', 'DIGIT', 'FLOAT'):
                    # string + number/variable -> arithmetic with a string
                    self.report(STRING_IN_ARITH_MSG)
                    self.advance()
                else:
                    self.report(
                        f"Missing string literal after '+'. Found "
                        f"{self.found_text()} instead.",
                        use_prev_line=True)
                    break
            # "text" - 5 , "text" * 2 ...
            if self.cur_type in ('MINUS', 'MULTIPLY', 'DIVIDE', 'MODULO'):
                self.report(STRING_IN_ARITH_MSG)
                self.advance()
                self.parse_E(ctx)
        else:
            self.parse_value_prime(ctx)

    def parse_value_prime(self, ctx=""):
        self.parse_E(ctx)
        while self.cur_type in ('PLUS', 'MINUS'):
            op = self.cur.lexeme
            self.advance()
            self.parse_E(f"after '{op}'")

    def parse_E(self, ctx=""):
        self.parse_T(ctx)
        while self.cur_type in ('MULTIPLY', 'DIVIDE', 'MODULO'):
            op = self.cur.lexeme
            self.advance()
            self.parse_T(f"after '{op}'")

    def parse_T(self, ctx=""):
        if self.cur_type in ('IDENTIFIER', 'DIGIT', 'FLOAT'):
            self.advance()
        elif self.cur_type == 'LETTER':
            self.report(STRING_IN_ARITH_MSG)
            self.advance()
        elif self.cur_type == 'LPAREN':
            self.advance()
            self.parse_value_prime("inside parentheses")
            self.expect('RPAREN', "to close the parenthesised expression")
        else:
            where = f" {ctx}" if ctx else ""
            self.report(
                f"Missing value{where}. Expected an identifier, number, "
                f"float, string or expression but found "
                f"{self.found_text()}.",
                use_prev_line=True)

    # ------------------------------------------------------
    def parse(self):
        self.parse_start()
        return self.errors


# ----------------------------------------------------------
#  Small helper to build the "$" token without importing the lexer
# ----------------------------------------------------------
def _make_end_token(line_no):
    class _T:
        def __init__(self):
            self.lexeme = "$"
            self.token_type = "$"
            self.line_no = line_no
            self.status = "VALID"
    return _T()


# ----------------------------------------------------------
#  Public entry point (called from lexical_analyzer.py)
# ----------------------------------------------------------
def run_parser(tokens, source_lines):
    parser = RecursiveDescentParser(tokens, source_lines)
    errors = parser.parse()

    print("\n" + "=" * 20 + " SYNTAX ANALYSIS " + "=" * 20)

    if not errors:
        print("Code Parsed Correctly")
    else:
        errors.sort(key=lambda e: e.line_no)
        for n, err in enumerate(errors, 1):
            print(f"\nSyntax Error #{n}")
            print(f"  Line    : {err.line_no}")
            print(f"  Syntax  : {err.code}")
            print(f"  Error   : {err.message}")
        print(f"\nTotal syntax errors found: {len(errors)}")

    print("=" * 56)
    return errors