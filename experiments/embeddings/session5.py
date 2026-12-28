"""Prepare public model files or run the offline Session 5 benchmark."""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from models import prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('prepare')
    args = parser.parse_args()
    if args.action == 'prepare':
        for model in ('bge', 'e5'):
            prepare(model)
        return


if __name__ == '__main__':
    main()
