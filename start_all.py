# -*- coding: utf-8 -*-
"""
一键启动程序：
同时启动：
1. create_test_files.py  —— LR1 测试文法生成 / 检查工具
2. run_lr1_analyzer.py  —— LR1 语法分析器主界面

使用方式：
1. 直接用 Python 运行（开发调试用）：
   python start_all.py

2. 打包为单个 exe（推荐提交/分发用）：
   先在命令行 cd 到本文件所在目录 Sample-Compiler，然后执行：
   pyinstaller -F -w start_all.py
   生成的 exe 会在 dist/start_all.exe，双击即可一次性启动两个窗口。
"""

import os
import sys
import subprocess
import time


def get_base_dir():
    """
    获取项目根目录：
    - 普通运行：当前 py 文件所在目录
    - 打包为 exe 后：exe 所在目录
    """
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后的 exe 路径
        return os.path.dirname(sys.executable)
    else:
        # 源码运行路径
        return os.path.dirname(os.path.abspath(__file__))


def run_script(script_name):
    """
    在单独的进程中启动一个 Python 脚本
    :param script_name: 脚本文件名（相对于当前目录）
    :return: subprocess.Popen 对象，如果启动失败返回 None
    """
    base_dir = get_base_dir()
    script_path = os.path.join(base_dir, script_name)

    if not os.path.exists(script_path):
        error_msg = f"未找到脚本：{script_path}"
        print(error_msg)
        # 如果是打包后的exe，显示消息框
        if getattr(sys, "frozen", False):
            try:
                import tkinter.messagebox as msgbox
                msgbox.showerror("启动错误", error_msg)
            except:
                pass
        return None

    # 判断运行环境并选择合适的Python解释器
    is_frozen = getattr(sys, "frozen", False)
    
    if is_frozen:
        # 打包为exe后，需要找到Python解释器
        # 优先尝试系统PATH中的python
        python_candidates = ["python", "pythonw", "python3", "python3w"]
        python_exe = None
        
        for candidate in python_candidates:
            if _check_python_exists(candidate):
                python_exe = candidate
                break
        
        # 如果找不到，尝试使用sys.executable（可能是Python解释器本身）
        if not python_exe:
            python_exe = sys.executable
            print(f"警告：未找到系统Python，尝试使用：{python_exe}")
    else:
        # 源码运行，使用当前Python解释器
        python_exe = sys.executable

    # 对于PyQt5 GUI程序，完全移除可能阻止窗口显示的设置
    # 不使用 CREATE_NO_WINDOW 和 STARTUPINFO，让GUI窗口正常显示
    try:
        # 最简单的方式：不设置任何隐藏标志，让程序正常启动
        process = subprocess.Popen(
            [python_exe, script_path],
            cwd=base_dir
        )
        print(f"已启动：{script_name} (PID: {process.pid}, 使用: {python_exe})")
        return process
    except Exception as e:
        error_msg = f"启动 {script_name} 失败：{e}"
        print(error_msg)
        # 如果是打包后的exe，显示消息框
        if getattr(sys, "frozen", False):
            try:
                import tkinter.messagebox as msgbox
                msgbox.showerror("启动错误", error_msg)
            except:
                pass
        return None


def _check_python_exists(python_cmd):
    """检查Python命令是否存在"""
    try:
        result = subprocess.run(
            [python_cmd, "--version"],
            capture_output=True,
            timeout=2,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )
        return result.returncode == 0
    except:
        return False


def main():
    """主函数：启动两个程序"""
    print("=" * 60)
    print("LR(1)语法分析器 - 一键启动工具")
    print("=" * 60)
    
    # 获取基础目录
    base_dir = get_base_dir()
    print(f"工作目录：{base_dir}")
    
    # 检查必要的文件是否存在
    required_files = ["create_test_files.py", "run_lr1_analyzer.py"]
    missing_files = []
    for file in required_files:
        file_path = os.path.join(base_dir, file)
        if not os.path.exists(file_path):
            missing_files.append(file)
    
    if missing_files:
        error_msg = f"缺少必要文件：{', '.join(missing_files)}"
        print(f"错误：{error_msg}")
        if getattr(sys, "frozen", False):
            try:
                import tkinter.messagebox as msgbox
                msgbox.showerror("启动错误", error_msg)
            except:
                pass
        return
    
    # 启动第一个程序：LR1 测试文件生成工具
    print("\n正在启动：create_test_files.py...")
    process1 = run_script("create_test_files.py")
    
    # 稍微延迟，避免同时启动造成资源竞争
    time.sleep(0.5)
    
    # 启动第二个程序：LR1 语法分析主界面
    print("正在启动：run_lr1_analyzer.py...")
    process2 = run_script("run_lr1_analyzer.py")
    
    # 检查启动结果
    if process1 and process2:
        print("\n" + "=" * 60)
        print("两个程序已成功启动！")
        print("=" * 60)
        print("\n提示：")
        print("  - create_test_files.py: LR1测试文件生成工具")
        print("  - run_lr1_analyzer.py: LR1语法分析器主界面")
        print("\n可以切换到对应窗口进行操作。")
        
        # 如果是打包后的exe，等待一段时间后自动退出（让子进程继续运行）
        if getattr(sys, "frozen", False):
            time.sleep(2)  # 等待2秒确保子进程已启动
            print("\n启动脚本将退出，但两个程序会继续运行。")
    else:
        print("\n警告：部分程序启动失败，请检查错误信息。")
        if getattr(sys, "frozen", False):
            try:
                import tkinter.messagebox as msgbox
                msgbox.showwarning("启动警告", "部分程序启动失败，请检查错误信息。")
            except:
                pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断启动")
    except Exception as e:
        error_msg = f"启动过程中发生错误：{e}"
        print(f"\n错误：{error_msg}")
        if getattr(sys, "frozen", False):
            try:
                import tkinter.messagebox as msgbox
                msgbox.showerror("启动错误", error_msg)
            except:
                pass


