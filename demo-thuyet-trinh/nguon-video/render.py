"""Render the 64-second classroom demo with Python, Pillow and FFmpeg."""

from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from uuid import uuid4
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
STUDIO = PROJECT / 'studio'
SCREENSHOTS = HERE / 'man-hinh'
OUTPUT = HERE.parent / 'Demo_Luoi_Ma_Gioi.mp4'
VIDEO = STUDIO / 'projects/36/out/36_final.mp4'
STORYBOARD = STUDIO / 'projects/36/KIEM_TRA.jpg'
MUSIC = STUDIO / 'assets/music/tatamusic-funny-funny-music-595118.mp3'
FFMPEG = os.environ.get('FFMPEG_EXE', 'ffmpeg')
WIDTH, HEIGHT, FPS = 1600, 900, 30
DARK, INK, PAPER = '#102C29', '#172D28', '#F6F3E9'
MINT, GOLD, MUTED, WHITE = '#C4ECDD', '#FFD083', '#48625B', '#FFFFFF'
FONTS = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ('segoeuib.ttf' if bold else 'segoeui.ttf')), size)


def write(draw, at, value, size, color, *, bold=False):
    draw.multiline_text(at, value, font=font(size, bold), fill=color, spacing=max(8, size // 5))


def screen(canvas, rect, source, crop=None):
    with Image.open(source) as image:
        picture = image.convert('RGB')
    if crop:
        picture = picture.crop(crop)
    x, y, w, h = rect
    scale = min(w / picture.width, h / picture.height)
    size = round(picture.width * scale), round(picture.height * scale)
    picture = picture.resize(size, Image.Resampling.LANCZOS)
    dx, dy = x + (w - size[0]) // 2, y + (h - size[1]) // 2
    ImageDraw.Draw(canvas).rectangle((dx - 2, dy - 2, dx + size[0] + 1, dy + size[1] + 1), outline='#A4B9B0', width=2)
    canvas.paste(picture, (dx, dy))


def base(section, *, dark=False, sample=False):
    canvas = Image.new('RGB', (WIDTH, HEIGHT), DARK if dark else PAPER)
    draw = ImageDraw.Draw(canvas)
    color = MINT if dark else '#176754'
    write(draw, (76, 52), 'LƯỜI MÀ GIỎI  /  ' + section.upper(), 23, color, bold=True)
    draw.line((76, 813, 1524, 813), fill='#63877C' if dark else '#BCCAC0', width=2)
    footer = 'Màn hình chạy cục bộ  ·  Dữ liệu mẫu' if sample else 'Hệ thống quản lý video cho kênh một người'
    write(draw, (76, 835), footer, 22, MINT if dark else MUTED)
    return canvas, draw


def layout(section, title, description, *, sample=True):
    canvas, draw = base(section, sample=sample)
    write(draw, (72, 176), title, 61, INK, bold=True)
    write(draw, (76, 420), description, 31, MUTED)
    return canvas, draw


def make_cards(build):
    cards = {}

    canvas, draw = base('Demo quy trình', dark=True)
    write(draw, (69, 174), 'Một video đi qua\nhệ thống thế nào?', 74, WHITE, bold=True)
    draw.rectangle((76, 438, 146, 443), fill=GOLD)
    write(draw, (76, 478), 'Video 36 · Ôn thi trước mấy ngày?', 33, MINT, bold=True)
    write(draw, (76, 550), 'Từ nguyên liệu dựng đến lượt bấm\nvà lịch đăng YouTube Shorts.', 34, WHITE)
    cards['mo-dau'] = canvas

    canvas, draw = layout('Dựng video', 'Từ nguyên liệu\nra bản dựng', 'Ảnh bài và bình luận\nVideo nền, nhạc, hiệu ứng âm thanh\nGiọng đọc và phụ đề', sample=False)
    screen(canvas, (715, 210, 804, 470), STORYBOARD, (0, 508, 1000, 1055))
    write(draw, (771, 698), 'Ảnh kiểm tra video 36 trước khi dựng', 23, MUTED)
    cards['nguyen-lieu'] = canvas

    canvas, draw = layout('Đo lượt vào', 'Trước khi thử', 'Mở Dashboard.\nNhìn dòng nhỏ dưới ô\n“Bấm sản phẩm”.')
    screen(canvas, (630, 206, 885, 362), SCREENSHOTS / 'dashboard-truoc.png', (193, 15, 1065, 249))
    write(draw, (718, 576), '12 lượt vào trang link', 38, '#176754', bold=True)
    cards['dashboard-truoc'] = canvas

    canvas, _ = layout('Đo lượt vào', 'Người xem\nnhập mã 36', 'Mở link bio từ TikTok.\nNhập mã rồi bấm “Xem”.')
    screen(canvas, (680, 168, 836, 544), SCREENSHOTS / 'nhap-ma.png', (370, 11, 888, 314))
    cards['nhap-ma'] = canvas

    canvas, _ = layout('Đo lượt vào', 'Trang video mở', 'Hệ thống ghi nhận\nmã video và nguồn TikTok\nkhi lượt truy cập xảy ra.')
    screen(canvas, (680, 164, 836, 544), SCREENSHOTS / 'trang-video.png', (370, 8, 888, 279))
    cards['trang-video'] = canvas

    canvas, draw = layout('Đo lượt vào', 'Tải lại\nDashboard', 'Bấm F5 để xem số mới.\nMã này chưa có sản phẩm,\nnên số bấm sản phẩm vẫn là 0.')
    screen(canvas, (630, 206, 885, 362), SCREENSHOTS / 'dashboard-sau.png', (193, 15, 1065, 249))
    write(draw, (718, 576), '12 → 13 lượt vào trang link', 38, '#176754', bold=True)
    cards['dashboard-sau'] = canvas

    canvas, draw = base('Đồng bộ số liệu', sample=True)
    write(draw, (73, 171), 'Số lượt xem về theo lịch', 62, INK, bold=True)
    write(draw, (76, 278), 'Dashboard lấy lượt xem từ Buffer khoảng 13h mỗi ngày.', 31, MUTED)
    screen(canvas, (132, 378, 1336, 310), SCREENSHOTS / 'dashboard-sau.png', (191, 483, 1065, 630))
    write(draw, (185, 716), 'TikTok có thể đối chiếu và nhập bổ sung trong Admin.', 27, MUTED)
    cards['luot-xem'] = canvas

    canvas, draw = layout('Hẹn lịch đăng', 'Duyệt trước\nkhi lên lịch', 'Xem bản dựng và caption.\nChọn giờ đăng YouTube Shorts.\nNút Duyệt & hẹn đăng gửi lịch sang Buffer.')
    screen(canvas, (781, 104, 713, 686), SCREENSHOTS / 'hen-lich.png', (202, 0, 607, 720))
    cards['hen-lich'] = canvas

    canvas, draw = base('Tổng kết', dark=True)
    write(draw, (71, 195), 'Dựng, đo và hẹn đăng', 82, WHITE, bold=True)
    write(draw, (75, 382), 'Trang link nhận mã và nguồn truy cập.\nDashboard gom số liệu để chủ kênh theo dõi.\nAdmin gửi lịch sang Buffer sau khi duyệt.', 39, WHITE)
    write(draw, (75, 653), 'Link trình chiếu và đăng nhập nằm trong LINK_DEMO.md.', 26, MINT)
    cards['tong-ket'] = canvas

    for name, canvas in cards.items():
        canvas.save(build / f'{name}.png')


def run(*args):
    subprocess.run([FFMPEG, '-nostdin', '-v', 'error', '-y', *map(str, args)], check=True)


SEQUENCE = [
    ('mo-dau', 9), ('nguyen-lieu', 8), ('dashboard-truoc', 6), ('nhap-ma', 5),
    ('trang-video', 5), ('dashboard-sau', 8), ('luot-xem', 7), ('hen-lich', 10), ('tong-ket', 6),
]
seconds = sum(duration for _, duration in SEQUENCE)
encode = ('-c:v', 'libx264', '-preset', 'fast', '-tune', 'stillimage', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', FPS)

with TemporaryDirectory(dir=HERE) as temporary:
    build = Path(temporary)
    make_cards(build)
    for i, (name, duration) in enumerate(SEQUENCE):
        target = build / f'{i:02}.mp4'
        picture = build / f'{name}.png'
        if i == 0:
            run('-loop', 1, '-framerate', FPS, '-i', picture, '-i', VIDEO, '-filter_complex',
                '[1:v]scale=352:640,setsar=1[f];[0:v][f]overlay=1073:120:shortest=1[out]',
                '-map', '[out]', '-t', duration, '-an', *encode, target)
        else:
            run('-loop', 1, '-framerate', FPS, '-i', picture, '-t', duration, '-an', *encode, target)

    listing = build / 'sequence.txt'
    listing.write_text(''.join(f"file '{i:02}.mp4'\n" for i in range(len(SEQUENCE))), encoding='utf-8')
    audio = (
        '[1:a]atrim=0:9,asetpts=PTS-STARTPTS,aresample=48000,volume=1.25,afade=t=out:st=8.55:d=0.45[a];'
        f'[2:a]atrim=0:{seconds-9},asetpts=PTS-STARTPTS,aresample=48000,volume=0.18,'
        f'afade=t=in:d=0.65,afade=t=out:st={seconds-10}:d=1[b];[a][b]concat=n=2:v=0:a=1[m]'
    )
    staged = build / 'final.mp4'
    run('-f', 'concat', '-safe', 1, '-i', listing, '-i', VIDEO, '-i', MUSIC,
        '-filter_complex', audio, '-map', '0:v:0', '-map', '[m]', '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', staged)
    run('-i', staged, '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-')
    # Create the published copy in the destination so it inherits workspace access.
    publish = OUTPUT.with_name(f'.demo-{uuid4().hex}.mp4')
    try:
        with staged.open('rb') as source, publish.open('xb') as destination:
            copyfileobj(source, destination)
        publish.replace(OUTPUT)
    finally:
        publish.unlink(missing_ok=True)

print(f'{OUTPUT} ({seconds} seconds, {WIDTH}x{HEIGHT})')
