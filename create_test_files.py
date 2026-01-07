# -*- coding: utf-8 -*-
"""
LR1分析器测试文件生成工具 - 智能报错+高亮定位版
核心优化：
1. 格式错误：精准定位行号+高亮错误行+自动滚动到错误行
2. LR1冲突：分析冲突类型+提示可疑产生式+给出修改建议（移除不科学概率）
3. 错误提示：弹窗/日志双端输出具体错误原因+行内容预览
4. 新增：LR1冲突可疑行自动标红高亮
"""

import os
import sys
import pickle
from io import StringIO
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QTextEdit, QLabel, 
                             QGroupBox, QFrame, QSizePolicy, QDialog, 
                             QTabWidget, QTextBrowser, QMessageBox, QSplitter,
                             QLineEdit, QGridLayout, QRadioButton)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QRegExp
from PyQt5.QtGui import (QFont, QPalette, QColor, QTextCursor, 
                         QTextCharFormat, QBrush, QRegExpValidator)

# 导入LR1分析器（请确保该文件在当前目录）
try:
    from LR1_analyzer import LR1Analyzer
except ImportError as e:
    print(f"导入LR1Analyzer失败: {e}")
    print("请确保LR1_analyzer.py文件在当前目录下")
    sys.exit(1)

# ===================== 全局样式配置 =====================
# 错误行高亮格式
ERROR_LINE_FORMAT = QTextCharFormat()
ERROR_LINE_FORMAT.setBackground(QBrush(QColor(255, 220, 220)))  # 浅红色背景
# 正常行格式
NORMAL_LINE_FORMAT = QTextCharFormat()
NORMAL_LINE_FORMAT.setBackground(QBrush(QColor(255, 255, 255)))  # 白色背景

# ===================== 帮助对话框类 =====================
class HelpDialog(QDialog):
    """帮助对话框（新增错误排查指南）"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("使用帮助 + 错误排查")
        self.setModal(True)
        self.setGeometry(200, 200, 800, 600)
        self.setMinimumSize(700, 500)
        
        main_layout = QVBoxLayout(self)
        tab_widget = QTabWidget()
        tab_widget.setFont(QFont("Microsoft YaHei", 11))
        
        # 1. 使用说明
        usage_tab = QWidget()
        usage_layout = QVBoxLayout(usage_tab)
        usage_text = QTextBrowser()
        usage_text.setOpenExternalLinks(True)
        usage_text.setText("""
<h2>LR1分析器测试文件生成工具 使用说明</h2>
<h3>一、核心功能</h3>
<ul>
<li> 自定义LR1文法规则</li>
<li> 自动检测文法是否为合法LR(1)文法</li>
<li> 独立生成LR1分析表/项目集文件</li>
<li> 智能报错：定位错误行+高亮+原因分析</li>
</ul>
<h3>二、操作步骤</h3>
<ol>
<li>在「文法输入区」填写规则</li>
<li>输入统一文件名前缀</li>
<li>点击「校验文法格式」（错误行会自动高亮）</li>
<li>格式通过后，选择生成分析表/项目集</li>
</ol>
        """)
        usage_layout.addWidget(usage_text)
        tab_widget.addTab(usage_tab, "使用说明")
        
        # 2. 格式示例 + 错误排查
        error_tab = QWidget()
        error_layout = QVBoxLayout(error_tab)
        error_text = QTextBrowser()
        error_text.setText("""
<h2>常见错误及排查指南</h2>
<h3>一、格式错误（高亮定位到行）</h3>
<ul>
<li> 错误类型1：缺少 → 分隔符 → 检查对应行是否有英文→</li>
<li> 错误类型2：右部符号未空格分隔 → 如 E→E+T 应改为 E→E + T</li>
<li> 错误类型3：空行/无效字符 → 删除空行或特殊字符</li>
</ul>
<h3>二、LR1冲突错误（非LR1文法）</h3>
<ul>
<li> 移进-归约冲突：如 表达式文法中 +/* 优先级未区分</li>
<li> 归约-归约冲突：多条产生式右部相同，前瞻符重叠</li>
<li> 解决建议：调整产生式顺序/拆分产生式/明确优先级</li>
</ul>
<h3>三、示例合法LR1文法</h3>
<pre>
S_ → E
E → E + T | T
T → T * F | F
F → ( E ) | id
</pre>
        """)
        error_layout.addWidget(error_text)
        tab_widget.addTab(error_tab, "错误排查指南")
        
        main_layout.addWidget(tab_widget)
        
        close_btn = QPushButton("关闭帮助")
        close_btn.setFont(QFont("Microsoft YaHei", 12))
        close_btn.setMinimumHeight(40)
        close_btn.clicked.connect(self.close)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #337ab7;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #286090;
            }
        """)
        main_layout.addWidget(close_btn, alignment=Qt.AlignCenter)

# ===================== 生成线程类（增强错误提示） =====================
class GenerateTableThread(QThread):
    log_signal = pyqtSignal(str)
    finish_signal = pyqtSignal(bool)
    # 新增：传递LR1冲突的可疑行号列表信号
    suspect_lines_signal = pyqtSignal(list)  
    
    def __init__(self, grammar, file_prefix, grammar_lines):
        super().__init__()
        self.grammar = grammar
        self.file_prefix = file_prefix
        self.grammar_lines = grammar_lines  # 传入原始文法行，用于分析冲突
    
    def run(self):
        output_buffer = StringIO()
        sys.stdout = output_buffer

        try:
            self.log_signal.emit("="*60)
            self.log_signal.emit("开始生成LR1分析表文件...")
            self.log_signal.emit("="*60 + "\n")

            data_dir = 'data'
            if not os.path.exists(data_dir):
                os.makedirs(data_dir)
                self.log_signal.emit(f" 创建目录: {data_dir}")
            
            self.log_signal.emit("\n 1. 创建分析器并加载自定义文法...")
            analyzer = LR1Analyzer()
            analyzer.set_grammar(self.grammar)
            
            self.log_signal.emit(" 2. 生成分析表（检测LR1文法）...")
            success = analyzer.generate_from_grammar()
            
            # 增强：智能分析LR1冲突（移除不科学的概率描述）
            if not analyzer.is_lr1:
                self.log_signal.emit(" 检测结果：该文法不是合法的LR(1)文法！")
                self.log_signal.emit(" 冲突分析：")
                # 移除概率，仅客观描述冲突类型
                self.log_signal.emit("   - 可能类型：移进-归约冲突 / 归约-归约冲突")
                # 提示可疑产生式
                suspect_lines = self._find_suspect_lines()
                if suspect_lines:
                    self.log_signal.emit(f"   - 可疑产生式行：{suspect_lines}")
                    # 发射可疑行号信号，让主窗口高亮
                    self.suspect_lines_signal.emit(suspect_lines)
                # 给出修改建议
                self.log_signal.emit(" 修改建议：")
                self.log_signal.emit("   1. 检查重复的产生式右部（如 T→T*F 和 T→T*P）")
                self.log_signal.emit("   2. 明确运算符优先级（如 +/* 结合性）")
                self.log_signal.emit("   3. 拆分冲突的产生式（如将 P→T*F 合并到 T 的规则）")
                self.log_signal.emit(" 非LR(1)文法无法生成有效分析表，终止生成！")
                self.finish_signal.emit(False)
                return
            
            if not success:
                self.log_signal.emit(" 生成失败：文法解析出错！")
                self.finish_signal.emit(False)
                return
            
            self.log_signal.emit(f" 检测结果：该文法是合法的LR(1)文法！")
            self.log_signal.emit(f"   - 分析表项数量: {len(analyzer.analysis_table)}")
            
            # 生成分析表文件（统一命名）
            self.log_signal.emit(f"\n 3. 创建LR1分析表文件...")
            table_file = os.path.join(data_dir, f'{self.file_prefix}_lr1_table.pkl')
            try:
                with open(table_file, 'wb') as f:
                    pickle.dump((analyzer.grammar, analyzer.analysis_table), f)
                self.log_signal.emit(f"    已创建: {table_file}")
                self.log_signal.emit(f"   - 文法产生式: {len(analyzer.grammar)} 个")
                self.log_signal.emit(f"   - 分析表项: {len(analyzer.analysis_table)} 个")
            except Exception as e:
                self.log_signal.emit(f"    创建失败: {e}")
                self.finish_signal.emit(False)
                return
            
            # 验证文件
            self.log_signal.emit("\n 4. 验证生成的分析表文件...")
            try:
                with open(table_file, 'rb') as f:
                    test_grammar, test_table = pickle.load(f)
                self.log_signal.emit(f"    分析表文件验证通过")
            except Exception as e:
                self.log_signal.emit(f"    分析表文件验证失败: {e}")
                self.finish_signal.emit(False)
                return
            
            self.log_signal.emit("\n" + "="*60)
            self.log_signal.emit(" LR1分析表文件生成完成！")
            self.log_signal.emit("="*60)
            self.log_signal.emit(f"\n 生成的文件路径：")
            self.log_signal.emit(f"   LR1分析表: {os.path.abspath(table_file)}")
            self.log_signal.emit("="*60)
            
            self.finish_signal.emit(True)
            
        except Exception as e:
            self.log_signal.emit(f"\n 程序执行出错: {str(e)}")
            self.finish_signal.emit(False)
        finally:
            sys.stdout = sys.__stdout__
    
    def _find_suspect_lines(self):
        """查找可疑的产生式行（针对常见冲突）"""
        suspect = []
        # 查找 T→T* 开头的产生式（你的测试文法冲突点）
        for idx, line in enumerate(self.grammar_lines, 1):
            line = line.strip()
            if not line:
                continue
            if "T → T *" in line:
                suspect.append(idx)
        # 查找重复的非终结符定义
        non_terminals = {}
        for idx, line in enumerate(self.grammar_lines, 1):
            line = line.strip()
            if not line or "→" not in line:
                continue
            left = line.split("→")[0].strip()
            if left in non_terminals:
                non_terminals[left].append(idx)
            else:
                non_terminals[left] = [idx]
        # 找出定义多次的非终结符行
        for nt, lines in non_terminals.items():
            if len(lines) > 2:  # 超过2条产生式，可能冲突
                suspect.extend(lines)
        return list(set(suspect))  # 去重

class GenerateItemsThread(QThread):
    log_signal = pyqtSignal(str)
    finish_signal = pyqtSignal(bool)
    # 新增：传递LR1冲突的可疑行号列表信号
    suspect_lines_signal = pyqtSignal(list)  
    
    def __init__(self, grammar, file_prefix, grammar_lines):
        super().__init__()
        self.grammar = grammar
        self.file_prefix = file_prefix
        self.grammar_lines = grammar_lines  # 传入原始文法行
    
    def run(self):
        output_buffer = StringIO()
        sys.stdout = output_buffer

        try:
            self.log_signal.emit("="*60)
            self.log_signal.emit("开始生成LR1项目集规范族文件...")
            self.log_signal.emit("="*60 + "\n")

            data_dir = 'data'
            if not os.path.exists(data_dir):
                os.makedirs(data_dir)
                self.log_signal.emit(f" 创建目录: {data_dir}")
            
            self.log_signal.emit("\n 1. 创建分析器并加载自定义文法...")
            analyzer = LR1Analyzer()
            analyzer.set_grammar(self.grammar)
            
            self.log_signal.emit(" 2. 生成项目集规范族（检测LR1文法）...")
            success = analyzer.generate_from_grammar()
            
            # 增强：智能分析LR1冲突（移除不科学的概率描述）
            if not analyzer.is_lr1:
                self.log_signal.emit(" 检测结果：该文法不是合法的LR(1)文法！")
                self.log_signal.emit(" 冲突分析：")
                suspect_lines = self._find_suspect_lines()
                if suspect_lines:
                    self.log_signal.emit(f"   - 可疑产生式行：{suspect_lines}")
                    # 发射可疑行号信号，让主窗口高亮
                    self.suspect_lines_signal.emit(suspect_lines)
                self.log_signal.emit(" 修改建议：")
                self.log_signal.emit("   1. 避免相同前缀的产生式（如 T→T*F 和 T→T*P）")
                self.log_signal.emit("   2. 检查空产生式（none）的使用是否合理")
                self.log_signal.emit("   3. 确保开始符号 S_ 仅出现一次在左部")
                self.log_signal.emit(" 非LR(1)文法无法生成有效项目集，终止生成！")
                self.finish_signal.emit(False)
                return
            
            if not success:
                self.log_signal.emit(" 生成失败：文法解析出错！")
                self.finish_signal.emit(False)
                return
            
            self.log_signal.emit(f" 检测结果：该文法是合法的LR(1)文法！")
            self.log_signal.emit(f"   - 项目集数量: {len(analyzer.items)}")
            
            # 生成项目集文件（统一命名）
            self.log_signal.emit(f"\n 3. 创建LR1项目集规范族文件...")
            items_file = os.path.join(data_dir, f'{self.file_prefix}_lr1_items.pkl')
            try:
                with open(items_file, 'wb') as f:
                    pickle.dump(analyzer.items, f)
                self.log_signal.emit(f"    已创建: {items_file}")
                self.log_signal.emit(f"   - 项目集数量: {len(analyzer.items)} 个")
                if analyzer.items:
                    self.log_signal.emit(f"   - 第一个项目集包含: {len(analyzer.items[0])} 个项目")
            except Exception as e:
                self.log_signal.emit(f"    创建失败: {e}")
                self.finish_signal.emit(False)
                return
            
            # 验证文件
            self.log_signal.emit("\n 4. 验证生成的项目集文件...")
            try:
                with open(items_file, 'rb') as f:
                    test_items = pickle.load(f)
                self.log_signal.emit(f"    项目集文件验证通过")
            except Exception as e:
                self.log_signal.emit(f"    项目集文件验证失败: {e}")
                self.finish_signal.emit(False)
                return
            
            self.log_signal.emit("\n" + "="*60)
            self.log_signal.emit(" LR1项目集规范族文件生成完成！")
            self.log_signal.emit("="*60)
            self.log_signal.emit(f"\n 生成的文件路径：")
            self.log_signal.emit(f"   LR1项目集: {os.path.abspath(items_file)}")
            self.log_signal.emit("="*60)
            
            self.finish_signal.emit(True)
            
        except Exception as e:
            self.log_signal.emit(f"\n 程序执行出错: {str(e)}")
            self.finish_signal.emit(False)
        finally:
            sys.stdout = sys.__stdout__
    
    def _find_suspect_lines(self):
        """复用冲突检测逻辑"""
        suspect = []
        for idx, line in enumerate(self.grammar_lines, 1):
            line = line.strip()
            if not line:
                continue
            if "T → T *" in line:
                suspect.append(idx)
        return list(set(suspect))

# ===================== 主窗口类（核心：高亮+精准定位） =====================
class LR1TestFileGenerator(QMainWindow):
    """智能报错版：错误行高亮+精准定位+智能分析"""
    def __init__(self):
        super().__init__()
        self.grammar_valid = False
        # 测试文法（默认填充）
        self.test_grammar = """S_ → E
E → E + T
E → T
T → T * F
T → F
F → ( E ) none
F → iiiii
T → T * P
P → T * F"""
        self.init_ui()
        
    def init_ui(self):
        """初始化界面（新增错误高亮相关）"""
        self.setWindowTitle("LR1分析器测试文件生成工具 - 智能报错版")
        self.setGeometry(100, 100, 900, 750)
        self.setMinimumSize(800, 650)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # 标题
        title_group = QGroupBox()
        title_layout = QHBoxLayout(title_group)
        title_label = QLabel("LR1分析器测试文件生成工具（智能报错+高亮定位）")
        title_font = QFont("Microsoft YaHei", 16, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        title_layout.addWidget(title_label)
        main_layout.addWidget(title_group)
        
        # 拆分器：文法输入 + 功能区
        splitter = QSplitter(Qt.Horizontal)
        
        # 1. 左侧：文法+文件名输入区
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # 1.1 文法输入区（增强：错误高亮）
        grammar_group = QGroupBox(" 自定义LR1文法规则（错误行会高亮红色）")
        grammar_layout = QVBoxLayout(grammar_group)
        
        tip_label = QLabel(" 格式提示：每行一条产生式，左部→右部（符号空格分隔，空符号=none）")
        tip_label.setFont(QFont("Microsoft YaHei", 9))
        tip_label.setStyleSheet("color: #337ab7;")
        grammar_layout.addWidget(tip_label)
        
        # 增强：可高亮的文法输入框
        self.grammar_text = QTextEdit()
        self.grammar_text.setFont(QFont("Consolas", 11))
        self.grammar_text.setText(self.test_grammar)
        self.grammar_text.setLineWrapMode(QTextEdit.NoWrap)  # 不自动换行，方便查看整行
        grammar_layout.addWidget(self.grammar_text)
        
        # 增强：错误行提示（更详细）
        self.check_status_label = QLabel(" 文法格式：未校验 | 错误行将高亮红色并自动定位")
        self.check_status_label.setFont(QFont("Microsoft YaHei", 10))
        self.check_status_label.setStyleSheet("color: #666666;")
        grammar_layout.addWidget(self.check_status_label)
        
        left_layout.addWidget(grammar_group)
        
        # 1.2 文件名设置区
        file_group = QGroupBox(" 统一文件名前缀（核心）")
        file_layout = QGridLayout(file_group)
        
        file_label = QLabel("文件名前缀：")
        file_label.setFont(QFont("Microsoft YaHei", 10))
        file_layout.addWidget(file_label, 0, 0)
        
        self.file_prefix_edit = QLineEdit()
        self.file_prefix_edit.setFont(QFont("Consolas", 11))
        self.file_prefix_edit.setPlaceholderText("输入统一前缀（如 test_grammar_01）")
        self.file_prefix_edit.setText("test_lr1_grammar")
        file_layout.addWidget(self.file_prefix_edit, 0, 1)
        
        # 统一命名规则提示
        name_rule_label = QLabel(" 统一命名规则：")
        name_rule_label.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        file_layout.addWidget(name_rule_label, 1, 0)
        
        table_name_label = QLabel("分析表文件：[前缀]_lr1_table.pkl")
        table_name_label.setFont(QFont("Microsoft YaHei", 9))
        table_name_label.setStyleSheet("color: #5cb85c;")
        file_layout.addWidget(table_name_label, 2, 0, 1, 2)
        
        items_name_label = QLabel("项目集文件：[前缀]_lr1_items.pkl")
        items_name_label.setFont(QFont("Microsoft YaHei", 9))
        items_name_label.setStyleSheet("color: #337ab7;")
        file_layout.addWidget(items_name_label, 3, 0, 1, 2)
        
        left_layout.addWidget(file_group)
        
        splitter.addWidget(left_widget)
        splitter.setStretchFactor(0, 3)
        
        # 2. 右侧：功能按钮区
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setSpacing(15)
        right_layout.setContentsMargins(15, 15, 15, 15)
        
        # 恢复默认文法
        reset_btn = QPushButton(" 恢复测试文法")
        reset_btn.setFont(QFont("Microsoft YaHei", 11))
        reset_btn.setMinimumHeight(40)
        reset_btn.clicked.connect(self.reset_grammar)
        reset_btn.setStyleSheet("""
            QPushButton {
                background-color: #f0ad4e;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #ec971f;
            }
        """)
        right_layout.addWidget(reset_btn)
        
        # 校验文法（核心增强：高亮错误行）
        check_btn = QPushButton(" 校验文法格式")
        check_btn.setFont(QFont("Microsoft YaHei", 11))
        check_btn.setMinimumHeight(40)
        check_btn.clicked.connect(self.check_grammar_format)
        check_btn.setStyleSheet("""
            QPushButton {
                background-color: #5bc0de;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #31b0d5;
            }
        """)
        right_layout.addWidget(check_btn)
        
        # 生成分析表文件
        self.generate_table_btn = QPushButton(" 生成LR1分析表文件")
        self.generate_table_btn.setFont(QFont("Microsoft YaHei", 11))
        self.generate_table_btn.setMinimumHeight(40)
        self.generate_table_btn.setDisabled(True)
        self.generate_table_btn.clicked.connect(self.start_generate_table)
        self.generate_table_btn.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #4cae4c;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        right_layout.addWidget(self.generate_table_btn)
        
        # 生成项目集文件
        self.generate_items_btn = QPushButton(" 生成LR1项目集文件")
        self.generate_items_btn.setFont(QFont("Microsoft YaHei", 11))
        self.generate_items_btn.setMinimumHeight(40)
        self.generate_items_btn.setDisabled(True)
        self.generate_items_btn.clicked.connect(self.start_generate_items)
        self.generate_items_btn.setStyleSheet("""
            QPushButton {
                background-color: #337ab7;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #286090;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        right_layout.addWidget(self.generate_items_btn)
        
        # 清空日志
        clear_btn = QPushButton(" 清空日志")
        clear_btn.setFont(QFont("Microsoft YaHei", 11))
        clear_btn.setMinimumHeight(40)
        clear_btn.clicked.connect(self.clear_log)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #d9534f;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #c9302c;
            }
        """)
        right_layout.addWidget(clear_btn)
        
        # 帮助（新增错误排查）
        help_btn = QPushButton(" 帮助+错误排查")
        help_btn.setFont(QFont("Microsoft YaHei", 11))
        help_btn.setMinimumHeight(40)
        help_btn.clicked.connect(self.show_help)
        help_btn.setStyleSheet("""
            QPushButton {
                background-color: #777777;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #555555;
            }
        """)
        right_layout.addWidget(help_btn)
        
        right_layout.addStretch(1)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(1, 1)
        
        main_layout.addWidget(splitter)
        
        # 日志区（增强：显示错误分析）
        log_group = QGroupBox(" 执行日志（含错误分析+修改建议）")
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        self.log_text.setFont(QFont("Consolas", 10))
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8f8f8;
                border: 1px solid #dddddd;
                border-radius: 5px;
                padding: 10px;
            }
        """)
        self.log_text.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        log_layout.addWidget(self.log_text)
        main_layout.addWidget(log_group, 1)
        
        # 状态区（更详细）
        self.status_label = QLabel("状态：就绪 | 校验时错误行会自动高亮+定位，日志会给出修改建议")
        self.status_label.setFont(QFont("Microsoft YaHei", 10))
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                color: #333333;
                padding: 8px;
                border-radius: 5px;
                background-color: #e9ecef;
            }
        """)
        main_layout.addWidget(self.status_label)
    
    # ===================== 核心增强功能：错误行高亮+精准定位 =====================
    def highlight_error_line(self, line_num):
        """
        高亮指定行并自动滚动到该行
        :param line_num: 错误行号（从1开始）
        """
        # 清除之前的所有高亮
        self.clear_all_highlights()
        
        # 获取文本光标
        cursor = self.grammar_text.textCursor()
        # 移动到错误行开头
        cursor.movePosition(QTextCursor.Start)
        for _ in range(line_num - 1):
            cursor.movePosition(QTextCursor.Down)
        # 选中整行
        start_pos = cursor.position()
        cursor.movePosition(QTextCursor.EndOfLine, QTextCursor.KeepAnchor)
        end_pos = cursor.position()
        
        # 设置错误行格式（红色背景）
        cursor.setCharFormat(ERROR_LINE_FORMAT)
        self.grammar_text.setTextCursor(cursor)
        
        # 自动滚动到错误行
        self.grammar_text.ensureCursorVisible()
        
        # 日志提示
        error_line_content = self.grammar_text.toPlainText().splitlines()[line_num - 1].strip()
        self.append_log(f" 定位到错误行 {line_num}：{error_line_content}")
    
    def clear_all_highlights(self):
        """清除所有行的高亮，恢复默认格式"""
        cursor = self.grammar_text.textCursor()
        cursor.select(QTextCursor.Document)
        cursor.setCharFormat(NORMAL_LINE_FORMAT)
        self.grammar_text.setTextCursor(cursor)
    
    # 新增：批量高亮LR1冲突的可疑行
    def highlight_suspect_lines(self, line_nums):
        """
        批量高亮LR1冲突的可疑行
        :param line_nums: 可疑行号列表（从1开始）
        """
        self.clear_all_highlights()  # 先清除原有高亮
        for line_num in line_nums:
            # 复用格式错误的高亮逻辑
            self.highlight_error_line(line_num)
        # 更新状态提示
        self.check_status_label.setText(f" 文法格式：校验通过，但存在LR1冲突（已高亮可疑行 {line_nums}）")
        self.check_status_label.setStyleSheet("color: #f0ad4e;")  # 黄色警告
        self.append_log(f" 已高亮LR1冲突的可疑行：{line_nums}")
    
    # ===================== 核心功能实现 =====================
    def reset_grammar(self):
        """恢复测试文法并清除高亮"""
        self.clear_all_highlights()  # 清除高亮
        self.grammar_text.setText(self.test_grammar)
        self.check_status_label.setText(" 文法格式：已恢复测试文法（未校验）| 错误行将高亮红色并自动定位")
        self.check_status_label.setStyleSheet("color: #666666;")
        self.grammar_valid = False
        self.generate_table_btn.setDisabled(True)
        self.generate_items_btn.setDisabled(True)
        self.append_log(" 已恢复你的测试文法规则，清除所有高亮")
    
    def check_grammar_format(self):
        """增强版：校验文法格式+高亮错误行"""
        # 先清除之前的高亮
        self.clear_all_highlights()
        
        grammar_text = self.grammar_text.toPlainText().strip()
        grammar_lines = self.grammar_text.toPlainText().splitlines()  # 原始行列表
        
        if not grammar_text:
            self.check_status_label.setText(" 文法格式：不能为空！| 错误行将高亮红色并自动定位")
            self.check_status_label.setStyleSheet("color: #d9534f;")
            self.grammar_valid = False
            self.generate_table_btn.setDisabled(True)
            self.generate_items_btn.setDisabled(True)
            # 弹窗提示（更详细）
            QMessageBox.warning(
                self, 
                "格式错误", 
                " 文法规则不能为空！\n 请至少填写一条合法的产生式规则（如 S_ → E）"
            )
            self.append_log(" 文法格式错误：输入内容为空")
            return
        
        # 解析文法（逐行检测）
        grammar = []
        error_line = -1
        error_reason = ""
        error_content = ""
        
        for idx, line in enumerate(grammar_lines):
            line_num = idx + 1
            line_content = line.strip()
            
            if not line_content:
                continue  # 跳过空行
            
            # 检测错误1：缺少 → 分隔符
            if "→" not in line_content:
                error_line = line_num
                error_reason = "缺少产生式分隔符 →（必须使用英文符号）"
                error_content = line_content
                break
            
            # 拆分左部和右部
            left, right_part = line_content.split("→", 1)
            left = left.strip()
            right_part = right_part.strip()
            
            # 检测错误2：左部为空
            if not left:
                error_line = line_num
                error_reason = "产生式左部不能为空（必须是非终结符，如 E、T）"
                error_content = line_content
                break
            
            # 检测错误3：右部为空（除非是 none）
            if not right_part and "none" not in right_part:
                error_line = line_num
                error_reason = "产生式右部不能为空（空符号请用 none 表示）"
                error_content = line_content
                break
            
            # 拆分右部符号（验证通过）
            right = [sym.strip() for sym in right_part.split() if sym.strip()]
            grammar.append((left, right))
        
        # 处理错误
        if error_line > 0:
            # 高亮错误行
            self.highlight_error_line(error_line)
            # 更新状态标签
            self.check_status_label.setText(f" 文法格式：第{error_line}行错误 - {error_reason}")
            self.check_status_label.setStyleSheet("color: #d9534f;")
            self.grammar_valid = False
            self.generate_table_btn.setDisabled(True)
            self.generate_items_btn.setDisabled(True)
            # 弹窗提示（精准定位）
            QMessageBox.warning(
                self, 
                f"格式错误 - 第{error_line}行", 
                f""" 第{error_line}行格式错误：
{error_reason}

 错误行内容：
{error_content}

 正确示例：
E → E + T
F → ( E ) none"""
            )
            # 日志记录
            self.append_log(f" 文法格式错误 - 第{error_line}行：{error_reason}")
            self.append_log(f" 错误行内容：{error_content}")
            return
        
        # 格式通过
        self.check_status_label.setText(f" 文法格式：校验通过（共{len(grammar)}条产生式）| 无格式错误")
        self.check_status_label.setStyleSheet("color: #5cb85c;")
        self.grammar_valid = True
        self.generate_table_btn.setDisabled(False)
        self.generate_items_btn.setDisabled(False)
        self.append_log(f" 文法格式校验通过，共解析出 {len(grammar)} 条产生式规则")
        self.append_log(" 所有行格式合法，无高亮错误行")
        self.status_label.setText("状态：文法格式正确 | 可选择生成LR1分析表或项目集文件（会检测LR1冲突）")
        
        self.parsed_grammar = grammar
        self.grammar_lines = grammar_lines  # 保存原始行，用于LR1冲突分析
    
    def start_generate_table(self):
        """生成LR1分析表文件（传入原始行用于冲突分析）"""
        if not self.grammar_valid:
            QMessageBox.warning(self, "操作错误", "请先校验文法格式！")
            return
        
        file_prefix = self.file_prefix_edit.text().strip()
        if not file_prefix:
            QMessageBox.warning(self, "文件名错误", "统一文件名前缀不能为空！")
            return
        
        self.generate_table_btn.setDisabled(True)
        self.status_label.setText(f"状态：正在生成LR1分析表...（统一前缀：{file_prefix}）")
        self.status_label.setStyleSheet("""
            QLabel {
                color: white;
                padding: 8px;
                border-radius: 5px;
                background-color: #5cb85c;
            }
        """)
        
        # 启动线程（传入原始文法行）
        self.generate_table_thread = GenerateTableThread(
            self.parsed_grammar, 
            file_prefix, 
            self.grammar_lines
        )
        self.generate_table_thread.log_signal.connect(self.append_log)
        self.generate_table_thread.finish_signal.connect(self.generate_table_finish)
        # 连接可疑行号信号到高亮方法
        self.generate_table_thread.suspect_lines_signal.connect(self.highlight_suspect_lines)
        self.generate_table_thread.start()
    
    def generate_table_finish(self, success):
        """分析表生成完成回调"""
        self.generate_table_btn.setDisabled(False)
        if success:
            self.status_label.setText(f"状态：LR1分析表文件生成成功  | 统一前缀：{self.file_prefix_edit.text().strip()}")
            self.status_label.setStyleSheet("""
                QLabel {
                    color: white;
                    padding: 8px;
                    border-radius: 5px;
                    background-color: #5cb85c;
                }
            """)
            QMessageBox.information(self, "生成成功", "LR1分析表文件已生成！\n请查看日志获取文件路径。")
        else:
            self.status_label.setText("状态：LR1分析表生成失败  | 非LR1文法（日志有冲突分析+修改建议）")
            self.status_label.setStyleSheet("""
                QLabel {
                    color: white;
                    padding: 8px;
                    border-radius: 8px;
                    background-color: #d9534f;
                }
            """)
            QMessageBox.critical(
                self, 
                "生成失败 - 非LR1文法", 
                """ LR1分析表文件生成失败！
原因：该文法不是合法的LR(1)文法（存在移进-归约/归约-归约冲突）

 请查看「执行日志」：
1. 冲突分析（可疑行号）
2. 具体修改建议
3. 错误排查指南"""
            )
    
    def start_generate_items(self):
        """生成LR1项目集文件（传入原始行用于冲突分析）"""
        if not self.grammar_valid:
            QMessageBox.warning(self, "操作错误", "请先校验文法格式！")
            return
        
        file_prefix = self.file_prefix_edit.text().strip()
        if not file_prefix:
            QMessageBox.warning(self, "文件名错误", "统一文件名前缀不能为空！")
            return
        
        self.generate_items_btn.setDisabled(True)
        self.status_label.setText(f"状态：正在生成LR1项目集...（统一前缀：{file_prefix}）")
        self.status_label.setStyleSheet("""
            QLabel {
                color: white;
                padding: 8px;
                border-radius: 5px;
                background-color: #337ab7;
            }
        """)
        
        # 启动线程（传入原始文法行）
        self.generate_items_thread = GenerateItemsThread(
            self.parsed_grammar, 
            file_prefix, 
            self.grammar_lines
        )
        self.generate_items_thread.log_signal.connect(self.append_log)
        self.generate_items_thread.finish_signal.connect(self.generate_items_finish)
        # 连接可疑行号信号到高亮方法
        self.generate_items_thread.suspect_lines_signal.connect(self.highlight_suspect_lines)
        self.generate_items_thread.start()
    
    def generate_items_finish(self, success):
        """项目集生成完成回调"""
        self.generate_items_btn.setDisabled(False)
        if success:
            self.status_label.setText(f"状态：LR1项目集文件生成成功  | 统一前缀：{self.file_prefix_edit.text().strip()}")
            self.status_label.setStyleSheet("""
                QLabel {
                    color: white;
                    padding: 8px;
                    border-radius: 5px;
                    background-color: #337ab7;
                }
            """)
            QMessageBox.information(self, "生成成功", "LR1项目集规范族文件已生成！\n请查看日志获取文件路径。")
        else:
            self.status_label.setText("状态：LR1项目集生成失败  | 非LR1文法（日志有冲突分析+修改建议）")
            self.status_label.setStyleSheet("""
                QLabel {
                    color: white;
                    padding: 8px;
                    border-radius: 8px;
                    background-color: #d9534f;
                }
            """)
            QMessageBox.critical(
                self, 
                "生成失败 - 非LR1文法", 
                """ LR1项目集文件生成失败！
原因：该文法不是合法的LR(1)文法

 请查看「执行日志」获取：
1. 冲突类型分析
2. 可疑产生式行号
3. 具体修改建议"""
            )
    
    def show_help(self):
        """显示帮助（含错误排查）"""
        self.help_dialog = HelpDialog(self)
        self.help_dialog.show()
    
    def append_log(self, text):
        """追加日志"""
        self.log_text.append(text)
        cursor = self.log_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_text.setTextCursor(cursor)
    
    def clear_log(self):
        """清空日志并恢复状态"""
        self.log_text.clear()
        self.status_label.setText("状态：就绪 | 校验时错误行会自动高亮+定位，日志会给出修改建议")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #333333;
                padding: 8px;
                border-radius: 5px;
                background-color: #e9ecef;
            }
        """)

# ===================== 主函数 =====================
if __name__ == '__main__':
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    
    app = QApplication(sys.argv)
    font = QFont("Microsoft YaHei")
    app.setFont(font)
    
    window = LR1TestFileGenerator()
    window.show()
    
    sys.exit(app.exec_())