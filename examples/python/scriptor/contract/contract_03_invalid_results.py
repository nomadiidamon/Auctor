"""
@example contract_03_invalid_results.py
FormatDetection refuses combinations that would hide a guess.
"""

from Auctor.Scriptor import ContentFormat, FormatDetection

attempts = {
    "format and candidates": lambda: FormatDetection(
        format=ContentFormat.JSON, candidates=(ContentFormat.INI, ContentFormat.ENV)
    ),
    "single candidate": lambda: FormatDetection(candidates=(ContentFormat.INI,)),
    "repeated candidate": lambda: FormatDetection(candidates=(ContentFormat.INI, ContentFormat.INI)),
}

for label, build in attempts.items():
    try:
        build()
    except ValueError as error:
        print(f"{label}: rejected - {error}")
