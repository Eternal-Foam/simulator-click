import cv2
import numpy as np
import time
import sys
import os
import random
import math
import re
import subprocess
import psutil
import logging
from logging.handlers import RotatingFileHandler
import shutil
import argparse
from datetime import datetime

def setup_logging():
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    os.makedirs(log_dir, exist_ok=True)
    log_filename = os.path.join(log_dir, f"adb_automation_{datetime.now().strftime('%Y%m%d')}.log")
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler = RotatingFileHandler(
        log_filename,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger

logger = setup_logging()

def load_config(config_file="config.txt"):
    default_config = {
        "image_folder": r"D:\picture\jltx",
        "confidence": 0.85,
        "attempts": 40,
        "cooldown": 0.1,
        "delay": 0.3,
        "max_offset_ratio": 0.3,
        "swipe_distance": 1000,
        "swipe_duration": 1000,
        "emulator_wait": 30,
        "emulator_path": r"D:\MuMu\nx_device\12.0\shell\MuMuNxDevice.exe",
        "adb_path": r"D:\MuMu\nx_device\12.0\shell\adb.exe",
        "device_id": "127.0.0.1:16384"
    }
    if not os.path.exists(config_file):
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                f.write("# ADB自动化工具配置文件\n")
                f.write("# 每行格式: 参数名=值\n")
                f.write("# 以下是默认值，可根据需要修改\n\n")
                for key, value in default_config.items():
                    f.write(f"{key}={value}\n")
            logger.info(f"配置文件不存在，已创建默认配置文件: {config_file}")
            return default_config
        except Exception as e:
            logger.warning(f"创建默认配置文件失败: {str(e)}，将使用内置默认值")
            return default_config
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        config = default_config.copy()
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                if key in config:
                    if isinstance(config[key], float):
                        try:
                            config[key] = float(value)
                        except ValueError:
                            logger.warning(f"配置项 {key} 的值 {value} 不是有效的数字，将使用默认值 {config[key]}")
                    elif isinstance(config[key], int):
                        try:
                            config[key] = int(value)
                        except ValueError:
                            logger.warning(f"配置项 {key} 的值 {value} 不是有效的整数，将使用默认值 {config[key]}")
                    else:
                        config[key] = value
        logger.info(f"成功从配置文件加载参数: {config_file}")
        return config
    except Exception as e:
        logger.error(f"读取配置文件失败: {str(e)}，将使用默认值")
        return default_config

class ADBController:
    def __init__(self, adb_path, device_id, max_connect_attempts=5, connect_retry_delay=2):
        self.adb_path = os.path.abspath(adb_path)
        self.device_id = device_id
        self.max_connect_attempts = max_connect_attempts
        self.connect_retry_delay = connect_retry_delay
        if not os.path.exists(self.adb_path):
            raise FileNotFoundError(f"ADB路径不存在：{self.adb_path}")
        if not self._retry_connect_device():
            raise ConnectionError(
                f"经过{max_connect_attempts}次重试，仍无法连接到模拟器（{device_id}）\n"
                f"可能原因：1.模拟器未启动 2.USB调试未开启 3.端口被其他进程占用（非模拟器）"
            )

    def _retry_connect_device(self):
        logger.info(f"尝试连接模拟器（{self.device_id}），最多重试{self.max_connect_attempts}次...")
        for attempt in range(1, self.max_connect_attempts + 1):
            self._run_adb_command(f"connect {self.device_id}", shell=True)
            time.sleep(1)
            result = self._run_adb_command("devices", shell=True)
            if self.device_id in result and ("device" in result or "connected" in result):
                logger.info(f"第{attempt}次尝试：成功连接到模拟器（{self.device_id}）")
                return True
            logger.warning(
                f"第{attempt}次尝试：未检测到有效连接（{self.device_id}），{self.connect_retry_delay}秒后重试...")
            time.sleep(self.connect_retry_delay)
        return False

    def _run_adb_command(self, command, shell=False):
        adb_cmd = f'"{self.adb_path}" -s {self.device_id} {command}' if self.device_id else f'"{self.adb_path}" {command}'
        try:
            result = subprocess.check_output(
                adb_cmd, shell=shell, stderr=subprocess.STDOUT, encoding="utf-8", errors="ignore"
            )
            return result.strip()
        except subprocess.CalledProcessError as e:
            if "device not found" not in e.output and "no devices/emulators found" not in e.output:
                logger.warning(f"ADB命令执行警告：{e.output.strip()}")
            return ""
        except Exception as e:
            logger.error(f"ADB命令执行错误：{str(e)}")
            return ""

    def tap(self, x, y):
        self._run_adb_command(f"shell input tap {x} {y}")
        logger.info(f"[ADB操作] 点击坐标：({x}, {y})")

    def swipe(self, start_x, start_y, end_x, end_y, duration=500):
        self._run_adb_command(f"shell input swipe {start_x} {start_y} {end_x} {end_y} {duration}")
        logger.info(f"[ADB操作] 滑动：({start_x},{start_y}) → ({end_x},{end_y})（耗时{duration}ms）")

    def long_press(self, x, y, duration=5000):
        actual_duration = random.randint(4500, 5500)
        self._run_adb_command(f"shell input swipe {x} {y} {x} {y} {actual_duration}")
        logger.info(f"[ADB操作] 长按坐标：({x}, {y})（实际时长{actual_duration}ms）")

    def screenshot(self, save_path="temp_adb_screenshot.png"):
        cmd = f"exec-out screencap -p > {save_path}"
        self._run_adb_command(cmd, shell=True)
        if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
            return save_path
        logger.warning(f"[警告] 截图失败，文件大小异常：{save_path}")
        return None

def start_emulator(emulator_path, wait_time=30):
    emulator_path = os.path.abspath(emulator_path)
    if not os.path.exists(emulator_path):
        logger.error(f"模拟器路径不存在：{emulator_path}")
        return False
    emulator_name = os.path.basename(emulator_path)
    for proc in psutil.process_iter(['name']):
        if proc.info['name'] == emulator_name:
            logger.info(f"{emulator_name} 已在运行，无需重复启动")
            return True
    try:
        logger.info(f"启动模拟器：{emulator_path}")
        subprocess.Popen(emulator_path, shell=True)
        logger.info(f"等待 {wait_time} 秒让模拟器完全启动...")
        for i in range(wait_time, 0, -1):
            logger.info(f"剩余等待时间: {i}秒", extra={'terminator': '\r'})
            time.sleep(1)
        logger.info("\n模拟器启动完成，准备连接ADB")
        return True
    except Exception as e:
        logger.error(f"启动模拟器失败：{str(e)}")
        return False

def find_image_on_screen(adb_controller, template_path, confidence=0.8, max_attempts=10, cooldown=1):
    try:
        template = cv2.imread(template_path)
        if template is None:
            logger.error(f"无法读取模板图片：{template_path}")
            return None, None, None
        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        template_gray = cv2.GaussianBlur(template_gray, (3, 3), 0)
        template_h, template_w = template_gray.shape
        logger.info(f"[模板信息] 路径：{os.path.basename(template_path)}，尺寸：{template_w}x{template_h}")
    except Exception as e:
        logger.error(f"模板预处理失败：{str(e)}")
        return None, None, None
    highest_confidence = 0.0
    best_match_pos = (0, 0)
    same_confidence_count = 0
    last_confidence = -1.0
    for attempt in range(1, max_attempts + 1):
        screenshot_path = adb_controller.screenshot()
        if not screenshot_path:
            time.sleep(cooldown)
            logger.info(f"[尝试{attempt}/{max_attempts}] 截图失败，{cooldown}秒后重试")
            continue
        screenshot = cv2.imread(screenshot_path)
        screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
        screenshot_gray = cv2.GaussianBlur(screenshot_gray, (3, 3), 0)
        screenshot_h, screenshot_w = screenshot_gray.shape
        current_max_conf = 0.0
        current_best_pos = (0, 0)
        current_scaled_size = (0, 0)
        for scale in np.linspace(0.8, 1.2, 10):
            scaled_template = cv2.resize(
                template_gray, (int(template_w * scale), int(template_h * scale)),
                interpolation=cv2.INTER_CUBIC
            )
            scaled_h, scaled_w = scaled_template.shape
            if scaled_h > screenshot_h or scaled_w > screenshot_w:
                continue
            result = cv2.matchTemplate(screenshot_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            if max_val > current_max_conf:
                current_max_conf = max_val
                current_best_pos = (max_loc[0], max_loc[1])
                current_scaled_size = (scaled_w, scaled_h)
        if current_max_conf > highest_confidence:
            highest_confidence = current_max_conf
            best_match_pos = current_best_pos
            best_scaled_size = current_scaled_size
        if abs(current_max_conf - last_confidence) < 0.01:
            same_confidence_count += 1
            if same_confidence_count >= 3:
                logger.info(f"[尝试{attempt}/{max_attempts}] 连续3次置信度接近，跳过该图片")
                os.remove(screenshot_path)
                return None, None, None
        else:
            same_confidence_count = 1
        last_confidence = current_max_conf
        if highest_confidence >= confidence:
            center_x = best_match_pos[0] + best_scaled_size[0] // 2
            center_y = best_match_pos[1] + best_scaled_size[1] // 2
            logger.info(f"[尝试{attempt}/{max_attempts}] 匹配成功！置信度：{highest_confidence:.4f}")
            os.remove(screenshot_path)
            return center_x, center_y, best_scaled_size
        logger.info(f"[尝试{attempt}/{max_attempts}] 未匹配到图片（最高置信度：{highest_confidence:.4f}）")
        os.remove(screenshot_path)
        time.sleep(cooldown)
    logger.info(f"[匹配结果] 所有尝试失败（最高置信度：{highest_confidence:.4f}）")
    return None, None, None

def generate_random_offset(max_distance_ratio=0.3):
    angle = random.uniform(0, 2 * math.pi)
    distance_ratio = random.uniform(0, max_distance_ratio)
    return angle, distance_ratio

def apply_polar_offset(center_x, center_y, image_size, angle, distance_ratio):
    max_offset = min(image_size[0], image_size[1]) / 2 * distance_ratio
    offset_x = max_offset * math.cos(angle)
    offset_y = max_offset * math.sin(angle)
    new_x = int(center_x + offset_x)
    new_y = int(center_y + offset_y)
    new_x = max(0, min(new_x, 2560))
    new_y = max(0, min(new_y, 1440))
    return new_x, new_y

def get_action_type_from_filename(file_path):
    filename = os.path.basename(file_path)
    name_without_ext = os.path.splitext(filename)[0]
    name_without_ext = re.sub(r'#\d+@\d+$|#\d+$|@\d+$', '', name_without_ext)
    if name_without_ext.endswith('_1'):
        return 'click'
    elif name_without_ext.endswith('_2'):
        return 'drag'
    elif name_without_ext.endswith('_3'):
        return 'swipe_up'
    else:
        return 'unknown'

def extract_number_from_filename(file_name):
    file_name = re.sub(r'#\d+@\d+$|#\d+$|@\d+$', '', file_name)
    numbers = re.findall(r'\d+', file_name)
    return int(numbers[-1]) if numbers else 0

def natural_sort_key(filename):
    filename = re.sub(r'#\d+@\d+$|#\d+$|@\d+$', '', filename)
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r'(\d+)', filename)]

def get_image_files(folder_path):
    image_files = []
    valid_extensions = ('.png', '.jpg', '.jpeg', '.gif', '.bmp')
    if not os.path.exists(folder_path):
        logger.error(f"文件夹不存在：{folder_path}")
        return image_files
    for file_name in os.listdir(folder_path):
        if file_name.lower().endswith(valid_extensions):
            image_files.append(os.path.join(folder_path, file_name))
    image_files.sort(key=lambda x: natural_sort_key(os.path.basename(x)))
    return image_files

def parse_filename_parameters(filename):
    base_name = os.path.splitext(filename)[0]
    success_jump_match = re.search(r'#(\d+)', base_name)
    success_jump_target = int(success_jump_match.group(1)) if success_jump_match else None
    remaining_after_success = re.sub(r'#\d+', '', base_name) if success_jump_match else base_name
    jump_match = re.search(r'@(\d+)', remaining_after_success)
    jump_target = int(jump_match.group(1)) if jump_match else None
    name_without_ext = re.sub(r'#\d+@\d+$|#\d+$|@\d+$', '', base_name)
    patterns = [
        (r'^(\d+)_(\d+)_(\d+)$', lambda m: (int(m[1]), int(m[2]), int(m[3]))),
        (r'^(\d+)_(\d+)$', lambda m: (int(m[1]), int(m[2]), 25)),
        (r'^(\d+)__(\d+)$', lambda m: (int(m[1]), 1, int(m[2]))),
        (r'^(\d+)$', lambda m: (int(m[1]), 1, 25))
    ]
    for pattern, parser in patterns:
        match = re.match(pattern, name_without_ext)
        if match:
            sequence_num, action_type_num, max_attempts = parser(match)
            return sequence_num, action_type_num, max_attempts, jump_target, success_jump_target
    return None, None, None, jump_target, success_jump_target

def move_to_image(adb_controller, template_path, confidence=0.8, max_attempts=10, cooldown=1, max_distance_ratio=0.3):
    center_x, center_y, image_size = find_image_on_screen(
        adb_controller, template_path, confidence, max_attempts, cooldown
    )
    if center_x and center_y:
        angle, distance_ratio = generate_random_offset(max_distance_ratio)
        target_x, target_y = apply_polar_offset(center_x, center_y, image_size, angle, distance_ratio)
        logger.info(f"[移动操作] 目标位置：({target_x},{target_y})（原中心：({center_x},{center_y})）")
        return True
    return False

def click_on_image(adb_controller, template_path, confidence=0.8, max_attempts=10, cooldown=1, max_distance_ratio=0.3):
    center_x, center_y, image_size = find_image_on_screen(
        adb_controller, template_path, confidence, max_attempts, cooldown
    )
    if center_x and center_y:
        angle, distance_ratio = generate_random_offset(max_distance_ratio)
        target_x, target_y = apply_polar_offset(center_x, center_y, image_size, angle, distance_ratio)
        adb_controller.tap(target_x, target_y)
        time.sleep(random.uniform(0.1, 0.3))
        logger.info(f"[点击操作] 完成（目标坐标：({target_x},{target_y})）")
        return True
    return False

def long_press_on_image(adb_controller, template_path, confidence=0.8, max_attempts=10, cooldown=1,
                        max_distance_ratio=0.3):
    center_x, center_y, image_size = find_image_on_screen(
        adb_controller, template_path, confidence, max_attempts, cooldown
    )
    if center_x and center_y:
        angle, distance_ratio = generate_random_offset(max_distance_ratio)
        target_x, target_y = apply_polar_offset(center_x, center_y, image_size, angle, distance_ratio)
        adb_controller.long_press(target_x, target_y)
        time.sleep(random.uniform(0.1, 0.3))
        logger.info(f"[长按操作] 完成（目标坐标：({target_x},{target_y})）")
        return True
    return False

def swipe_on_image(adb_controller, template_path, direction, confidence=0.8, max_attempts=10, cooldown=1,
                   max_distance_ratio=0.3, swipe_distance=300, duration=1000):
    center_x, center_y, image_size = find_image_on_screen(
        adb_controller, template_path, confidence, max_attempts, cooldown
    )
    if center_x and center_y:
        angle, distance_ratio = generate_random_offset(max_distance_ratio)
        start_x, start_y = apply_polar_offset(center_x, center_y, image_size, angle, distance_ratio)
        direction_map = {
            'left': (start_x - swipe_distance, start_y),
            'right': (start_x + swipe_distance, start_y),
            'up': (start_x, start_y - swipe_distance),
            'down': (start_x, start_y + swipe_distance)
        }
        if direction not in direction_map:
            logger.error(f"不支持的滑动方向：{direction}")
            return False
        end_x, end_y = direction_map[direction]
        adb_controller.swipe(start_x, start_y, end_x, end_y, duration)
        time.sleep(random.uniform(0.1, 0.3))
        logger.info(f"[{direction.upper()}滑动] 完成（起点→终点：({start_x},{start_y})→({end_x},{end_y})）")
        return True
    return False

def add_to_startup(program_name=None, program_path=None):
    try:
        if not program_name:
            program_name = "ADB模拟器自动化工具"
        if not program_path:
            program_path = os.path.abspath(sys.argv[0])
        startup_folder = os.path.join(os.environ['APPDATA'], 'Microsoft', 'Windows', 'Start Menu', 'Programs',
                                      'Startup')
        shortcut_path = os.path.join(startup_folder, f"{program_name}.lnk")
        if os.path.exists(shortcut_path):
            logger.info(f"程序已在开机启动列表中：{shortcut_path}")
            return True
        import winshell
        from win32com.client import Dispatch
        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = program_path
        shortcut.WorkingDirectory = os.path.dirname(program_path)
        shortcut.Description = program_name
        shortcut.Save()
        logger.info(f"成功添加到开机启动：{shortcut_path}")
        return True
    except Exception as e:
        logger.error(f"添加到开机启动失败：{str(e)}")
        return False

def remove_from_startup(program_name="ADB模拟器自动化工具"):
    try:
        startup_folder = os.path.join(os.environ['APPDATA'], 'Microsoft', 'Windows', 'Start Menu', 'Programs',
                                      'Startup')
        shortcut_path = os.path.join(startup_folder, f"{program_name}.lnk")
        if os.path.exists(shortcut_path):
            os.remove(shortcut_path)
            logger.info(f"已从开机启动中移除：{shortcut_path}")
            return True
        else:
            logger.info(f"程序不在开机启动列表中：{shortcut_path}")
            return True
    except Exception as e:
        logger.error(f"从开机启动中移除失败：{str(e)}")
        return False

def main():
    parser = argparse.ArgumentParser(description="ADB模拟器自动化工具")
    parser.add_argument('--add-startup', action='store_true', help='添加程序到开机启动项')
    parser.add_argument('--remove-startup', action='store_true', help='从开机启动项移除程序')
    args = parser.parse_args()
    if args.add_startup:
        print("正在尝试添加到开机启动...")
        setup_logging()
        success = add_to_startup()
        print("操作完成，按任意键退出...")
        input()
        sys.exit(0 if success else 1)
    if args.remove_startup:
        print("正在尝试从开机启动移除...")
        setup_logging()
        success = remove_from_startup()
        print("操作完成，按任意键退出...")
        input()
        sys.exit(0 if success else 1)
    setup_logging()
    config = load_config()
    logger.info("=" * 50)
    logger.info("ADB模拟器自动化工具 - 配置信息")
    logger.info(f"图片文件夹路径: {config['image_folder']}")
    logger.info(f"模拟器路径: {config['emulator_path']}")
    logger.info(f"ADB路径: {config['adb_path']}")
    logger.info(f"模拟器连接地址: {config['device_id']}")
    logger.info("=" * 50)
    if not start_emulator(config["emulator_path"], config["emulator_wait"]):
        logger.error("无法启动模拟器，程序退出")
        input("按任意键退出...")
        sys.exit(1)
    try:
        adb = ADBController(
            adb_path=config["adb_path"],
            device_id=config["device_id"],
            max_connect_attempts=5,
            connect_retry_delay=2
        )
        logger.info(f"ADB初始化成功！ADB路径：{adb.adb_path}，模拟器：{adb.device_id}")
    except Exception as e:
        logger.error(f"ADB初始化失败：{str(e)}")
        input("按任意键退出...")
        sys.exit(1)
    image_folder = config["image_folder"]
    if os.path.isfile(image_folder):
        image_files = [image_folder]
    else:
        image_files = get_image_files(image_folder)
        if not image_files:
            logger.error(f"文件夹{image_folder}中无有效图片")
            input("按任意键退出...")
            sys.exit(1)
        logger.info(f"找到{len(image_files)}张图片，按序号执行")
    processed_files = []
    for image_path in image_files:
        filename = os.path.basename(image_path)
        seq_num, action_num, max_attempts, jump_target, success_jump_target = parse_filename_parameters(filename)
        if seq_num is not None:
            action_map = {
                0: 'move', 1: 'click', 2: 'swipe_left', 3: 'swipe_right',
                4: 'swipe_up', 5: 'swipe_down', 6: 'long_press'
            }
            action_type = action_map.get(action_num, 'unknown')
            processed_files.append({
                'path': image_path, 'seq': seq_num, 'action': action_type,
                'max_attempts': max_attempts, 'jump': jump_target, 'success_jump': success_jump_target,
                'format': 'new'
            })
        else:
            action_type = get_action_type_from_filename(image_path)
            seq_num = extract_number_from_filename(filename)
            processed_files.append({
                'path': image_path, 'seq': seq_num, 'action': action_type,
                'max_attempts': config["attempts"], 'jump': None, 'success_jump': None,
                'format': 'old'
            })
    processed_files.sort(key=lambda x: x['seq'])
    logger.info("\n[执行计划] 操作列表：")
    for i, file_info in enumerate(processed_files, 1):
        action_desc = {
            'move': '移动到位置', 'click': '点击', 'swipe_left': '向左滑动',
            'swipe_right': '向右滑动', 'swipe_up': '向上滑动', 'swipe_down': '向下滑动',
            'long_press': '长按', 'unknown': '未知操作'
        }[file_info['action']]
        jump_info = ""
        if file_info['success_jump']:
            jump_info += f" 成功跳转→{file_info['success_jump']}"
        if file_info['jump']:
            jump_info += f" 失败跳转→{file_info['jump']}"
        logger.info(f"  {i}. 序号{file_info['seq']}：{os.path.basename(file_info['path'])} | {action_desc} {jump_info}")
    all_success = True
    i = 0
    total = len(processed_files)
    while i < total:
        file_info = processed_files[i]
        img_path = file_info['path']
        action = file_info['action']
        max_attempts = file_info['max_attempts']
        jump_target = file_info['jump']
        success_jump_target = file_info['success_jump']
        current_seq = file_info['seq']
        logger.info(f"\n[执行进度] 第{i + 1}/{total}个操作：{os.path.basename(img_path)}（序号{current_seq}）")
        success = False
        if action == 'move':
            success = move_to_image(
                adb, img_path, config["confidence"], max_attempts, config["cooldown"], config["max_offset_ratio"]
            )
        elif action == 'click':
            success = click_on_image(
                adb, img_path, config["confidence"], max_attempts, config["cooldown"], config["max_offset_ratio"]
            )
        elif action == 'long_press':
            success = long_press_on_image(
                adb, img_path, config["confidence"], max_attempts, config["cooldown"], config["max_offset_ratio"]
            )
        elif action.startswith('swipe_'):
            direction = action.replace('swipe_', '')
            success = swipe_on_image(
                adb, img_path, direction, config["confidence"], max_attempts, config["cooldown"],
                config["max_offset_ratio"], config["swipe_distance"], int(config["swipe_duration"])
            )
        else:
            logger.warning(f"未知操作类型：{action}，跳过")
            success = True
        if not success:
            all_success = False
            logger.warning("[操作结果] 失败")
            if jump_target is not None:
                jump_idx = next((idx for idx, f in enumerate(processed_files) if f['seq'] == jump_target), None)
                if jump_idx is not None:
                    logger.info(f"[跳转] 失败→序号{jump_target}")
                    i = jump_idx
                    continue
                else:
                    logger.warning(f"[跳转] 未找到序号{jump_target}，继续下一个")
        else:
            logger.info("[操作结果] 成功")
            if success_jump_target is not None:
                jump_idx = next((idx for idx, f in enumerate(processed_files) if f['seq'] == success_jump_target), None)
                if jump_idx is not None:
                    logger.info(f"[跳转] 成功→序号{success_jump_target}")
                    i = jump_idx
                    continue
                else:
                    logger.warning(f"[跳转] 未找到序号{success_jump_target}，继续下一个")
        i += 1
        if i < total:
            logger.info(f"[等待] {config['delay']}秒后执行下一个操作")
            time.sleep(config['delay'])
    logger.info("\n" + "=" * 50)
    if all_success:
        logger.info("[最终结果] 所有操作执行成功！")
    else:
        logger.info("[最终结果] 部分操作执行失败")
    input("操作完成，按任意键退出...")
    sys.exit(0 if all_success else 1)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.critical(f"程序运行出错：{str(e)}", exc_info=True)
        input("程序出错，按任意键退出...")
        sys.exit(1)