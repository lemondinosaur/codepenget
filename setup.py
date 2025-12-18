# setup.py
from setuptools import setup, find_packages

setup(
    name="codepenget",
    version="2.0.0",
    packages=find_packages(),
    install_requires=[
        "playwright>=1.40.0",
        "rich>=13.0.0",
    ],
    entry_points={
        'console_scripts': [
            'codepenget=codepenget.endpoints:download',
        ],
    },
    python_requires=">=3.11",
)