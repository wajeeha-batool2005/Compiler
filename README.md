# Compiler Construction Project

## Overview

This project implements a compiler front-end for a custom programming language using Python. It consists of two main components:

1. **Lexical Analyzer:** Identifies valid tokens, removes single-line comments, and detects lexical errors in the source code.
2. **Recursive Descent Parser:** Performs syntax analysis by checking whether the generated tokens follow the defined Context-Free Grammar (CFG) of the language.

The lexical analyzer passes valid tokens to the parser only when no lexical errors are detected.

## Project Structure

```text
COMPILER_CODES/
│
├── lexical_analyzer.py
├── recursive_descent_parser.py
└── README.md
```

## Requirements

- Python 3.x
- No external libraries required (uses Python's built-in `re` module).

## How to Run

1. Clone the repository:

   ```bash
   git clone https://github.com/wajeeha-batool2005/Compiler
   ```

2. Navigate to the project directory:

   ```bash
   cd COMPILER_CODES
   ```

3. Run the following command:

   ```bash
   python lexical_analyzer.py
   ```

4. Enter your source code in the terminal.

5. Type `end` on a separate line to finish entering the source code and start the analysis.

## Project Components

### 1. Lexical Analyzer

The lexical analyzer performs the following tasks:

- Removes single-line comments (`//`).
- Identifies keywords and data types.
- Recognizes identifiers, integer numbers, floating-point numbers, and string literals.
- Identifies arithmetic, relational, and logical operators.
- Recognizes delimiters and special symbols.
- Checks identifier naming rules and length restrictions.
- Validates numeric length restrictions.
- Detects invalid identifiers, illegal characters, invalid strings, and unterminated strings.
- Displays valid tokens and lexical errors separately.

**Identifier Rules:**
- Identifiers must start with a dot (`.`) followed by letters or dots.
- Maximum identifier length: 10 characters.

**Numeric Rules:**
- Maximum integer length: 5 digits.
- Maximum digits on each side of a floating-point number: 5.

### 2. Recursive Descent Parser

The recursive descent parser performs syntax analysis using the CFG of the custom language.

Its main features include:

- Validates program structure and statement syntax.
- Parses variable declarations and initialization.
- Handles input and output statements.
- Parses conditional statements (`shart`, `mutabadil`, `degar`).
- Parses loops (`dohrao`).
- Validates arithmetic expressions and logical conditions.
- Detects missing tokens and invalid syntax.
- Uses panic-mode error recovery to identify multiple syntax errors in a single execution.
- Displays syntax errors with their line numbers and corresponding source code.

## Language Keywords

| Keyword | Purpose |
|---|---|
| `iftitah` | Program starting keyword |
| `ikhtitam` | Program ending keyword |
| `adad` | Integer data type |
| `asharia` | Floating-point data type |
| `jumla` | String data type |
| `shart` | Conditional statement |
| `mutabadil` | Alternative conditional branch |
| `degar` | Else branch |
| `dohrao` | Loop statement |
| `indraj` | Input statement |
| `ikhraj` | Output statement |

## Supported Operators

| Category | Operators |
|---|---|
| Arithmetic | `+`, `-`, `*`, `/`, `%` |
| Relational | `==`, `!=`, `<`, `>`, `<=`, `>=` |
| Logical | `&`, `|`, `!` |
| Assignment | `->` |

## Sample Input

```text
iftitah {
    adad .num -> 10;
    adad .value -> 20;

    shart (.num < .value) {
        ikhraj("Condition is true");
    }
    degar {
        ikhraj("Condition is false");
    }
}
ikhtitam
```

## Execution Flow

1. The user enters source code through the terminal.
2. The preprocessing stage removes single-line comments.
3. The lexical analyzer generates valid tokens and checks for lexical errors.
4. If lexical errors are found, they are displayed and syntax analysis is skipped.
5. If no lexical errors are found, an end-of-code marker (`$`) is appended to the token list.
6. The recursive descent parser receives the tokens and performs syntax analysis.
7. Syntax errors are displayed, or a success message is shown if the code follows the grammar.

## Output

The program displays:

- A table of valid tokens, including line numbers, lexemes, and token types.
- Lexical errors, if any.
- Syntax errors with line numbers and error descriptions.
- `Code Parsed Correctly` if the source code passes syntax analysis.

## Technologies Used

- **Programming Language:** Python
- **Regular Expressions:** Token recognition and lexical analysis
- **Parsing Technique:** Recursive Descent Parsing
- **Error Handling:** Lexical error detection and panic-mode syntax error recovery

## Note

The project currently implements lexical and syntax analysis. It does not include semantic analysis or intermediate/target code generation.
