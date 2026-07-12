# -*- coding: utf-8 -*-
"""
循环音乐播放器（托盘图标版）
- 流式解码播放，内存占用低
- 右下角托盘图标：右键菜单可换歌、退出
- 记住上次选的歌（配置文件在脚本/exe 同目录）
启动：双击 start_music.bat（无窗口后台运行）
"""

import ctypes
from ctypes import wintypes
import os
import sys
import threading
import time

import miniaudio
import pystray
from PIL import Image, ImageDraw

# 首次启动的默认歌曲（本机）；别人电脑上文件不存在时会弹选歌对话框
DEFAULT_MUSIC = r"C:\KuGou\张韶涵、HOYO-MiX - 昔涟.flac"
AUDIO_FILTER = "音频文件\0*.flac;*.mp3;*.wav;*.ogg\0所有文件\0*.*\0\0"

quit_event = threading.Event()
switch_event = threading.Event()   # 换歌信号：打断当前播放，立即开新歌
current_path = [DEFAULT_MUSIC]
icon_holder = [None]  # 让播放线程能在出错时发托盘通知


def app_dir():
    """脚本目录；打包成 exe 后是 exe 所在目录。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_PATH = os.path.join(app_dir(), "music_loop_config.txt")


def load_config():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            p = f.read().strip()
        if p and os.path.exists(p):
            return p
    except OSError:
        pass
    return None


def save_config(path):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            f.write(path)
    except OSError:
        pass


def show_error(msg):
    ctypes.windll.user32.MessageBoxW(0, msg, "音乐播放器", 0x10)


# ---------- Win32 原生"打开文件"对话框（零额外依赖、零常驻内存） ----------

class OPENFILENAMEW(ctypes.Structure):
    _fields_ = [
        ("lStructSize", wintypes.DWORD),
        ("hwndOwner", wintypes.HWND),
        ("hInstance", wintypes.HINSTANCE),
        ("lpstrFilter", wintypes.LPCWSTR),
        ("lpstrCustomFilter", wintypes.LPWSTR),
        ("nMaxCustFilter", wintypes.DWORD),
        ("nFilterIndex", wintypes.DWORD),
        ("lpstrFile", wintypes.LPWSTR),
        ("nMaxFile", wintypes.DWORD),
        ("lpstrFileTitle", wintypes.LPWSTR),
        ("nMaxFileTitle", wintypes.DWORD),
        ("lpstrInitialDir", wintypes.LPCWSTR),
        ("lpstrTitle", wintypes.LPCWSTR),
        ("Flags", wintypes.DWORD),
        ("nFileOffset", wintypes.WORD),
        ("nFileExtension", wintypes.WORD),
        ("lpstrDefExt", wintypes.LPCWSTR),
        ("lCustData", ctypes.c_void_p),
        ("lpfnHook", ctypes.c_void_p),
        ("lpTemplateName", wintypes.LPCWSTR),
        ("pvReserved", ctypes.c_void_p),
        ("dwReserved", wintypes.DWORD),
        ("FlagsEx", wintypes.DWORD),
    ]


def choose_audio_file():
    """弹出系统选歌对话框；取消则返回 None。"""
    buf = ctypes.create_unicode_buffer(1024)
    ofn = OPENFILENAMEW()
    ofn.lStructSize = ctypes.sizeof(ofn)
    ofn.lpstrFilter = AUDIO_FILTER
    ofn.lpstrFile = ctypes.cast(buf, wintypes.LPWSTR)
    ofn.nMaxFile = 1024
    ofn.Flags = 0x1800  # OFN_PATHMUSTEXIST | OFN_FILEMUSTEXIST
    ofn.lpstrTitle = "选择要循环播放的音乐"
    if ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(ofn)):
        return buf.value
    return None


# ---------- 播放 ----------

def loop_frames(path):
    """无限循环产出音频帧；退出或换歌时本轮播完即停。"""
    while not (quit_event.is_set() or switch_event.is_set()):
        yield from miniaudio.stream_file(path)


def wait_quit_or_switch():
    while not quit_event.is_set() and not switch_event.is_set():
        time.sleep(0.2)


def playback_thread():
    while not quit_event.is_set():
        path = current_path[0]
        try:
            gen = loop_frames(path)
            next(gen)  # miniaudio 要求生成器在传入 start() 前先预启动
            with miniaudio.PlaybackDevice() as device:
                device.start(gen)
                wait_quit_or_switch()
        except Exception as exc:
            icon = icon_holder[0]
            if icon is not None and icon.visible:
                icon.notify("播放出错：{}".format(exc), "音乐播放器")
            else:
                show_error("播放出错：\n{}".format(exc))
            # 出错后不要疯狂重试，等换歌或退出
            wait_quit_or_switch()
        switch_event.clear()


# ---------- 托盘 ----------

def song_name():
    return os.path.splitext(os.path.basename(current_path[0]))[0]


def make_icon_image():
    """程序化生成 64x64 音符图标，不依赖外部图片文件。"""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((2, 2, 62, 62), fill=(30, 144, 255, 255))  # 蓝色圆底
    white = (255, 255, 255, 255)
    draw.ellipse((16, 40, 32, 54), fill=white)   # 符头
    draw.rectangle((29, 14, 33, 46), fill=white)  # 符干
    draw.rectangle((29, 14, 46, 19), fill=white)  # 符尾
    return img


def on_choose(icon, item):
    path = choose_audio_file()
    if not path:
        return
    current_path[0] = path
    save_config(path)
    switch_event.set()
    icon.title = "循环播放：" + song_name()
    icon.update_menu()


def on_quit(icon, item):
    quit_event.set()
    icon.stop()


def make_menu():
    return pystray.Menu(
        pystray.MenuItem(lambda item: "正在播放：" + song_name(),
                         None, enabled=False),
        pystray.MenuItem("换歌…", on_choose),
        pystray.MenuItem("退出", on_quit),
    )


def main():
    path = load_config()
    if path is None:
        path = DEFAULT_MUSIC if os.path.exists(DEFAULT_MUSIC) else choose_audio_file()
    if not path:
        return  # 用户取消了选歌，直接退出
    current_path[0] = path
    save_config(path)

    t = threading.Thread(target=playback_thread, daemon=True)
    t.start()

    icon = pystray.Icon("music_loop", make_icon_image(),
                        "循环播放：" + song_name(), make_menu())
    icon_holder[0] = icon
    icon.run()


if __name__ == "__main__":
    main()
