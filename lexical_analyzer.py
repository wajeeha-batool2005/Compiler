import re

# ==========================================
#      DATA STRUCTURE (TOKEN CLASS)
# ==========================================
class Token:
    def __init__(self, lexeme, token_type, line_no, status="VALID"):
        self.lexeme = lexeme
        self.token_type = token_type
        self.line_no = line_no
        self.status = status

    def __repr__(self):
        return f"Line {self.line_no:2} | Lexeme: {self.lexeme:12} | Type: {self.token_type:12} | Status: {self.status}"

# ==========================================
#     PREPROCESSING (COMMENTS REMOVAL)
# ==========================================

def preprocess_code(source_code):
    result = []
    i = 0
    line_no = 1

    while i < len(source_code):

        # ------------------------------------------
        # SINGLE-LINE COMMENT
        # ------------------------------------------
        if source_code[i:i+2] == '//':

            while i < len(source_code) and source_code[i] != '\n':
                i += 1
            continue

        # ------------------------------------------
        # NORMAL CODE
        # ------------------------------------------
        result.append(source_code[i])

        if source_code[i] == '\n':
            line_no += 1
        i += 1

    final_clean_code = ''.join(result)
    return final_clean_code

# ==========================================
#       LEXICAL ANALYZER ENGINE
# ==========================================
def lexical_analyzer(clean_code):

    # Regex Rules (Order Matters!)    LIST OF TUPLES ('TOKEN_NAME', 'REGEX_PATTERN'),
    token_rules = [

        ('LETTER', r'"[^"\n\\@#$]*(?:\\.[^"\n\\@#$]*)*"'),

        # Program Start & End Keywords
        ('IFTITAH',     r'\biftitah\b'),
        ('IKHTITAM',    r'\bikhtitam\b'),
        ('DOHRAO', r'\bdohrao\b'),
        ('SHART', r'\bshart\b'),
        ('MUTABADIL', r'\bmutabadil\b'),
        ('DEGAR', r'\bdegar\b'),
        ('INDRAJ', r'\bindraj\b'),
        ('IKHRAJ', r'\bikhraj\b'),

        # Data Type Keywords
        # ('ADAD',      r'\badad\b'),
        # ('ASHARIA',   r'\basharia\b'),
        # ('JUMLA',     r'\bjumla\b'),
        # Data Type Keywords
        ('DT',         r'\badad\b|\basharia\b|\bjumla\b'),
        
        # Invalid Identifiers
        ('INVALID_IDENTIFIER', r'\.(?:[a-zA-Z\.]*[0-9_]+[a-zA-Z0-9_\.]*)'),

        # Identifiers: Starts with . followed by letters/dots
        ('IDENTIFIER',  r'\.[a-zA-Z\.]+'),
        
        # Numbers
        ('FLOAT', r'\b\d+\.\d+\b'),
        ('DIGIT',    r'\b\d+\b'),

        # Multi-character Operators. IMPORTANT: These must come BEFORE their individual characters
        ('ARROW', r'->'),
        ('EQUAL_EQUAL', r'=='),
        ('NOT_EQUAL', r'!='),
        ('LESS_EQUAL', r'<='),
        ('GREATER_EQUAL', r'>='),

        # Single-character Operators
        ('PLUS', r'\+'),
        ('MINUS', r'-'),
        ('MULTIPLY', r'\*'),
        ('DIVIDE', r'/'),
        ('MODULO', r'%'),

        ('LPAREN', r'\('),
        ('RPAREN', r'\)'),

        ('LBRACE', r'\{'),
        ('RBRACE', r'\}'),

        ('SEMICOLON', r';'),
        ('COMMA', r','),

        ('DOT', r'\.'),
        ('LESS', r'<'),
        ('GREATER', r'>'),
        ('NOT', r'!'),

        # & valid hai, && invalid hai
        ('AND', r'&(?!&)'),

        # | valid hai, || invalid hai
        ('OR', r'\|(?!\|)'),

        # Structural Tokens
        ('NEWLINE',     r'\n'),
        ('SKIP',        r'[ \t]+'),
        
        # Lexical Error Case
        ('MISMATCH', r'[@#$~][a-zA-Z_]+|[a-zA-Z_]+|.')
        # Yani haan: . ko dekh kar MISMATCH uske aage ke letters ko apne error mein include nahi karta. . ek boundary ki tarah behave kar raha hai because hamara pattern specifically sirf @ + letters ko group karta hai.
    ]

    # Master Regex Compile karna. saare alag alag rules ko mila kar ek RE banate hain aur program ke variables ko initialize karte hain.
    master_regex = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in token_rules)
    lexer_regex = re.compile(master_regex)

    # --------------------------   Scanning Loop   -------------------------
    valid_tokens_list = []
    errors_list = []
    current_line = 1

    position = 0

    while position < len(clean_code):

        # --------------------------------------
        # STRING CHECK
        # --------------------------------------
        if clean_code[position] == '"':

            start_position = position
            temp_position = position + 1
            closing_quote_found = False
            invalid_char = None

            while temp_position < len(clean_code):

                # Newline aa gaya, closing quote nahi mili
                if clean_code[temp_position] == '\n':
                    break

                # Invalid character inside string
                if clean_code[temp_position] in '@#$':
                    if invalid_char is None:
                        invalid_char = clean_code[temp_position]

                # Escape sequence handle karo
                if clean_code[temp_position] == '\\':
                    temp_position += 2
                    continue

                # Closing quote mil gayi
                if clean_code[temp_position] == '"':
                    closing_quote_found = True
                    break

                temp_position += 1

            # Closing quote nahi mili
            if not closing_quote_found:
                lexeme = clean_code[start_position:temp_position]

                errors_list.append(Token(lexeme, "UNTERMINATED_STRING", current_line, "ERROR: String Literal Not Terminated"))

                position = temp_position
                continue

            # Closing quote mil gayi AND invalid character bhi mila
            if invalid_char is not None:
                lexeme = clean_code[start_position:temp_position + 1]

                errors_list.append(Token(lexeme, "INVALID_STRING", current_line, f"ERROR: Invalid character '{invalid_char}' inside string literal"))

                position = temp_position + 1
                continue

        # --------------------------------------
        # Normal Regex Matching
        # --------------------------------------
        match = lexer_regex.match(clean_code, position)

        if not match:
            position += 1
            continue

        token_type = match.lastgroup
        lexeme = match.group(token_type)

        position = match.end()
    
        token_type = match.lastgroup
        lexeme = match.group(token_type)

        if token_type == 'NEWLINE':
            current_line += 1
            continue
        elif token_type == 'SKIP':
            continue
            
        # UNTERMINATED STRINGR CHECK
        elif token_type == 'UNTERMINATED_STRING':
            errors_list.append(Token(lexeme, "UNTERMINATED_STRING", current_line, "ERROR: String Literal Not Terminated"))
        
        # INVALID IDENTIFIER CHECK
        elif token_type == 'INVALID_IDENTIFIER':
            errors_list.append(Token(lexeme, "INVALID_IDENTIFIER", current_line, "ERROR: Invalid Identifier Naming"))

        # RULE 1 CHECK: Identifier Length Limit (Max 10)
        elif token_type == 'IDENTIFIER':
            if len(lexeme) > 10:
                errors_list.append(Token(lexeme, "IDENTIFIER_ERROR", current_line, "ERROR: Length Exceeded (Max 10)"))
            else:
                valid_tokens_list.append(Token(lexeme, "IDENTIFIER", current_line))
                
        # RULE 2 CHECK: Number Digit Limit (Max 2 Digits for int/float parts)
        elif token_type == 'DIGIT':
        # Integer ke maximum 5 digits
            if len(lexeme) > 5:
                errors_list.append(Token(lexeme, "DIGIT_ERROR", current_line, "ERROR: Max 5 Digits Allowed"))
            else:
                valid_tokens_list.append(Token(lexeme, "DIGIT", current_line))

        elif token_type == 'FLOAT':
        # Float mein decimal ke dono sides ke digits check karenge
            parts = lexeme.split('.')
            too_long = any(len(p) > 5 for p in parts)

            if too_long:
                errors_list.append(Token(lexeme, "FLOAT_ERROR", current_line, "ERROR: Max 5 Digits Allowed"))
            else:
                valid_tokens_list.append(Token(lexeme, "FLOAT", current_line))

        # --------------------------------------
        # Valid Keywords, Operators, Special Characters & Strings
        # --------------------------------------
        elif token_type in ('IFTITAH', 'IKHTITAM', 'DOHRAO', 'SHART', 'MUTABADIL', 'DEGAR', 'INDRAJ', 'IKHRAJ', 'DT', 'ARROW', 'EQUAL_EQUAL', 'NOT_EQUAL', 
        'LESS_EQUAL', 'GREATER_EQUAL', 'PLUS', 'MINUS', 'MULTIPLY', 'DIVIDE', 'MODULO', 'LPAREN', 'RPAREN', 'LBRACE', 
        'RBRACE', 'SEMICOLON', 'COMMA', 'DOT', 'LESS', 'GREATER', 'NOT', 'AND', 'OR', 'LETTER'):
            valid_tokens_list.append(Token(lexeme, token_type, current_line))

        elif token_type == 'MISMATCH':
            errors_list.append(Token(lexeme, "LEXICAL_ERROR", current_line, "ERROR: Illegal character"))

    return valid_tokens_list, errors_list

# ==========================================
#       OUTPUT GENERATION
# ==========================================
def print_results(valid_tokens, errors):
    print("\n" + "="*50)
    print(f"{'LINE':<6} | {'LEXEME':<15} | {'TOKEN TYPE':<15}")
    print("="*50)
    for token in valid_tokens:
        print(f"{token.line_no:<6} | {token.lexeme:<15} | {token.token_type:<15}")
    print("="*50)

    print("\n" + "="*20 + " LEXICAL ERRORS " + "="*20)
    if not errors:
        print("Mubarak ho! Code me koi error nahi mila.")
    else:
        for err in errors:
            print(f"-> Line {err.line_no}: [{err.token_type}] [{err.status}] At '{err.lexeme}'")
    print("="*56)

# ==========================================
#       MAIN EXECUTION        (before rdp, only for la)
# ==========================================

# print("\nEnter your source code below.")
# print("You can use empty lines.")
# print("Type end on a separate line when finished.\n")

# source_lines = []

# while True:
#     line = input()

#     if line == "end":
#         break
#     source_lines.append(line)

# custom_source_code = "\n".join(source_lines)

# # Run the Lexer Flow
# cleaned_source = preprocess_code(custom_source_code)
# valid_tokens, errors = lexical_analyzer(cleaned_source)
# print_results(valid_tokens, errors)



# ==========================================
#       MAIN EXECUTION
# ==========================================

print("\nEnter your source code below.")
print("You can use empty lines.")
print("Type end on a separate line when finished.\n")

source_lines = []

while True:
    line = input()

    if line == "end":
        break

    source_lines.append(line)

custom_source_code = "\n".join(source_lines)


# ==========================================
#       LEXICAL ANALYSIS
# ==========================================

cleaned_source = preprocess_code(custom_source_code)

valid_tokens, errors = lexical_analyzer(cleaned_source)


# ==========================================
#       LEXICAL OUTPUT
# ==========================================

# This remains exactly as before
print_results(valid_tokens, errors)


# ==========================================
#       SEND TO PARSER ONLY IF
#       NO LEXICAL ERRORS
# ==========================================

if not errors:
    
    # Import parser only when lexical analysis is successful
    from recursive_descent_parser import run_parser

    # Add $ as the END-OF-CODE marker
    if valid_tokens:
        end_line = valid_tokens[-1].line_no
    else:
        end_line = 1

    valid_tokens.append(
        Token("$", "$", end_line)
    )

    # Send tokens to Recursive Descent Parser
    run_parser(
        valid_tokens,
        source_lines
    )

else:

    print("\nParser was not executed because "
          "lexical errors were found.")