# music-loop

一个极简的 Windows 托盘循环音乐播放器：流式解码、低内存占用，右键托盘图标可换歌、退出。

适合场景：后台单曲循环（比如配合会旋转底座的音乐播放器摆件），看电影时点一下即退。

## 功能

- 流式播放 FLAC / MP3 / WAV / OGG（Vorbis），边解码边播，不把文件读进内存
- 托盘图标常驻，菜单：当前歌名 / 换歌… / 退出
- 记住上次选择的歌曲（配置文件在程序同目录）
- 脚本版内存约 35MB

## 使用

### 方式一：直接运行 exe（无需任何环境）

到 [Releases](../../releases) 下载 `music_loop.exe`，双击后弹出选歌对话框，选歌即开始循环播放。

> 杀毒软件可能对 PyInstaller 打包的 exe 误报，加白名单即可。

### 方式二：Python 脚本（更省内存）

需要 Python 3.10+：

```
pip install miniaudio pystray pillow
```

然后双击 `start_music.bat`（无窗口后台运行），或 `python music_loop.py`。

## 进阶：只让蓝牙音箱播放本应用的声音

想让它单独从蓝牙音箱出声、其他应用（电影、游戏等）照常走耳机？Windows 自带按应用分配输出设备的功能：

**设置 → 系统 → 声音 → 高级声音选项 → 应用音量和设备首选项**，把列表中 `music_loop.exe` 的"输出"改成你的蓝牙音箱即可，其他应用保持默认不受影响。

> 注意：应用正在播放声音时才会出现在该列表中，先启动播放器再去设置。

## 自己打包 exe

```
pip install pyinstaller
pyinstaller --onefile --noconsole --name music_loop --hidden-import=_cffi_backend music_loop.py
```

产物在 `dist/music_loop.exe`。

## 不支持的音乐格式

M4A/AAC、APE、WMA、Opus 等格式无法解码，请先转换为 FLAC 或 MP3。

## 许可证

代码以 [MIT](LICENSE) 协议开源。

注意：**仓库中的代码是开源的，但你自己选用的音乐文件有各自的版权**，请勿随仓库分发受版权保护的歌曲。
