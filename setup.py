from setuptools import setup, find_packages

setup(
    name="codepenget",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "playwright>=1.40.0",
    ],
    entry_points={
        'console_scripts': [
            'codepenget=codepenget.endpoints:download',
        ],
    },
)
