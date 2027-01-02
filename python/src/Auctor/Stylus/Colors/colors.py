## @file python/src/Auctor/Stylus/Colors/colors.py
## @ingroup python_stylus_colors
## @brief ANSI color and text-formatting utilities.

## @class Colors
## @ingroup python_stylus_colors
class Colors:
    """ANSI escape sequences"""

    ## @brief ANSI code for header styling.
    ## @var HEADER
    ## @ingroup python_stylus_colors
    HEADER = "\033[95m"
    ## @brief ANSI code for failure styling.
    ## @var FAIL
    ## @ingroup python_stylus_colors
    FAIL = "\033[91m"
    ## @brief ANSI code for warning styling.
    ## @var WARNING
    ## @ingroup python_stylus_colors
    WARNING = "\033[93m"
    ## @brief ANSI code for green success styling.
    ## @var OKGREEN
    ## @ingroup python_stylus_colors
    OKGREEN = "\033[92m"
    ## @brief ANSI code for blue styling.
    ## @var OKBLUE
    ## @ingroup python_stylus_colors
    OKBLUE = "\033[94m"
    ## @brief ANSI code for cyan styling.
    ## @var OKCYAN
    ## @ingroup python_stylus_colors
    OKCYAN = "\033[96m"
    ## @brief ANSI code for yellow styling.
    ## @var OKYELLOW
    ## @ingroup python_stylus_colors
    OKYELLOW = "\033[93m"
    ## @brief ANSI code that resets text styling.
    ## @var ENDC
    ## @ingroup python_stylus_colors
    ENDC = "\033[0m"
    ## @brief ANSI code for bold text.
    ## @var BOLD
    ## @ingroup python_stylus_colors
    BOLD = "\033[1m"
    ## @brief ANSI code for italic text.
    ## @var ITALICS
    ## @ingroup python_stylus_colors
    ITALICS = "\033[3m"
    ## @brief ANSI code for underlined text.
    ## @var UNDERLINE
    ## @ingroup python_stylus_colors
    UNDERLINE = "\033[4m"


## @ingroup python_stylus_colors
def Style(text: str, *codes: str) -> str:
    """Wrap text in the given ANSI codes and reset; no codes returns the text unchanged.

    When codes are given, a non-string `text` or code raises `TypeError`.
    """
    if not codes:
        return text
    return "".join(codes) + text + Colors.ENDC
