## ADB 模拟器自动化工具
# 简介 / Introduction
ADB 模拟器自动化工具是一个基于 Python 的脚本，用于通过 ADB 命令控制安卓模拟器执行自动化任务。它通过图像识别技术定位屏幕上的元素，并执行点击、滑动、长按等操作。

The ADB Emulator Automation Tool is a Python-based script for automating tasks on Android emulators using ADB commands. It utilizes image recognition technology to locate elements on the screen and perform actions such as clicking, swiping, and long-pressing.

命名逻辑 / Naming Logic
旧格式 (兼容模式) / Old Format (Compatibility Mode)
文件名格式：数字_动作类型.后缀

示例：

1_1.png→ 点击操作

2_2.png→ 拖拽操作

3_3.png→ 向上滑动操作

动作类型说明：

_1：点击

_2：拖拽

_3：向上滑动

File name format: number_actiontype.extension

Examples:

1_1.png→ Click action

2_2.png→ Drag action

3_3.png→ Swipe up action

Action type explanation:

_1: Click

_2: Drag

_3: Swipe up

新格式 (推荐) / New Format (Recommended)
文件名格式：序列号_动作编号_最大尝试次数#成功跳转@失败跳转.后缀

示例：

100_1_20#200@150.png

序列号：100

动作编号：1 (点击)

最大尝试次数：20

成功跳转到序列号200

失败跳转到序列号150

动作编号说明：

0：移动到位置

1：点击

2：向左滑动

3：向右滑动

4：向上滑动

5：向下滑动

6：长按

File name format: sequence_actionnumber_maxattempts#successjump@failurejump.extension

Example:

100_1_20#200@150.png

Sequence number: 100

Action number: 1 (Click)

Max attempts: 20

Jump to sequence 200 on success

Jump to sequence 150 on failure

Action number explanation:

0: Move to position

1: Click

2: Swipe left

3: Swipe right

4: Swipe up

5: Swipe down

6: Long press
# 配置文件 / Configuration File
首次运行时会在脚本同目录生成 config.txt，包含以下可配置参数：

image_folder：图片文件夹路径

confidence：图像匹配置信度阈值

attempts：最大尝试次数

cooldown：操作冷却时间

delay：操作间延迟

max_offset_ratio：随机偏移最大比例

swipe_distance：滑动距离

swipe_duration：滑动持续时间

emulator_wait：模拟器启动等待时间

emulator_path：模拟器可执行文件路径

adb_path：ADB可执行文件路径

device_id：模拟器设备ID

A config.txtfile will be auto-generated in the script directory on first run, containing:

image_folder: Image folder path

confidence: Image matching confidence threshold

attempts: Max attempts

cooldown: Cooldown between operations

delay: Delay between actions

max_offset_ratio: Max random offset ratio

swipe_distance: Swipe distance

swipe_duration: Swipe duration

emulator_wait: Emulator startup wait time

emulator_path: Emulator executable path

adb_path: ADB executable path

device_id: Emulator device ID
# 运行脚本 / Running the Script
python adb_automation.py
脚本会自动：

启动模拟器

连接ADB

按序列号顺序执行图片对应的操作

根据配置执行成功/失败跳转

The script will automatically:

Start the emulator

Connect via ADB

Execute actions in sequence number order

Perform success/failure jumps based on configuration
开机启动管理 / Startup Management
添加开机启动：
python simulator-click.py --add-startup
simulator-click.exe --add-startup
移除开机启动：
python simulator-click.py --remove-startup
simulator-click.exe --remove-startup
Add to startup:
python simulator-click.py --add-startup
simulator-click.exe --add-startup
Remove from startup:
python simulator-click.py --remove-startup
simulator-click.exe --remove-startup
# 注意事项 / Notes
确保模拟器已启用USB调试

图片尺寸应与屏幕分辨率匹配

日志文件保存在脚本目录下的logs文件夹

支持.png, .jpg, .jpeg, .gif, .bmp格式图片

Ensure USB debugging is enabled in the emulator

Image dimensions should match screen resolution

Logs are saved in the logs folder under script directory

Supports .png, .jpg, .jpeg, .gif, .bmp image formats

# 写在最后
本项目原意是为想要制作模拟器脚本的用户提供零代码的方案
因为本项目图片识别十分简单，实际上使用会有很多问题。

简单的使用流程：
下载zip

修改config.txt中参数，如图片文件夹，adb.exe文件地址

用snipaste或其他工具截图保存在图片文件夹内

用tool.exe修改文件名，根据需要，使用# @特殊命名法实现循环等效果

执行simulator-click.exe，也可以根据上面文档调整为开机自启
