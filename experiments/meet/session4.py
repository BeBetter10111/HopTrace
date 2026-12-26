"""Run a consented Google Meet check or inspect an existing local WAV."""

import argparse
import getpass
import http.client
import json
import os
import sys
import wave
from pathlib import Path

from vexa import BOT_NAME, Vexa, download, meet_code, watch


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


def private_folder(path):
    folder = path.expanduser().resolve()
    if folder.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Chọn thư mục lưu bên ngoài repo.')
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def api_client():
    key = os.getenv('VEXA_API_KEY', '').strip()
    if not key:
        if not sys.stdin.isatty():
            raise ValueError('Chạy trong terminal để nhập khóa ẩn hoặc thiết lập VEXA_API_KEY.')
        key = getpass.getpass('Khóa API Vexa: ').strip()
    if not key or not key.isascii() or not key.isprintable() or any(char.isspace() for char in key):
        raise ValueError('Nhập đúng khóa dự án Vexa.')
    return Vexa(key)


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    check = commands.add_parser('check', help='Kiểm tra WAV cục bộ.')
    check.add_argument('audio', type=Path)
    run = commands.add_parser('run', help='Gọi bot sau khi xác nhận sự đồng ý.')
    run.add_argument('--output', type=Path, default=Path.home() / 'Documents/HopTrace-Private/Session4')
    retry = commands.add_parser('download', help='Chỉ tải lại bản ghi của tác vụ đã kết thúc.')
    retry.add_argument('meeting_id', type=int)
    retry.add_argument('--output', type=Path, default=run.get_default('output'))
    args = parser.parse_args()
    if args.action == 'check':
        check_wav(args.audio)
        return
    if args.action == 'download':
        if args.meeting_id < 1:
            raise ValueError('Mã cuộc họp Vexa phải là số dương.')
        print(json.dumps(download(api_client(), args.meeting_id, private_folder(args.output))))
        return
    code = meet_code(input('Liên kết Google Meet: '))
    host = input('Tên người chủ trì: ').strip()
    if not host:
        raise ValueError('Cần tên người chủ trì để đối chiếu phòng.')
    print(f'Google Meet {code} | Chủ trì: {host} | Bot: {BOT_NAME}')
    print('Chỉ tiếp tục khi mọi người đồng ý cho Vexa ghi âm và chép lời, và bạn đã kiểm tra số dư.')
    if input('Nhập MEET để gửi bot, hoặc Enter để hủy: ') != 'MEET':
        print('Đã hủy.')
        return
    output = private_folder(args.output)
    client = api_client()
    meeting_id, count = watch(client, code)
    print(f'Mã cuộc họp Vexa: {meeting_id} | Đoạn nhận trực tiếp: {count}', flush=True)
    result = download(client, meeting_id, output)
    result['live_segments'] = count
    result['meeting_id'] = meeting_id
    with (output / f'vexa-{meeting_id}.json').open('x', encoding='utf-8') as report:
        json.dump(result, report, indent=2)
    print(f'Đã lưu {result["recording"]} trong {output}')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, http.client.HTTPException, wave.Error, EOFError) as exc:
        sys.exit(str(exc))
    except (KeyError, TypeError, AttributeError):
        sys.exit('Phản hồi Vexa không đúng cấu trúc dự kiến. Kiểm tra trạng thái bot trong Vexa.')
