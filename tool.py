import os
import re
import logging

# --- 核心配置 ---
# 配置日志系统，使其既能在控制台显示，又能记录到文件
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# --- 通用辅助函数 ---
def parse_filename(filename):
    """解析文件名，提取序号、成功跳转和失败跳转信息"""
    base_name = os.path.splitext(filename)[0]

    success_jump = None
    failure_jump = None

    # 提取并移除成功跳转 (#数字)
    success_match = re.search(r'#(\d+)', base_name)
    if success_match:
        success_jump = int(success_match.group(1))
        base_name = re.sub(r'#\d+', '', base_name)

    # 提取并移除失败跳转 (@数字)
    failure_match = re.search(r'@(\d+)', base_name)
    if failure_match:
        failure_jump = int(failure_match.group(1))
        base_name = re.sub(r'@\d+', '', base_name)

    # 提取序号 (假设序号是文件名中最前面的数字)
    seq_match = re.match(r'^(\d+)', base_name)
    if seq_match:
        sequence_num = int(seq_match.group(1))
        return {
            'original_name': filename,
            'sequence_num': sequence_num,
            'success_jump': success_jump,
            'failure_jump': failure_jump,
            'base': base_name[len(seq_match.group(1)):],  # 序号后的部分
            'ext': os.path.splitext(filename)[1]
        }
    return None


def get_valid_folder_path():
    """获取并验证用户输入的文件夹路径"""
    while True:
        folder_path = input("请输入要操作的文件夹路径: ").strip().strip('"')
        if os.path.isdir(folder_path):
            return folder_path
        else:
            print(f"错误：路径 '{folder_path}' 不存在或不是一个有效的文件夹。请重新输入。")


# --- 功能一：批量添加后缀 ---
def add_suffix_to_files(directory, suffix):
    """在指定目录下所有文件的文件名末尾添加指定字符串（在扩展名之前）"""
    logger.info(f"开始执行【批量添加后缀】功能，目标文件夹: {directory}, 后缀: '{suffix}'")
    if not os.path.exists(directory):
        logger.error(f"错误：目录 '{directory}' 不存在")
        return

    for filename in os.listdir(directory):
        filepath = os.path.join(directory, filename)
        if os.path.isfile(filepath):
            name, ext = os.path.splitext(filename)
            new_filename = f"{name}{suffix}{ext}"
            new_filepath = os.path.join(directory, new_filename)
            try:
                os.rename(filepath, new_filepath)
                logger.info(f"成功: '{filename}' -> '{new_filename}'")
            except Exception as e:
                logger.error(f"重命名 '{filename}' 时出错: {str(e)}")
    logger.info("【批量添加后缀】功能执行完毕。")


# --- 功能二 & 三：序号加减调整 (整合版) ---
def adjust_sequence_numbers(folder_path, threshold, value, operation='add'):
    """
    对大于阈值的序号进行加减操作，保持跳转关系不变。
    加操作时从最大数开始，减操作时从最小数开始，避免命名冲突。
    """
    logger.info(f"开始执行【序号调整】功能，目标文件夹: {folder_path}")
    if not os.path.isdir(folder_path):
        logger.error(f"路径 {folder_path} 不是一个有效的文件夹")
        return

    file_info_list = []
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        if os.path.isfile(file_path):
            info = parse_filename(filename)
            if info:
                file_info_list.append(info)

    if not file_info_list:
        logger.info("文件夹中没有可处理的文件（未识别出任何带前置数字序号的文件）。")
        return

    file_info_list.sort(key=lambda x: x['sequence_num'])
    all_sequences = [info['sequence_num'] for info in file_info_list]
    logger.info(f"检测到的序号范围: {min(all_sequences)} - {max(all_sequences)}")
    logger.info(f"操作: 对大于 {threshold} 的序号进行{('加' if operation == 'add' else '减')}{value}的操作")

    to_operate = [info for info in file_info_list if info['sequence_num'] > threshold]
    if not to_operate:
        logger.info(f"没有大于 {threshold} 的序号，无需操作。")
        return

    # 安全检查 (仅针对减法)
    if operation == 'subtract':
        no_operate_nums = [info['sequence_num'] for info in file_info_list if info['sequence_num'] <= threshold]
        min_to_operate = min(info['sequence_num'] for info in to_operate)
        new_min_to_operate = min_to_operate - value

        if new_min_to_operate <= 0:
            logger.error("操作会导致序号为负数，无法执行。")
            return
        if no_operate_nums and new_min_to_operate <= max(no_operate_nums):
            logger.error(
                f"操作会导致序号范围重合，无法执行。不操作范围最大为 {max(no_operate_nums)}，操作后最小为 {new_min_to_operate}。")
            return

    # 创建映射
    old_to_new_mapping = {
        info['sequence_num']: (info['sequence_num'] + value) if info['sequence_num'] > threshold else info[
            'sequence_num'] for info in file_info_list}
    if operation == 'subtract':
        old_to_new_mapping = {
            info['sequence_num']: (info['sequence_num'] - value) if info['sequence_num'] > threshold else info[
                'sequence_num'] for info in file_info_list}

    logger.info("序号映射关系:")
    for old, new in sorted(old_to_new_mapping.items()):
        logger.info(f"  旧序号 {old} → 新序号 {new}")

    # 确定处理顺序
    if operation == 'add':
        processing_order = sorted(to_operate, key=lambda x: x['sequence_num'], reverse=True)
        logger.info("加操作：从最大序号开始处理以避免冲突。")
    else:  # subtract
        processing_order = sorted(to_operate, key=lambda x: x['sequence_num'])
        logger.info("减操作：从最小序号开始处理以避免冲突。")

    # 执行重命名
    for info in processing_order:
        new_success = old_to_new_mapping.get(info['success_jump'], info['success_jump'])
        new_failure = old_to_new_mapping.get(info['failure_jump'], info['failure_jump'])
        new_name = f"{old_to_new_mapping[info['sequence_num']]}{info['base']}"
        if new_success is not None: new_name += f"#{new_success}"
        if new_failure is not None: new_name += f"@{new_failure}"
        new_name += info['ext']

        old_path, new_path = os.path.join(folder_path, info['original_name']), os.path.join(folder_path, new_name)
        if old_path != new_path:
            os.rename(old_path, new_path)
            logger.info(f"重命名: {info['original_name']} → {new_name}")

    # 更新不操作文件中的跳转序号
    for info in [i for i in file_info_list if i['sequence_num'] <= threshold]:
        new_success = old_to_new_mapping.get(info['success_jump'], info['success_jump'])
        new_failure = old_to_new_mapping.get(info['failure_jump'], info['failure_jump'])
        if new_success == info['success_jump'] and new_failure == info['failure_jump']:
            continue
        new_name = f"{info['sequence_num']}{info['base']}"
        if new_success is not None: new_name += f"#{new_success}"
        if new_failure is not None: new_name += f"@{new_failure}"
        new_name += info['ext']

        old_path, new_path = os.path.join(folder_path, info['original_name']), os.path.join(folder_path, new_name)
        os.rename(old_path, new_path)
        logger.info(f"更新跳转: {info['original_name']} → {new_name}")

    logger.info("【序号调整】功能执行完毕。")


# --- 功能四：按顺序重命名为1, 2, 3... ---
def rename_files_to_sequence(folder_path):
    """将文件夹中的所有文件按字母顺序重命名为 1, 2, 3..."""
    logger.info(f"开始执行【顺序重命名】功能，目标文件夹: {folder_path}")
    if not os.path.isdir(folder_path):
        logger.error(f"错误：'{folder_path}' 不是一个有效的文件夹")
        return

    file_list = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
    if not file_list:
        logger.info("文件夹中没有文件可重命名。")
        return

    file_list.sort()
    renamed_count = 0
    for i, old_name in enumerate(file_list, 1):
        _, ext = os.path.splitext(old_name)
        new_name = f"{i}{ext}"
        old_path, new_path = os.path.join(folder_path, old_name), os.path.join(folder_path, new_name)

        if os.path.exists(new_path):
            logger.warning(f"警告：目标文件 '{new_name}' 已存在，跳过 '{old_name}'")
            continue

        try:
            os.rename(old_path, new_path)
            logger.info(f"重命名: {old_name} -> {new_name}")
            renamed_count += 1
        except Exception as e:
            logger.error(f"重命名失败 '{old_name}': {str(e)}")

    logger.info(f"【顺序重命名】功能执行完毕。共重命名了 {renamed_count} 个文件。")


# --- 主菜单函数 ---
def main():
    """主函数，提供菜单交互"""
    print("=" * 50)
    print("文件批量处理工具")
    print("=" * 50)
    print("请选择要执行的功能：")
    print("1. 批量添加后缀 (在文件名扩展名前添加指定字符串)")
    print("2. 序号加法 (对大于指定值的序号统一增加一个数值)")
    print("3. 序号减法 (对大于指定值的序号统一减少一个数值)")
    print("4. 顺序重命名 (将所有文件按字母顺序重命名为 1, 2, 3...)")
    print("5. 退出")
    print("-" * 50)

    while True:
        choice = input("请输入功能编号 (1-5): ").strip()

        if choice == '5':
            print("感谢使用，程序退出。")
            break

        if choice not in ['1', '2', '3', '4']:
            print("无效输入，请输入数字 1 到 5。")
            continue

        folder_path = get_valid_folder_path()

        if choice == '1':
            suffix = input("请输入要添加的后缀: ")
            add_suffix_to_files(folder_path, suffix)

        elif choice in ['2', '3']:
            try:
                threshold = int(input("请输入阈值 (只操作大于此值的序号): "))
                value = int(input(f"请输入要{'加' if choice == '2' else '减'}的数值: "))
                if value <= 0:
                    print("错误：数值必须为正整数。")
                    continue
                adjust_sequence_numbers(folder_path, threshold, value, 'add' if choice == '2' else 'subtract')
            except ValueError:
                print("无效输入，请输入整数。")

        elif choice == '4':
            rename_files_to_sequence(folder_path)

        print("\n" + "=" * 50 + "\n")  # 分隔符


if __name__ == "__main__":
    main()