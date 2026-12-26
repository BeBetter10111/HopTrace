"""Run a consented Google Meet check or inspect an existing local WAV."""

import argparse
import getpass
import http.client
import json
import os
import sys
import wave
from pathlib import Path



def check_wav(path):
    with wave.open(str(path), 'rb') as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, 16000):
            raise ValueError('Cần tệp WAV mono, PCM 16 bit, 16 kHz từ HopTrace.')
        frames = audio.getnframes()
        if not frames:
            raise ValueError('Tệp WAV trống.')
        seconds = frames / 16000
        positions = [0, max(0, seconds / 2 - 10), max(0, seconds - 20)]
        for start in positions:
            audio.setpos(int(start * 16000))
            expected = min(20 * 16000, frames - audio.tell())
            data = audio.readframes(expected)
            if len(data) != expected * 2:
                raise ValueError('Tệp WAV thiếu dữ liệu.')
            print(f'{start:7.1f}s | ' + ('Có tín hiệu' if any(data) else 'Im lặng'))
        print(f'Thời lượng {seconds:.2f} giây. Hãy nghe cả hai phía tại ba mốc trên.')
        return seconds


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    check = commands.add_parser('check', help='Kiểm tra WAV cục bộ.')
    check.add_argument('audio', type=Path)
    args = parser.parse_args()
    if args.action == 'check':
        check_wav(args.audio)
        return


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, http.client.HTTPException, wave.Error, EOFError) as exc:
        sys.exit(str(exc))
    except (KeyError, TypeError, AttributeError):
        sys.exit('Phản hồi Vexa không đúng cấu trúc dự kiến. Kiểm tra trạng thái bot trong Vexa.')
