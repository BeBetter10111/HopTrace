"""Pinned public model artifacts. Only prepare() accesses the network."""

import hashlib
import urllib.request
from pathlib import Path


CACHE = Path(__file__).resolve().parents[2] / 'private' / 'embeddings'
ARTIFACTS = {
    'bge': [
        ('onnx-community/bge-m3-ONNX', '25b9af8e87a38eb120cfe87125383677b9cd309e',
         'onnx/model_int8.onnx', '2237f770aad5c71bbc1fc2d361a57f9a37400574cc9eff32626f0cdb49234730'),
        ('BAAI/bge-m3', '5617a9f61b028005a4858fdac845db406aefb181',
         'tokenizer.json', '21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08'),
        ('BAAI/bge-m3', '5617a9f61b028005a4858fdac845db406aefb181',
         'sparse_linear.pt', '45c93804d2142b8f6d7ec6914ae23a1eee9c6a1d27d83d908a20d2afb3595ad9'),
    ],
    'e5': [
        ('Xenova/multilingual-e5-small', '761b726dd34fb83930e26aab4e9ac3899aa1fa78',
         'onnx/model_int8.onnx', '4d24e2bc01a447951524466ef533e52944bf48509e6552810bcee1a2711cb02c'),
        ('Xenova/multilingual-e5-small', '761b726dd34fb83930e26aab4e9ac3899aa1fa78',
         'tokenizer.json', '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'),
    ],
}


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def prepare(model):
    folder = CACHE / model
    folder.mkdir(parents=True, exist_ok=True)
    for repo, revision, filename, expected in ARTIFACTS[model]:
        path = folder / Path(filename).name
        if path.exists() and digest(path) == expected:
            continue
        url = f'https://huggingface.co/{repo}/resolve/{revision}/{filename}'
        temporary = path.with_suffix('.download')
        print(f'Downloading {model}/{filename}', flush=True)
        with urllib.request.urlopen(url, timeout=60) as source, temporary.open('wb') as output:
            while block := source.read(1024 * 1024):
                output.write(block)
        if digest(temporary) != expected:
            raise ValueError(f'Invalid SHA-256 for {filename}')
        temporary.replace(path)
        print(f'Verified {path.name}', flush=True)


def verified_folder(model):
    folder = CACHE / model
    for _, _, filename, expected in ARTIFACTS[model]:
        path = folder / Path(filename).name
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f'Run prepare for {model} before benchmarking.')
    return folder
