"""
@example yaml_07_missing_dependency.py
YAML support needs PyYAML; without it, YAML calls raise ImportError and detection quietly skips YAML.
"""

import sys

from Auctor.Scriptor.Fences import detect_fence_format
from Auctor.Scriptor.YAML import looks_like, parse_yaml

# Simulate an environment where PyYAML is not installed.
sys.modules["yaml"] = None

try:
    parse_yaml("a: 1")
except ImportError as error:
    print("parse_yaml:", error)

print("looks_like without PyYAML:", looks_like("a: 1\n"))
print("fence detection without PyYAML:", detect_fence_format("a: 1\n"))
