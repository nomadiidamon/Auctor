from configparser import ConfigParser
from pathlib import Path
from shutil import copyfile

from setuptools import find_packages, setup
from setuptools.command.sdist import sdist

HERE = Path(__file__).resolve().parent
# A source distribution carries its own copy; a checkout uses the root file.
PROJECT_FILE = HERE / "project.ini"
if not PROJECT_FILE.is_file():
    PROJECT_FILE = HERE.parent / "project.ini"

config = ConfigParser(interpolation=None)
with PROJECT_FILE.open(encoding="utf-8") as project_file:
    config.read_file(project_file)

project = config["project"]
homepage = project["homepage"].rstrip("/")
description = project["description"].strip()
if len(description) >= 2 and description[0] == description[-1] and description[0] in "\"'":
    description = description[1:-1]


class SourceDistribution(sdist):
    def make_release_tree(self, base_dir, files):
        super().make_release_tree(base_dir, files)
        copyfile(PROJECT_FILE, Path(base_dir) / "project.ini")


setup(
    name=project["python_package"],
    version=project["version"],
    description=description,
    long_description=(HERE / "README.md").read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    author="nomad_ii_damon",
    maintainer=config["contributors"]["maintainers"],
    license=project["license"],
    python_requires=config["compatibility"]["python_requires"],
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    package_data={"Auctor": ["py.typed"]},
    zip_safe=False,
    extras_require={
        "yaml": ["pyyaml>=6.0"],
        "dev": ["pytest>=7.0", "chardet>=5.2", "pyyaml>=6.0", "mypy>=1.10", "types-PyYAML", "ruff>=0.17,<0.18"],
    },
    project_urls={
        "homepage": homepage,
        "changelog": f"{homepage}/blob/main/CHANGELOG.md",
    },
    cmdclass={"sdist": SourceDistribution},
)
