# -*- coding: utf-8 -*-
"""
LR(1)语法分析程序 - PyQt5图形界面
"""

import sys
import re
import json
import requests
import threading
from zhipuai import ZhipuAI
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from LR1_analyzer import LR1Analyzer
from extract_word import parseString
from LineNumberTextEdit import LineNumberTextEdit
from semantic_analyzer import SemanticAnalyzer

# ZhipuAI 大模型 API Key（与 test_glm.py 保持一致）
ZHIPU_API_KEY = "1065ce52d2004103a4bbd09519d9ae42.R882zwWFKF8PMOiV"


class LR1AnalyzerWindow(QtWidgets.QWidget):
    """LR(1)语法分析器主窗口"""
    
    def __init__(self):
        super().__init__()
        self.analyzer = LR1Analyzer()
        self.semantic_analyzer = SemanticAnalyzer()
        # 标记 AI 辅助生成文法是否有请求在进行，防止一次点击触发多次调用
        self.ai_grammar_running = False
        # 标记 AI 错误分析是否在进行，避免一次错误触发多次请求
        self.ai_error_running = False
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle('LR(1)语法分析程序')
        # 适当增大窗口宽度，让按键文字能完整显示（高度保持适中避免超出屏幕）
        self.setGeometry(80, 80, 2000, 950)
        
        # 设置全局样式
        self.setStyleSheet("""
            QWidget {
                font-family: "Microsoft YaHei", "SimHei", "Arial", sans-serif;
                font-size: 15px;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 16px;
                border: 2px solid #d0d0d0;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
                background-color: #fafafa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 15px;
                padding: 0 8px;
                background-color: #fafafa;
                color: #2c3e50;
                font-size: 16px;
            }
            QRadioButton {
                font-size: 15px;
                padding: 8px;
                spacing: 10px;
            }
            QRadioButton::indicator {
                width: 20px;
                height: 20px;
            }
            QRadioButton::indicator:checked {
                background-color: #4a90e2;
                border: 3px solid #357abd;
                border-radius: 10px;
            }
            QPushButton {
                font-size: 15px;
                padding: 12px 24px;
                border-radius: 6px;
                font-weight: bold;
                min-height: 25px;
            }
            QTextEdit, QPlainTextEdit {
                border: 1px solid #d0d0d0;
                border-radius: 5px;
                padding: 5px;
                background-color: white;
            }
            QTextEdit:focus, QPlainTextEdit:focus {
                border: 2px solid #4a90e2;
            }
            QLabel {
                color: #333;
            }
        """)
        
        # 主布局
        main_layout = QHBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 左侧面板
        left_panel = self.create_left_panel()
        # 左侧面板略微加宽，避免按钮文字被截断
        left_panel.setMinimumWidth(520)
        main_layout.addWidget(left_panel, 1)
        
        # 右侧面板
        right_panel = self.create_right_panel()
        main_layout.addWidget(right_panel, 2)
        
    def create_left_panel(self):
        """创建左侧面板"""
        panel = QWidget()
        panel.setStyleSheet("""
            QWidget {
                background-color: #f5f7fa;
            }
        """)
        layout = QVBoxLayout(panel)
        layout.setSpacing(18)
        layout.setContentsMargins(18, 18, 18, 18)
        
        # 输入方式选择
        method_group = QGroupBox("输入方式选择")
        method_group.setStyleSheet("""
            QGroupBox {
                font-size: 15px;
                font-weight: bold;
                color: #2c3e50;
                border: 2px solid #4a90e2;
                border-radius: 10px;
                margin-top: 12px;
                padding-top: 18px;
                background-color: white;
            }
            QGroupBox::title {
                color: #4a90e2;
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 18px;
                padding: 0 10px;
                background-color: white;
            }
        """)
        method_layout = QVBoxLayout()
        method_layout.setSpacing(10)
        method_layout.setContentsMargins(15, 20, 15, 15)
        
        self.method_a_radio = QRadioButton("方式a: 直接输入LR(1)分析表")
        self.method_a_radio.setToolTip("从文件加载已构造好的LR(1)分析表（包含grammar和table的元组）")
        self.method_a_radio.setStyleSheet("font-size: 15px; padding: 8px;")
        self.method_b_radio = QRadioButton("方式b: 输入项目集规范族")
        self.method_b_radio.setToolTip("从文件加载项目集规范族，程序会自动生成分析表")
        self.method_b_radio.setStyleSheet("font-size: 15px; padding: 8px;")
        self.method_c_radio = QRadioButton("方式c: 输入文法自动生成（推荐）")
        self.method_c_radio.setToolTip("输入文法产生式，程序自动构造项目集规范族并生成分析表")
        self.method_c_radio.setStyleSheet("font-size: 15px; padding: 8px; font-weight: bold; color: #4a90e2;")
        self.method_d_radio = QRadioButton("方式d: 语义分析（符号表+类型检查）")
        self.method_d_radio.setToolTip("进行语义分析：符号表管理、作用域检查、类型检查")
        self.method_d_radio.setStyleSheet("font-size: 15px; padding: 8px;")
        self.method_e_radio = QRadioButton("方式e: 自动机（NFA/DFA/MFA）")
        self.method_e_radio.setToolTip("正则表达式转自动机：NFA、DFA、最小化DFA（MFA）")
        self.method_e_radio.setStyleSheet("font-size: 15px; padding: 8px;")
        self.method_c_radio.setChecked(True)
        
        # 连接信号，实现联动切换
        self.method_a_radio.toggled.connect(self.on_method_changed)
        self.method_b_radio.toggled.connect(self.on_method_changed)
        self.method_c_radio.toggled.connect(self.on_method_changed)
        self.method_d_radio.toggled.connect(self.on_method_changed)
        self.method_e_radio.toggled.connect(self.on_method_changed)
        
        method_layout.addWidget(self.method_a_radio)
        method_layout.addWidget(self.method_b_radio)
        method_layout.addWidget(self.method_c_radio)
        method_layout.addWidget(self.method_d_radio)
        method_layout.addWidget(self.method_e_radio)
        method_group.setLayout(method_layout)
        layout.addWidget(method_group)
        
        # 方式a: 分析表输入区域（默认隐藏）
        self.table_input_group = QGroupBox("分析表输入（方式a）")
        self.table_input_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #95a5a6;
                background-color: white;
            }
        """)
        table_input_layout = QVBoxLayout()
        table_input_layout.setSpacing(12)
        table_input_layout.setContentsMargins(15, 20, 15, 15)
        table_input_label = QLabel("方式a：从文件加载已构造好的LR(1)分析表\n\n文件格式：.pkl文件，包含(grammar, table)元组\n\n推荐文件：data/test_method_a_table.pkl 或 data/all_sheetLR14.pkl")
        table_input_label.setWordWrap(True)
        table_input_label.setStyleSheet("""
            QLabel {
                color: #34495e;
                font-size: 15px;
                padding: 15px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #f8f9fa, stop:1 #e9ecef);
                border: 1px solid #dee2e6;
                border-radius: 6px;
                line-height: 1.6;
            }
        """)
        table_input_layout.addWidget(table_input_label)
        
        btn_layout_a = QHBoxLayout()
        btn_layout_a.setSpacing(10)
        btn_load_table = QPushButton("加载分析表文件")
        btn_load_table.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #4a90e2, stop:1 #357abd);
                color: white;
                padding: 12px 24px;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #5ba0f2, stop:1 #4080cd);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #357abd, stop:1 #2a5a8d);
            }
        """)
        btn_load_table.clicked.connect(self.load_table_file)
        btn_layout_a.addWidget(btn_load_table)
        btn_layout_a.addStretch()
        table_input_layout.addLayout(btn_layout_a)
        
        self.table_input_group.setLayout(table_input_layout)
        self.table_input_group.setVisible(False)
        layout.addWidget(self.table_input_group)
        
        # 方式b: 项目集规范族输入区域（默认隐藏）
        self.items_input_group = QGroupBox("项目集规范族输入（方式b）")
        self.items_input_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #16a085;
                background-color: white;
            }
            QGroupBox::title {
                color: #16a085;
            }
        """)
        items_input_layout = QVBoxLayout()
        items_input_layout.setSpacing(12)
        items_input_layout.setContentsMargins(15, 20, 15, 15)
        items_input_label = QLabel("方式b：从文件加载项目集规范族，程序会自动生成分析表\n\n文件格式：.pkl文件，包含项目集规范族列表\n\n推荐文件：data/test_method_b_items.pkl 或 data/all_LR1_items4.pkl")
        items_input_label.setWordWrap(True)
        items_input_label.setStyleSheet("""
            QLabel {
                color: #34495e;
                font-size: 15px;
                padding: 15px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #e8f8f5, stop:1 #d5f4e6);
                border: 1px solid #16a085;
                border-radius: 6px;
                line-height: 1.6;
            }
        """)
        items_input_layout.addWidget(items_input_label)
        
        btn_layout_b = QHBoxLayout()
        btn_layout_b.setSpacing(10)
        btn_load_items = QPushButton("加载项目集文件")
        btn_load_items.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #16a085, stop:1 #138d75);
                color: white;
                padding: 12px 24px;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #1abc9c, stop:1 #16a085);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #138d75, stop:1 #0e6655);
            }
        """)
        btn_load_items.clicked.connect(self.load_items_file)
        btn_layout_b.addWidget(btn_load_items)
        btn_layout_b.addStretch()
        items_input_layout.addLayout(btn_layout_b)
        
        self.items_input_group.setLayout(items_input_layout)
        self.items_input_group.setVisible(False)
        layout.addWidget(self.items_input_group)
        
        # 方式c: 文法输入区域（默认显示）
        self.grammar_group = QGroupBox("文法输入（方式c）")
        self.grammar_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #27ae60;
                background-color: white;
            }
            QGroupBox::title {
                color: #27ae60;
            }
        """)
        grammar_layout = QVBoxLayout()
        grammar_layout.setSpacing(12)
        grammar_layout.setContentsMargins(15, 20, 15, 15)
        
        self.grammar_text = LineNumberTextEdit()
        self.grammar_text.setPlaceholderText(
            "请输入文法，格式如下：\n"
            "('S_', ['E']),\n"
            "('E', ['E', '+', 'T']),\n"
            "('E', ['T']),\n"
            "('T', ['T', '*', 'F']),\n"
            "('T', ['F']),\n"
            "('F', ['(', 'E', ')']),\n"
            "('F', ['id']),"
        )
        self.grammar_text.setStyleSheet("""
            QTextEdit {
                font-family: "Consolas", "Courier New", monospace;
                font-size: 16px;
                border: 2px solid #d0d0d0;
                border-radius: 6px;
                padding: 8px;
                background-color: #fafafa;
            }
            QTextEdit:focus {
                border: 2px solid #27ae60;
                background-color: white;
            }
        """)
        grammar_layout.addWidget(self.grammar_text)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        btn_generate = QPushButton("生成分析表")
        btn_generate.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #27ae60, stop:1 #229954);
                color: white;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #2ecc71, stop:1 #27ae60);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #229954, stop:1 #1e8449);
            }
        """)
        btn_generate.clicked.connect(self.generate_table)
        btn_load = QPushButton("加载示例")
        btn_load.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        btn_load.clicked.connect(self.load_example_grammar)
        btn_load_file = QPushButton("从文件加载")
        btn_load_file.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        btn_load_file.clicked.connect(self.load_from_file)
        btn_save = QPushButton("保存到文件")
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        btn_save.clicked.connect(self.save_to_file)
        
        btn_layout.addWidget(btn_generate)
        btn_layout.addWidget(btn_load)
        btn_layout.addWidget(btn_load_file)
        btn_layout.addWidget(btn_save)
        
        btn_layout.addStretch()
        grammar_layout.addLayout(btn_layout)
        
        self.grammar_group.setLayout(grammar_layout)
        layout.addWidget(self.grammar_group)
        
        # 方式d: 语义分析输入区域（默认隐藏）
        self.semantic_group = QGroupBox("语义分析（方式d）")
        semantic_layout = QVBoxLayout()
        
        semantic_label = QLabel("方式d：语义分析（符号表管理、作用域检查、类型检查）\n\n输入源代码，程序将进行语义分析，检查：\n• 变量未定义就使用\n• 变量重复定义\n• 类型不匹配（如int+字符串）")
        semantic_label.setWordWrap(True)
        semantic_label.setStyleSheet("color: #333; font-size: 15px; padding: 15px; background-color: #f5f5f5; border-radius: 5px;")
        semantic_layout.addWidget(semantic_label)
        
        self.semantic_text = LineNumberTextEdit()
        self.semantic_text.setPlaceholderText("请输入源代码，例如：\nint a, b;\na = 10;\nb = a + 5;\nint c = \"abc\";  // 类型错误\nx = 10;  // 未定义错误")
        semantic_layout.addWidget(self.semantic_text)
        
        btn_semantic = QPushButton("开始语义分析")
        btn_semantic.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
        """)
        btn_semantic.clicked.connect(self.execute_semantic_analysis)
        semantic_layout.addWidget(btn_semantic)
        
        self.semantic_group.setLayout(semantic_layout)
        self.semantic_group.setVisible(False)
        layout.addWidget(self.semantic_group)
        
        # 方式e: 自动机输入区域（默认隐藏）
        self.automata_group = QGroupBox("自动机（NFA/DFA/MFA）（方式e）")
        self.automata_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #3498db;
                background-color: white;
            }
            QGroupBox::title {
                color: #3498db;
            }
        """)
        automata_layout = QVBoxLayout()
        automata_layout.setSpacing(12)
        automata_layout.setContentsMargins(15, 20, 15, 15)
        
        automata_label = QLabel("方式e：正则表达式转自动机\n\n输入正则表达式，程序将生成：\n• NFA（非确定有限自动机）\n• DFA（确定有限自动机）\n• MFA（最小化DFA）\n\n支持操作符：|（或）、*（闭包）、()（分组）\n示例：a*b+|(a|b)*abb")
        automata_label.setWordWrap(True)
        automata_label.setStyleSheet("""
            QLabel {
                color: #34495e;
                font-size: 15px;
                padding: 15px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #ebf5fb, stop:1 #d6eaf8);
                border: 1px solid #3498db;
                border-radius: 6px;
                line-height: 1.6;
            }
        """)
        automata_layout.addWidget(automata_label)
        
        self.automata_text = LineNumberTextEdit()
        self.automata_text.setPlaceholderText("请输入正则表达式，例如：\na*b+\n或\n(a|b)*abb")
        self.automata_text.setMaximumHeight(80)
        self.automata_text.setStyleSheet("""
            QTextEdit {
                font-family: "Consolas", "Courier New", monospace;
                font-size: 16px;
                border: 2px solid #d0d0d0;
                border-radius: 6px;
                padding: 8px;
                background-color: #fafafa;
            }
            QTextEdit:focus {
                border: 2px solid #3498db;
                background-color: white;
            }
        """)
        automata_layout.addWidget(self.automata_text)
        
        btn_layout_automata = QHBoxLayout()
        btn_layout_automata.setSpacing(8)
        btn_generate_automata = QPushButton("生成自动机")
        btn_generate_automata.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #3498db, stop:1 #2980b9);
                color: white;
                padding: 12px 24px;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #5dade2, stop:1 #3498db);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #2980b9, stop:1 #1f618d);
            }
        """)
        btn_generate_automata.clicked.connect(self.execute_automata)
        btn_layout_automata.addWidget(btn_generate_automata)
        
        # 添加查看按钮
        btn_view_nfa = QPushButton("查看NFA")
        btn_view_nfa.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c;
                color: white;
                padding: 8px 15px;
                border-radius: 5px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #4cae4c;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        btn_view_nfa.setEnabled(False)
        btn_view_nfa.clicked.connect(lambda checked, dt="nfa": self.view_automata_diagram(dt))
        self.btn_view_nfa = btn_view_nfa
        
        btn_view_dfa = QPushButton("查看DFA")
        btn_view_dfa.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c;
                color: white;
                padding: 8px 15px;
                border-radius: 5px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #4cae4c;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        btn_view_dfa.setEnabled(False)
        btn_view_dfa.clicked.connect(lambda checked, dt="dfa": self.view_automata_diagram(dt))
        self.btn_view_dfa = btn_view_dfa
        
        btn_view_mfa = QPushButton("查看MFA")
        btn_view_mfa.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c;
                color: white;
                padding: 8px 15px;
                border-radius: 5px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #4cae4c;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        btn_view_mfa.setEnabled(False)
        btn_view_mfa.clicked.connect(lambda checked, dt="mfa": self.view_automata_diagram(dt))
        self.btn_view_mfa = btn_view_mfa
        
        btn_layout_automata.addWidget(btn_view_nfa)
        btn_layout_automata.addWidget(btn_view_dfa)
        btn_layout_automata.addWidget(btn_view_mfa)
        btn_layout_automata.addStretch()
        automata_layout.addLayout(btn_layout_automata)
        
        self.automata_group.setLayout(automata_layout)
        self.automata_group.setVisible(False)
        layout.addWidget(self.automata_group)
        
        # LR(1)文法判断
        check_group = QGroupBox("LR(1)文法判断")
        check_layout = QVBoxLayout()
        
        self.lr1_status_label = QLabel("未检测")
        self.lr1_status_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        check_layout.addWidget(self.lr1_status_label)
        
        self.conflicts_text = QTextEdit()
        self.conflicts_text.setMaximumHeight(100)
        self.conflicts_text.setReadOnly(True)
        check_layout.addWidget(self.conflicts_text)
        
        check_group.setLayout(check_layout)
        layout.addWidget(check_group)
        
        # 输入串区域
        input_group = QGroupBox("输入串")
        input_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #9b59b6;
                background-color: white;
            }
            QGroupBox::title {
                color: #9b59b6;
            }
        """)
        input_layout = QVBoxLayout()
        input_layout.setSpacing(10)
        input_layout.setContentsMargins(15, 20, 15, 15)
        
        format_hint_label = QLabel("提示：输入串格式：符号之间用空格分隔，例如：id + id * id\n支持多行输入，每行一个符号")
        format_hint_label.setWordWrap(True)
        format_hint_label.setStyleSheet("""
            QLabel {
                color: #555;
                font-size: 16px;
                padding: 10px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #f8f9fa, stop:1 #e9ecef);
                border: 1px solid #dee2e6;
                border-radius: 5px;
            }
        """)
        input_layout.addWidget(format_hint_label)
        
        # 使用带行号的文本编辑器，支持多行输入和错误高亮
        self.input_text = LineNumberTextEdit()
        self.input_text.setPlaceholderText("请输入待分析的符号串，例如: id + id * id\n（支持多行输入，每行一个符号）")
        self.input_text.setMaximumHeight(100)
        self.input_text.setStyleSheet("""
            QTextEdit {
                font-family: "Consolas", "Courier New", monospace;
                font-size: 16px;
                border: 2px solid #d0d0d0;
                border-radius: 6px;
                padding: 8px;
                background-color: #fafafa;
            }
            QTextEdit:focus {
                border: 2px solid #9b59b6;
                background-color: white;
            }
        """)
        input_layout.addWidget(self.input_text)
        
        btn_layout_input = QHBoxLayout()
        btn_layout_input.setSpacing(8)
        btn_format = QPushButton("自动格式化")
        btn_format.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                padding: 8px 16px;
                border-radius: 5px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
        """)
        btn_format.clicked.connect(self.preprocess_input)
        btn_layout_input.addWidget(btn_format)
        btn_layout_input.addStretch()
        
        btn_analyze = QPushButton("开始分析")
        btn_analyze.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #9b59b6, stop:1 #8e44ad);
                color: white;
                padding: 12px 30px;
                border-radius: 6px;
                font-size: 16px;
                font-weight: bold;
                min-width: 120px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #a569bd, stop:1 #9b59b6);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #8e44ad, stop:1 #7d3c98);
            }
        """)
        btn_analyze.clicked.connect(self.analyze_string)
        input_layout.addLayout(btn_layout_input)
        input_layout.addWidget(btn_analyze)
        
        input_group.setLayout(input_layout)
        layout.addWidget(input_group)
        
        layout.addStretch()
        
        return panel
    
    def on_method_changed(self):
        """输入方式切换时的联动处理"""
        # 隐藏所有输入区域
        self.grammar_group.setVisible(False)
        self.table_input_group.setVisible(False)
        self.items_input_group.setVisible(False)
        self.semantic_group.setVisible(False)
        self.automata_group.setVisible(False)
        
        # 根据选择的方式显示对应的输入区域和右侧标签页
        if self.method_a_radio.isChecked():
            self.table_input_group.setVisible(True)
            self.show_lr1_tabs()
        elif self.method_b_radio.isChecked():
            self.items_input_group.setVisible(True)
            self.show_lr1_tabs()
        elif self.method_c_radio.isChecked():
            self.grammar_group.setVisible(True)
            self.show_lr1_tabs()
        elif self.method_d_radio.isChecked():
            self.semantic_group.setVisible(True)
            self.show_lr1_tabs()
        elif self.method_e_radio.isChecked():
            self.automata_group.setVisible(True)
            self.show_automata_tabs()
        
        # 切换输入方式时，重置LR(1)判定显示，避免展示上一次的结果造成误解
        if not self.analyzer.analysis_table:
            self.lr1_status_label.setText("未检测")
            self.conflicts_text.setText("")
    
    def show_lr1_tabs(self):
        """显示LR(1)相关的标签页"""
        if not hasattr(self, 'right_tabs'):
            return
        # 显示LR(1)标签页，隐藏自动机标签页
        for i in range(self.right_tabs.count()):
            tab_text = self.right_tabs.tabText(i)
            if tab_text == "自动机信息":
                self.right_tabs.setTabVisible(i, False)
            elif tab_text in ["项目集规范族", "分析表", "分析过程"]:
                self.right_tabs.setTabVisible(i, True)
        # 切换到第一个可见的标签页
        for i in range(self.right_tabs.count()):
            if self.right_tabs.isTabVisible(i):
                self.right_tabs.setCurrentIndex(i)
                break
    
    def show_automata_tabs(self):
        """显示自动机相关的标签页"""
        if not hasattr(self, 'right_tabs'):
            return
        # 显示自动机标签页，隐藏LR(1)标签页
        for i in range(self.right_tabs.count()):
            tab_text = self.right_tabs.tabText(i)
            if tab_text == "自动机信息":
                self.right_tabs.setTabVisible(i, True)
                self.right_tabs.setCurrentIndex(i)
            elif tab_text in ["项目集规范族", "分析表", "分析过程"]:
                self.right_tabs.setTabVisible(i, False)
    
    def load_table_file(self):
        """方式a：加载分析表文件"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "选择分析表文件", "data", "Pickle文件 (*.pkl);;所有文件 (*.*)"
        )
        if filename:
            try:
                import pickle
                data = pickle.load(open(filename, 'rb'))
                
                # 检测文件格式
                if isinstance(data, list):
                    QMessageBox.warning(
                        self, "格式错误",
                        "该文件是项目集文件（只包含items），\n"
                        "请使用'方式b'加载，或选择分析表文件（包含grammar和table）。"
                    )
                    return
                elif not (isinstance(data, tuple) and len(data) == 2):
                    QMessageBox.warning(
                        self, "格式错误",
                        "分析表文件应为元组格式 (grammar, table)。\n"
                        "请确保文件包含文法和分析表的元组。"
                    )
                    return
                
                grammar, table = data
                self.analyzer.set_grammar(grammar)
                self.analyzer.set_analysis_table(table)
                # 同步更新文法输入框
                self.update_grammar_display(grammar)
                # 从文法生成项目集规范族（如果文法存在）
                if grammar:
                    try:
                        from LR1 import createItems
                        self.analyzer.items = createItems(grammar)
                    except Exception as e:
                        print(f"生成项目集规范族失败: {e}")
                        self.analyzer.items = []
                self.update_items_display()
                self.update_table_display()
                self.update_lr1_status()
                QMessageBox.information(self, "成功", "分析表加载成功！")
            except Exception as e:
                QMessageBox.critical(
                    self, "错误",
                    f"加载失败：{str(e)}\n\n"
                    "提示：\n"
                    "- 方式a需要分析表文件（.pkl格式，包含(grammar, table)元组）\n"
                    "- 如果文件是项目集格式，请使用方式b加载"
                )
    
    def load_items_file(self):
        """方式b：加载项目集文件"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "选择项目集文件", "data", "Pickle文件 (*.pkl);;所有文件 (*.*)"
        )
        if filename:
            try:
                import pickle
                data = pickle.load(open(filename, 'rb'))
                
                # 检测文件格式
                if isinstance(data, tuple) and len(data) == 2:
                    QMessageBox.warning(
                        self, "格式错误", 
                        "该文件是分析表文件（包含grammar和table），\n"
                        "请使用'方式a'加载，或选择项目集文件（只包含items）。"
                    )
                    return
                elif not isinstance(data, list):
                    QMessageBox.warning(
                        self, "格式错误",
                        "项目集文件应为列表格式。\n"
                        "请确保文件包含项目集规范族列表。"
                    )
                    return
                
                items = data
                # 如果已有文法，使用现有文法；否则使用空文法
                self.analyzer.set_grammar(self.analyzer.grammar if self.analyzer.grammar else [])
                self.analyzer.set_items_and_generate_table(items)
                # 如果有文法，同步更新文法输入框
                if self.analyzer.grammar:
                    self.update_grammar_display(self.analyzer.grammar)
                self.update_items_display()
                self.update_table_display()
                self.update_lr1_status()
                QMessageBox.information(self, "成功", "项目集加载成功！")
            except Exception as e:
                QMessageBox.critical(
                    self, "错误", 
                    f"加载失败：{str(e)}\n\n"
                    "提示：\n"
                    "- 方式b需要项目集文件（.pkl格式，包含项目集列表）\n"
                    "- 如果文件是分析表格式，请使用方式a加载"
                )
    
    def preprocess_input(self):
        """自动预处理输入串：检测并修复格式问题"""
        input_str = self.input_text.toPlainText().strip()
        if not input_str:
            QMessageBox.information(self, "提示", "请输入待分析的符号串")
            return
        
        # 常见的运算符和分隔符
        operators = ['+', '-', '*', '/', '%', '(', ')', '=', '<', '>', '!', '&', '|']
        
        # 处理每一行
        lines = input_str.split('\n')
        processed_lines = []
        changes_made = False
        
        for line in lines:
            original_line = line.strip()
            if not original_line:
                processed_lines.append('')
                continue
            
            # 检测未用空格分隔的符号（如 id+id 应该变成 id + id）
            processed_line = original_line
            for op in operators:
                # 在运算符前后添加空格（如果还没有）
                pattern = f'([^\\s]){re.escape(op)}([^\\s])'
                if re.search(pattern, processed_line):
                    processed_line = re.sub(pattern, f'\\1 {op} \\2', processed_line)
                    changes_made = True
                # 处理运算符前没有空格的情况
                pattern2 = f'([^\\s]){re.escape(op)}'
                if re.search(pattern2, processed_line):
                    processed_line = re.sub(pattern2, f'\\1 {op}', processed_line)
                    changes_made = True
                # 处理运算符后没有空格的情况
                pattern3 = f'{re.escape(op)}([^\\s])'
                if re.search(pattern3, processed_line):
                    processed_line = re.sub(pattern3, f'{op} \\1', processed_line)
                    changes_made = True
            
            # 清理多余的空格
            processed_line = ' '.join(processed_line.split())
            processed_lines.append(processed_line)
        
        if changes_made:
            processed_text = '\n'.join(processed_lines)
            reply = QMessageBox.question(
                self, "确认格式化",
                f"检测到输入串格式问题，是否自动修复？\n\n修复前：{input_str[:50]}...\n修复后：{processed_text[:50]}...",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.input_text.setText(processed_text)
                QMessageBox.information(self, "成功", "输入串格式已自动修复")
        else:
            QMessageBox.information(self, "提示", "输入串格式正确，无需修复")
    
    def create_right_panel(self):
        """创建右侧面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(0)
        
        # 创建标签页
        self.right_tabs = QTabWidget()
        self.right_tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #d0d0d0;
                border-radius: 5px;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #f0f0f0;
                color: #333;
                padding: 10px 20px;
                margin-right: 2px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }
            QTabBar::tab:selected {
                background-color: white;
                color: #4a90e2;
                font-weight: bold;
                border-bottom: 2px solid #4a90e2;
            }
            QTabBar::tab:hover {
                background-color: #e8e8e8;
            }
        """)
        
        # 标签页1: 项目集规范族
        items_tab = QWidget()
        items_layout = QVBoxLayout(items_tab)
        items_layout.setContentsMargins(10, 10, 10, 10)
        items_layout.setSpacing(0)
        self.items_text = LineNumberTextEdit()
        self.items_text.setReadOnly(True)
        self.items_text.setFont(QFont("Courier", 14))
        items_layout.addWidget(self.items_text)
        self.right_tabs.addTab(items_tab, "项目集规范族")
        
        # 标签页2: 分析表
        table_tab = QWidget()
        table_layout = QVBoxLayout(table_tab)
        table_layout.setContentsMargins(10, 10, 10, 10)
        table_layout.setSpacing(0)
        self.table_widget = QTableWidget()
        self.table_widget.setAlternatingRowColors(True)
        # 隐藏垂直表头（行号）
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.setStyleSheet("""
            QTableWidget {
                border: 1px solid #d0d0d0;
                border-radius: 5px;
                background-color: white;
                font-size: 15px;
            }
            QTableWidget::item {
                padding: 8px;
                font-size: 15px;
            }
            QTableWidget::item:selected {
                background-color: #b3d9ff;
            }
            QHeaderView::section {
                background-color: #4a90e2;
                color: white;
                padding: 10px;
                border: none;
                font-weight: bold;
                font-size: 16px;
            }
        """)
        table_layout.addWidget(self.table_widget)
        self.right_tabs.addTab(table_tab, "分析表")
        
        # 标签页3: 分析过程
        process_tab = QWidget()
        process_layout = QVBoxLayout(process_tab)
        process_layout.setSpacing(10)
        process_layout.setContentsMargins(10, 10, 10, 10)
        
        # 错误提示区域（在表格上方）
        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("""
            QLabel {
                background-color: #fff3cd;
                border: 2px solid #ffc107;
                border-radius: 5px;
                padding: 15px;
                color: #856404;
                font-size: 16px;
                font-weight: bold;
                min-height: 70px;
            }
        """)
        self.error_label.setVisible(False)
        process_layout.addWidget(self.error_label)
        
        # 成功提示区域
        self.success_label = QLabel()
        self.success_label.setWordWrap(True)
        self.success_label.setStyleSheet("""
            QLabel {
                background-color: #d4edda;
                border: 2px solid #28a745;
                border-radius: 5px;
                padding: 15px;
                color: #155724;
                font-size: 16px;
                font-weight: bold;
                min-height: 50px;
            }
        """)
        self.success_label.setVisible(False)
        process_layout.addWidget(self.success_label)
        
        # 使用表格显示分析过程，更美观
        self.process_table = QTableWidget()
        self.process_table.setColumnCount(4)
        self.process_table.setHorizontalHeaderLabels(['步骤', '分析栈（状态-符号）', '输入串', '动作'])
        self.process_table.setAlternatingRowColors(True)
        self.process_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.process_table.setEditTriggers(QTableWidget.NoEditTriggers)  # 只读
        self.process_table.verticalHeader().setVisible(False)  # 隐藏行号
        self.process_table.horizontalHeader().setStretchLastSection(True)  # 最后一列自动拉伸
        self.process_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #d0d0d0;
                background-color: white;
                border: 1px solid #d0d0d0;
                border-radius: 5px;
                font-size: 15px;
            }
            QTableWidget::item {
                padding: 10px;
                font-size: 15px;
            }
            QTableWidget::item:selected {
                background-color: #b3d9ff;
            }
            QHeaderView::section {
                background-color: #4a90e2;
                color: white;
                padding: 12px;
                border: none;
                font-weight: bold;
                font-size: 16px;
            }
        """)
        process_layout.addWidget(self.process_table)
        self.right_tabs.addTab(process_tab, "分析过程")
        
        # 标签页4: 自动机信息（方式e使用）
        automata_tab = QWidget()
        automata_tab_layout = QVBoxLayout(automata_tab)
        automata_tab_layout.setContentsMargins(10, 10, 10, 10)
        automata_tab_layout.setSpacing(10)
        
        # 自动机信息显示区域
        self.automata_info_text = QTextEdit()
        self.automata_info_text.setReadOnly(True)
        self.automata_info_text.setFont(QFont("Courier", 14))
        self.automata_info_text.setPlaceholderText("自动机信息将显示在这里...\n\n请先输入正则表达式并点击'生成自动机'按钮。")
        automata_tab_layout.addWidget(self.automata_info_text)
        
        # 自动机图表显示区域
        automata_image_label = QLabel("自动机可视化图表：")
        automata_image_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #333;")
        automata_tab_layout.addWidget(automata_image_label)
        
        # 使用QGraphicsView显示图片（参考AutoMata_Ui.py优化）
        self.automata_graphics_view = QGraphicsView()
        self.automata_graphics_view.setMinimumHeight(400)
        self.automata_graphics_view.setStyleSheet("""
            QGraphicsView {
                border: 1px solid #d0d0d0;
                border-radius: 5px;
                background-color: #f9f9f9;
            }
        """)
        # 启用抗锯齿和优化渲染
        self.automata_graphics_view.setRenderHint(QPainter.Antialiasing)
        self.automata_graphics_view.setRenderHint(QPainter.SmoothPixmapTransform)
        self.automata_graphics_view.setDragMode(QGraphicsView.ScrollHandDrag)  # 允许拖拽查看
        automata_tab_layout.addWidget(self.automata_graphics_view)
        
        self.right_tabs.addTab(automata_tab, "自动机信息")
        
        layout.addWidget(self.right_tabs)
        
        return panel
    
    def generate_table(self):
        """生成分析表"""
        try:
            # 获取选择的输入方式
            if self.method_c_radio.isChecked():
                # 方式c: 从文法生成
                grammar_text = self.grammar_text.toPlainText().strip()
                if not grammar_text:
                    QMessageBox.warning(self, "警告", "请输入文法！")
                    return
                
                # 解析文法
                try:
                    grammar = self.parse_grammar(grammar_text)
                    if not grammar:
                        QMessageBox.warning(self, "警告", "文法格式错误！请检查输入格式。")
                        # 高亮显示错误行
                        self.highlight_grammar_errors(grammar_text)
                        return
                    
                    # 清除之前的错误标记
                    self.grammar_text.clear_errors()
                    
                    # 验证文法并标记错误行
                    error_lines = self.validate_grammar(grammar_text)
                    if error_lines:
                        for line_num in error_lines:
                            self.grammar_text.set_error_line(line_num)
                        QMessageBox.warning(self, "警告", f"文法格式有误，已标记 {len(error_lines)} 行错误！")
                        return
                    
                    self.analyzer.set_grammar(grammar)
                    self.analyzer.generate_from_grammar()
                    
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"生成分析表失败：{str(e)}")
                    return
            
            elif self.method_b_radio.isChecked():
                # 方式b: 从文件加载项目集
                filename, _ = QFileDialog.getOpenFileName(
                    self, "选择项目集文件", "data", "Pickle文件 (*.pkl);;所有文件 (*.*)"
                )
                if filename:
                    try:
                        import pickle
                        data = pickle.load(open(filename, 'rb'))
                        
                        # 检测文件格式
                        if isinstance(data, tuple) and len(data) == 2:
                            # 如果加载的是分析表文件，提示用户
                            QMessageBox.warning(
                                self, "格式错误", 
                                "该文件是分析表文件（包含grammar和table），\n"
                                "请使用'方式a'加载，或选择项目集文件（只包含items）。"
                            )
                            return
                        elif not isinstance(data, list):
                            QMessageBox.warning(
                                self, "格式错误",
                                "项目集文件应为列表格式。\n"
                                "请确保文件包含项目集规范族列表。"
                            )
                            return
                        
                        items = data
                        # 如果已有文法，使用现有文法；否则尝试从项目集推断或使用空文法
                        if not self.analyzer.grammar:
                            # 如果项目集不为空，可以尝试从第一个项目集提取文法
                            # 但为了安全，这里先使用空文法，用户可以在方式c中输入文法
                            pass
                        self.analyzer.set_grammar(self.analyzer.grammar if self.analyzer.grammar else [])
                        self.analyzer.set_items_and_generate_table(items)
                        # 如果有文法，同步更新文法输入框
                        if self.analyzer.grammar:
                            self.update_grammar_display(self.analyzer.grammar)
                        self.update_items_display()
                        self.update_table_display()
                        self.update_lr1_status()
                        QMessageBox.information(self, "成功", "项目集加载成功！")
                    except Exception as e:
                        QMessageBox.critical(
                            self, "错误", 
                            f"加载失败：{str(e)}\n\n"
                            "提示：\n"
                            "- 方式b需要项目集文件（.pkl格式，包含项目集列表）\n"
                            "- 如果文件是分析表格式，请使用方式a加载"
                        )
                return
            
            elif self.method_a_radio.isChecked():
                # 方式a: 从文件加载分析表
                filename, _ = QFileDialog.getOpenFileName(
                    self, "选择分析表文件", "data", "Pickle文件 (*.pkl);;所有文件 (*.*)"
                )
                if filename:
                    try:
                        import pickle
                        data = pickle.load(open(filename, 'rb'))
                        
                        # 检测文件格式
                        if isinstance(data, list):
                            # 如果加载的是项目集文件，提示用户
                            QMessageBox.warning(
                                self, "格式错误",
                                "该文件是项目集文件（只包含items），\n"
                                "请使用'方式b'加载，或选择分析表文件（包含grammar和table）。"
                            )
                            return
                        elif not (isinstance(data, tuple) and len(data) == 2):
                            QMessageBox.warning(
                                self, "格式错误",
                                "分析表文件应为元组格式 (grammar, table)。\n"
                                "请确保文件包含文法和分析表的元组。"
                            )
                            return
                        
                        grammar, table = data
                        self.analyzer.set_grammar(grammar)
                        self.analyzer.set_analysis_table(table)
                        # 同步更新文法输入框
                        self.update_grammar_display(grammar)
                        # 从文法生成项目集规范族（如果文法存在）
                        if grammar:
                            try:
                                from LR1 import createItems
                                self.analyzer.items = createItems(grammar)
                            except Exception as e:
                                print(f"生成项目集规范族失败: {e}")
                                self.analyzer.items = []
                        self.update_items_display()
                        self.update_table_display()
                        self.update_lr1_status()
                        QMessageBox.information(self, "成功", "分析表加载成功！")
                    except Exception as e:
                        QMessageBox.critical(
                            self, "错误",
                            f"加载失败：{str(e)}\n\n"
                            "提示：\n"
                            "- 方式a需要分析表文件（.pkl格式，包含(grammar, table)元组）\n"
                            "- 如果文件是项目集格式，请使用方式b加载"
                        )
                return
            
            # 更新界面
            self.update_items_display()
            self.update_table_display()
            self.update_lr1_status()
            
            QMessageBox.information(self, "成功", "分析表生成成功！")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成失败：{str(e)}")
    
    def update_grammar_display(self, grammar):
        """更新文法输入框显示"""
        if not grammar:
            self.grammar_text.setText("")
            return
        
        # 将文法格式化为文本
        lines = []
        for left, right in grammar:
            right_str = ', '.join([f"'{r}'" if isinstance(r, str) else str(r) for r in right])
            lines.append(f"('{left}', [{right_str}]),")
        
        grammar_text = '\n'.join(lines)
        self.grammar_text.setText(grammar_text)
        # 清除之前的错误标记
        self.grammar_text.clear_errors()
    
    def update_items_display(self):
        """更新项目集规范族显示"""
        if not self.analyzer.items:
            self.items_text.setText("项目集规范族为空")
            return
        
        text = "LR(1)项目集规范族\n"
        text += "="*80 + "\n\n"
        
        for i, item_set in enumerate(self.analyzer.items):
            text += f"项目集 I{i}:\n"
            for left, right, lookahead in item_set:
                right_str = ' '.join(right)
                text += f"  {left} -> {right_str}, {lookahead}\n"
            text += "\n"
        
        self.items_text.setText(text)
    
    def update_table_display(self):
        """更新分析表显示"""
        if not self.analyzer.analysis_table:
            self.table_widget.setRowCount(0)
            self.table_widget.setColumnCount(0)
            return
        
        # 收集所有状态和符号
        states = set()
        symbols = set()
        for key in self.analyzer.analysis_table.keys():
            state, symbol = key.split('->')
            states.add(state)
            symbols.add(symbol)
        
        states = sorted(states, key=lambda x: int(x) if x.isdigit() else 999)
        symbols = sorted(symbols)
        
        # 设置表格
        self.table_widget.setRowCount(len(states))
        self.table_widget.setColumnCount(len(symbols) + 1)
        
        # 设置表头
        headers = ['状态'] + symbols
        self.table_widget.setHorizontalHeaderLabels(headers)
        
        # 填充数据
        for i, state in enumerate(states):
            # 状态列
            self.table_widget.setItem(i, 0, QTableWidgetItem(state))
            # 符号列
            for j, symbol in enumerate(symbols):
                key = f"{state}->{symbol}"
                if key in self.analyzer.analysis_table:
                    value = self.analyzer.analysis_table[key]
                    item = QTableWidgetItem(value)
                    # 根据动作类型设置颜色
                    if value == 'acc':
                        item.setBackground(QColor(144, 238, 144))  # 浅绿色
                    elif value.startswith('s'):
                        item.setBackground(QColor(173, 216, 230))  # 浅蓝色
                    elif value.startswith('r'):
                        item.setBackground(QColor(255, 228, 181))  # 浅橙色
                    self.table_widget.setItem(i, j + 1, item)
        
        # 调整列宽
        self.table_widget.resizeColumnsToContents()
    
    def update_lr1_status(self):
        """更新LR(1)文法判断状态"""
        if self.analyzer.is_lr1:
            self.lr1_status_label.setText("是LR(1)文法")
            self.lr1_status_label.setStyleSheet("""
                QLabel {
                    color: #27ae60;
                    font-size: 18px;
                    font-weight: bold;
                    padding: 15px;
                    background-color: #d5f4e6;
                    border: 2px solid #27ae60;
                    border-radius: 6px;
                    text-align: center;
                }
            """)
            self.conflicts_text.setText("无冲突")
        else:
            self.lr1_status_label.setText("不是LR(1)文法")
            self.lr1_status_label.setStyleSheet("""
                QLabel {
                    color: #e74c3c;
                    font-size: 18px;
                    font-weight: bold;
                    padding: 15px;
                    background-color: #fadbd8;
                    border: 2px solid #e74c3c;
                    border-radius: 6px;
                    text-align: center;
                }
            """)
            conflicts_text = "存在以下冲突：\n"
            for conflict in self.analyzer.conflicts:
                conflicts_text += f"  • {conflict}\n"
            self.conflicts_text.setText(conflicts_text)
    
    def analyze_string(self):
        """分析输入串"""
        if not self.analyzer.analysis_table:
            QMessageBox.warning(self, "警告", "请先生成分析表！")
            return
        
        input_str = self.input_text.toPlainText().strip()
        if not input_str:
            QMessageBox.warning(self, "警告", "请输入待分析的符号串！")
            return
        
        # 清除之前的错误标记
        self.input_text.clear_errors()
        
        try:
            # 尝试作为字符串分析（需要词法分析）
            success, process, errors = self.analyzer.analyze(input_str, show_process=False)
            
            # 如果有错误，高亮显示错误位置
            if not success and errors:
                self.highlight_input_errors(input_str, errors)
            
            # 显示分析过程
            self.display_analysis_process(process, success, errors)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"分析失败：{str(e)}")
            # 标记错误行
            self.highlight_input_errors(input_str, [str(e)])
    
    def validate_grammar(self, grammar_text):
        """验证文法格式，返回错误行号列表（从0开始，对应文档块号）
        
        使用QTextDocument的块号来确保行号映射准确
        """
        error_lines = []
        # 使用文档的块来验证，确保行号映射准确
        document = self.grammar_text.document()
        block = document.firstBlock()
        block_number = 0
        
        while block.isValid():
            line = block.text()  # 获取块文本（不包含换行符）
            original_line = line
            line = line.strip()
            
            # 跳过空行和纯注释行（但保留块号映射）
            if not line or (line.startswith('#') and not line.startswith('(')):
                block = block.next()
                block_number += 1
                continue
            
            # 移除行内注释（保留原始行号）
            line_to_check = line
            if '#' in line and not line.startswith('('):
                # 检查#是否在字符串外（简单检查）
                comment_pos = line.find('#')
                if comment_pos > 0:  # #不在开头
                    line_to_check = line[:comment_pos].strip()
            
            # 检查格式
            is_error = False
            try:
                prod = eval(line_to_check.rstrip(',').strip())
                if not (isinstance(prod, tuple) and len(prod) == 2):
                    is_error = True
                else:
                    left, right = prod
                    # 验证左部是字符串，右部是列表
                    if not isinstance(left, str) or not isinstance(right, list):
                        is_error = True
                    # 允许空产生式 ['none'] 或 ['ε']
                    elif len(right) == 1 and right[0] in ['none', 'ε']:
                        pass  # 空产生式是合法的
                    # 检查右部元素是否为字符串
                    elif not all(isinstance(s, str) for s in right):
                        is_error = True
            except:
                # 尝试手动解析
                if not (line_to_check.startswith('(') and line_to_check.endswith(')') and ',' in line_to_check):
                    is_error = True
            
            if is_error:
                error_lines.append(block_number)
            
            # 移动到下一个块
            block = block.next()
            block_number += 1
        
        return error_lines
    
    def highlight_grammar_errors(self, grammar_text):
        """高亮文法错误"""
        error_lines = self.validate_grammar(grammar_text)
        for line_num in error_lines:
            self.grammar_text.set_error_line(line_num)
    
    def highlight_input_errors(self, input_str, errors):
        """高亮输入串中的错误位置"""
        # 解析错误信息，提取错误符号和位置
        error_symbols = []
        error_lines_found = set()
        
        for error in errors:
            if isinstance(error, str):
                # 提取错误符号（从"遇到符号 'xxx'"中提取）
                import re
                
                # 匹配包含 “符号 'xxx'” 的提示，例如：
                # - 遇到符号 'd'
                # - 格式错误：符号 '+' 未用空格分隔
                symbol_match = re.search(r"符号\s*['\"]([^'\"]+)['\"]", error)
                if symbol_match:
                    error_symbol = symbol_match.group(1)
                    error_symbols.append(error_symbol)
                
                # 提取行号和列号（如果有）
                if 'row:' in error and 'col:' in error:
                    try:
                        parts = error.split('row:')
                        if len(parts) > 1:
                            row_part = parts[1].split('col:')[0].strip()
                            row_num = int(row_part) - 1  # 转换为0-based索引
                            if row_num >= 0:
                                error_lines_found.add(row_num)
                    except:
                        pass
                elif '附近出现语法错误' in error or '缺少' in error or '异常' in error:
                    # 如果无法提取具体行号，尝试从输入串中查找
                    # 标记第一行作为提示
                    error_lines_found.add(0)
        
        # 基于错误符号进一步推断可能的错误行
        if input_str:
            lines = input_str.split('\n')
        else:
            lines = []

        for symbol in error_symbols:
            # 对于单字符错误符号（如 'd'），不做精确字符高亮，只定位所在行
            if len(symbol) == 1:
                for idx, line in enumerate(lines):
                    tokens = line.strip().split()
                    if symbol in tokens:
                        error_lines_found.add(idx)
                continue

        # 高亮多字符错误符号（如 'id'、'+' 等），避免影响 'id' 中的 'd'
        for symbol in error_symbols:
            # 对于字母/数字类的单字符（如 'd'），不做精确字符高亮，避免命中 'id' 中的 d
            # 对于运算符等非字母数字的一字符（如 '+'、'*'），仍然可以精确高亮
            if len(symbol) == 1 and symbol.isalnum():
                continue
            self.input_text.highlight_symbol(symbol)
        
        # 标记所有推断出的错误行
        # 如果完全无法推断，就不强行标第1行，避免明显误导
        for line_num in error_lines_found:
            self.input_text.set_error_line(line_num)
    
    def display_analysis_process(self, process, success, errors):
        """显示分析过程（使用表格，更美观）"""
        # 显示/隐藏提示标签
        self.error_label.setVisible(False)
        self.success_label.setVisible(False)
        
        # 精准错误诊断
        if not success and errors:
            error_text = self.diagnose_error(errors)
            self.error_label.setText(error_text)
            self.error_label.setVisible(True)
            # 提示是否使用 AI 进行错误分析
            self.prompt_ai_error_analysis(errors)
        elif success:
            # 显示成功提示
            self.success_label.setText("<b>分析成功</b>：该串是文法的句子")
            self.success_label.setVisible(True)
        
        # 设置表格行数
        self.process_table.setRowCount(len(process))
        
        # 填充数据 - 改进：合并状态栈和符号栈为关联展示
        for idx, step_info in enumerate(process):
            step = step_info.get('step', idx + 1)
            state_stack = step_info.get('state_stack', [])
            symbol_stack = step_info.get('symbol_stack', [])
            input_list = ' '.join(map(str, step_info.get('input', [])))
            action = step_info.get('action', '')
            
            # 合并状态栈和符号栈为关联展示：0(#) 2(E) 6(+)
            analysis_stack = []
            for i, state in enumerate(state_stack):
                if i < len(symbol_stack):
                    analysis_stack.append(f"{state}({symbol_stack[i]})")
                else:
                    analysis_stack.append(str(state))
            analysis_stack_str = ' '.join(analysis_stack)
            
            # 创建表格项
            step_item = QTableWidgetItem(str(step))
            analysis_stack_item = QTableWidgetItem(analysis_stack_str)
            input_item = QTableWidgetItem(input_list)
            action_item = QTableWidgetItem(action)
            
            # 根据动作类型设置颜色
            if action == '接受':
                # 成功：绿色
                action_item.setBackground(QColor(144, 238, 144))
                action_item.setForeground(QColor(0, 100, 0))
            elif '错误' in action or '失败' in action or '异常' in action:
                # 错误：红色背景
                for item in [step_item, analysis_stack_item, input_item, action_item]:
                    item.setBackground(QColor(255, 200, 200))
                    item.setForeground(QColor(200, 0, 0))
            elif action.startswith('移进'):
                # 移进：蓝色
                action_item.setBackground(QColor(173, 216, 230))
                action_item.setForeground(QColor(0, 0, 139))
            elif action.startswith('归约'):
                # 归约：橙色
                action_item.setBackground(QColor(255, 228, 181))
                action_item.setForeground(QColor(139, 69, 19))
            
            # 设置表格项（现在只有4列：步骤、分析栈、输入串、动作）
            self.process_table.setItem(idx, 0, step_item)
            self.process_table.setItem(idx, 1, analysis_stack_item)
            self.process_table.setItem(idx, 2, input_item)
            self.process_table.setItem(idx, 3, action_item)
        
        # 调整列宽
        self.process_table.resizeColumnsToContents()
        
        # 如果有错误，滚动到最后一行（错误行）
        if not success and len(process) > 0:
            self.process_table.scrollToItem(
                self.process_table.item(len(process) - 1, 0),
                QAbstractItemView.PositionAtTop
            )
    
    def diagnose_error(self, errors):
        """精准错误诊断，返回格式化的错误信息"""
        error_text = "<b>分析失败</b><br><br>"
        
        for error in errors:
            if not isinstance(error, str):
                continue
            
            # 检测错误类型并给出精准提示
            if '遇到意外的符号' in error or '遇到符号' in error:
                # 提取符号
                symbol_match = re.search(r"符号\s*['\"]([^'\"]+)['\"]", error)
                if symbol_match:
                    symbol = symbol_match.group(1)
                    # 检查是否是格式问题（符号未分隔）
                    input_str = self.input_text.toPlainText()
                    if symbol in input_str and not re.search(rf'\s+{re.escape(symbol)}|{re.escape(symbol)}\s+', input_str):
                        error_text += f"<b>格式错误：</b>符号 '{symbol}' 未用空格分隔<br>"
                        error_text += f"<b>建议：</b>请将输入串调整为 '{symbol} + ...' 或使用'自动格式化'功能<br><br>"
                    else:
                        # 可能是token错误
                        error_text += f"<b>语法错误：</b>在分析过程中遇到意外的符号 '{symbol}'<br>"
                        error_text += f"<b>建议：</b>请检查输入串是否使用了正确的token（如 'id' 而不是 '{symbol}'）<br><br>"
                else:
                    first_line = error.split('\n')[0] if '\n' in error else error
                    error_text += f"• {first_line}<br><br>"
            elif '分析表中无对应动作' in error or '无对应动作' in error:
                error_text += f"<b>分析表错误：</b>分析表中无对应动作<br>"
                error_text += f"<b>建议：</b>请检查输入串格式或分析表是否正确<br><br>"
            else:
                # 提取第一行关键信息
                first_line = error.split('\n')[0] if '\n' in error else error
                clean_error = first_line.replace('', '').replace('', '').replace('', '').replace('', '').strip()
                if clean_error:
                    error_text += f"• {clean_error}<br><br>"
        
        return error_text

    def prompt_ai_error_analysis(self, errors):
        """在出现分析错误时，询问是否使用 AI 辅助分析"""
        # 如果已经有一次 AI 错误分析在进行，则不再重复弹窗
        if getattr(self, "ai_error_running", False):
            print("[AI Error] 已有错误分析在进行，本次不再弹出。")
            return
        if not errors:
            return

        print("[AI Error] 检测到分析错误，准备询问是否使用 AI。")

        # 只显示一次确认弹窗，避免频繁打扰
        reply = QMessageBox.question(
            self,
            "使用 AI 帮助分析错误？",
            "分析过程中出现了错误，是否调用 AI 帮你解释可能的原因，并给出修改建议？",
            QMessageBox.Yes | QMessageBox.No
        )
        print(f"[AI Error] 用户选择：{'Yes' if reply == QMessageBox.Yes else 'No'}")
        if reply == QMessageBox.Yes:
            input_str = self.input_text.toPlainText()
            self.ai_analyze_error(input_str, errors)

    def ai_analyze_error(self, input_str, errors):
        """调用大模型，对当前错误进行解释和建议"""
        # 防止重复并发调用
        if getattr(self, "ai_error_running", False):
            QMessageBox.information(self, "提示", "AI 正在分析错误，请稍候，不要重复点击。")
            print("[AI Error] ai_analyze_error 被重复调用，已忽略。")
            return
        self.ai_error_running = True
        self.ai_error_result_ready = False
        self.ai_error_result_content = None
        self.ai_error_result_error = None

        print("[AI Error] 开始准备错误上下文并调用 ZhipuAI ...")

        # 准备上下文：文法（可选）+ 输入串 + 错误信息（截断避免太长）
        grammar_text = self.grammar_text.toPlainText()
        grammar_snippet = grammar_text[:1500] if grammar_text else ""
        input_snippet = input_str[:500]
        error_text = "\n".join(str(e) for e in errors)

        user_content = (
            "下面是一个 LR(1) 语法分析器的上下文，请你作为编译原理助教，帮我分析错误原因并给出修改建议。\n\n"
            "【当前文法（可能为空）】\n"
            f"{grammar_snippet}\n\n"
            "【待分析的输入串】\n"
            f"{input_snippet}\n\n"
            "【分析器给出的错误信息】\n"
            f"{error_text}\n\n"
            "请你用中文回答，分成两部分：\n"
            "1. 可能的出错原因（从输入串格式、文法设计、分析表等角度分析）。\n"
            "2. 建议的修改方式（包括如何修改输入串、文法或分析步骤）。\n"
        )

        # 禁用窗口，显示等待光标
        self.setEnabled(False)
        QApplication.setOverrideCursor(Qt.WaitCursor)

        # 在线程中调用 ZhipuAI，避免阻塞 UI
        def worker():
            try:
                print("[AI Error] 子线程启动，开始调用 ZhipuAI 进行错误分析 ...")
                client = ZhipuAI(api_key=ZHIPU_API_KEY)
                resp = client.chat.completions.create(
                    model="glm-4.5-flash",
                    messages=[
                        {"role": "system", "content": "你是编译原理课程的助教，擅长解释 LR(1) 语法分析中的错误原因。"},
                        {"role": "user", "content": user_content},
                    ],
                    temperature=0.3,
                )
                try:
                    self.ai_error_result_content = resp.choices[0].message.content
                    self.ai_error_result_error = None
                    print("[AI Error] 成功获取并解析了模型返回。")
                except Exception:
                    self.ai_error_result_content = None
                    self.ai_error_result_error = "无法解析大模型返回结果。"
                    print("[AI Error] 解析模型返回失败。")
            except Exception as e:
                self.ai_error_result_content = None
                self.ai_error_result_error = str(e)
                print("[AI Error] 调用 ZhipuAI 过程中发生异常：", e)

            # 子线程结束时标记结果就绪
            self.ai_error_result_ready = True
            print("[AI Error] 子线程结束，结果标记为 ready。")

        threading.Thread(target=worker, daemon=True).start()

        # 主线程轮询结果，避免在子线程里直接操作 Qt
        def check_result():
            # 如果已经被判定为结束（成功/失败/超时），就不再处理
            if not self.ai_error_running:
                print("[AI Error] check_result: ai_error_running 已为 False，结束轮询。")
                return

            if not getattr(self, "ai_error_result_ready", False):
                # 结果还没准备好，继续等待
                QtCore.QTimer.singleShot(300, check_result)
                return

            # 结果已准备好，恢复 UI
            QApplication.restoreOverrideCursor()
            self.setEnabled(True)
            self.ai_error_running = False

            content = getattr(self, "ai_error_result_content", None)
            error_msg = getattr(self, "ai_error_result_error", None)

            if error_msg:
                print("[AI Error] 主线程处理结果：发生错误 ->", error_msg)
                QMessageBox.critical(self, "AI 分析失败", f"调用 AI 接口出错：\n{error_msg}")
                return
            if not content:
                print("[AI Error] 主线程处理结果：content 为空。")
                QMessageBox.critical(self, "AI 分析失败", "AI 返回结果为空，请稍后重试。")
                return

            print("[AI Error] 主线程处理结果：准备展示 AI 分析结果。")
            # 使用对话框展示 AI 的分析结果
            msg = QMessageBox(self)
            msg.setWindowTitle("AI 错误分析结果")
            msg.setText(content)
            msg.setStandardButtons(QMessageBox.Ok)
            msg.exec_()

        QtCore.QTimer.singleShot(300, check_result)

        # 超时保护：25 秒内如果还没有结果，就提示一次
        def on_timeout():
            if not self.ai_error_running:
                return
            if getattr(self, "ai_error_result_ready", False):
                return
            # 超时但线程还没返回，给用户一个提示，同时允许后续结果正常回来
            QApplication.restoreOverrideCursor()
            self.setEnabled(True)
            self.ai_error_running = False
            print("[AI Error] 超时：25 秒内未获得 AI 错误分析结果。")
            QMessageBox.warning(
                self,
                "AI 分析超时",
                "AI 错误分析请求超时，可能是网络较慢或服务器暂时不可用。\n\n"
                "建议稍后再试，或先根据现有错误提示手动检查输入串和文法。"
            )

        QtCore.QTimer.singleShot(25000, on_timeout)
    
    def parse_grammar(self, grammar_text):
        """解析文法文本为文法列表"""
        grammar = []
        lines = grammar_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # 移除注释
            if '#' in line:
                line = line[:line.index('#')]
            
            # 尝试解析为元组格式
            try:
                # 使用eval解析（在受控环境下）
                # 实际应用中可以使用ast.literal_eval更安全
                prod = eval(line.rstrip(',').strip())
                if isinstance(prod, tuple) and len(prod) == 2:
                    left, right = prod
                    if isinstance(left, str) and isinstance(right, list):
                        # 允许空产生式 ['none'] 或 ['ε']
                        grammar.append(prod)
            except:
                # 如果eval失败，尝试手动解析
                try:
                    # 格式: ('S', ['E']) 或 ('E', ['none'])
                    if line.startswith('(') and line.endswith(')'):
                        line = line[1:-1]  # 移除外层括号
                        parts = line.split(',', 1)
                        if len(parts) == 2:
                            left = parts[0].strip().strip("'\"")
                            right_str = parts[1].strip()
                            # 解析右侧列表
                            if right_str.startswith('[') and right_str.endswith(']'):
                                right_str = right_str[1:-1]
                                # 处理空列表或包含'none'/'ε'的列表
                                if not right_str.strip():
                                    right = ['none']  # 空列表视为空产生式
                                else:
                                    right = [s.strip().strip("'\"") for s in right_str.split(',') if s.strip()]
                                grammar.append((left, right))
                except:
                    pass
        
        return grammar
    
    def load_example_grammar(self):
        """加载示例文法"""
        example = """('S_', ['E']),
('E', ['E', '+', 'T']),
('E', ['T']),
('T', ['T', '*', 'F']),
('T', ['F']),
('F', ['(', 'E', ')']),
('F', ['id']),"""
        self.grammar_text.setText(example)
    
    def ai_generate_grammar(self):
        """使用大模型API辅助生成文法（方式c）"""
        # 如果上一次请求还没结束，直接拦截，避免重复调用
        if getattr(self, "ai_grammar_running", False):
            QMessageBox.information(self, "提示", "AI 正在生成文法，请稍候，不要重复点击。")
            print("[AI Grammar] 已有请求在进行，本次点击被忽略。")
            return
        # 简单输入对话框，请用户描述想要的文法
        dialog = QDialog(self)
        dialog.setWindowTitle("AI辅助生成文法")
        dialog.setMinimumWidth(600)
        layout = QVBoxLayout(dialog)
        
        label = QLabel("请用自然语言描述你想要的文法（例如：算术表达式、赋值语句、if语句等）：")
        label.setWordWrap(True)
        layout.addWidget(label)
        
        prompt_edit = QTextEdit()
        prompt_edit.setPlaceholderText("例如：\n生成一个简单的算术表达式文法，支持加减乘除和括号。")
        prompt_edit.setMinimumHeight(120)
        layout.addWidget(prompt_edit)
        
        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("生成")
        btn_cancel = QPushButton("取消")
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        
        def do_generate():
            desc = prompt_edit.toPlainText().strip()
            if not desc:
                QMessageBox.warning(dialog, "警告", "请先输入文法需求描述。")
                return
            
            # 标记为正在请求，防止重复进入
            self.ai_grammar_running = True
            
            # 禁用对话框，显示等待光标，并初始化状态标记
            dialog.setEnabled(False)
            QApplication.setOverrideCursor(Qt.WaitCursor)
            dialog.ai_request_done = False       # 是否已经最终处理（成功 / 失败 / 超时）
            dialog.ai_result_ready = False       # 后台线程是否已经拿到结果
            dialog.ai_result_content = None      # 后台线程拿到的内容
            dialog.ai_result_error = None        # 后台线程的错误信息

            def worker():
                print("[AI Grammar] 后台线程启动，准备调用 ZhipuAI ...")
                try:
                    # 构造提示词：要求只输出 g = [...] 形式的Python文法列表
                    user_content = (
                        f"请根据以下描述，设计一个适合LR(1)分析的文法，并用 Python 列表形式输出，"
                        f"变量名为 g，格式示例：\n"
                        f"g = [\n"
                        f"    ('S_', ['E']),\n"
                        f"    ('E', ['E', '+', 'T']),\n"
                        f"    ('E', ['T']),\n"
                        f"    ...\n"
                        f"]\n\n"
                        f"只输出文法代码，不要任何解释性文字。\n\n"
                        f"文法需求：{desc}"
                    )

                    # 使用 ZhipuAI 官方 SDK 调用（与 test_glm.py 一致）
                    client = ZhipuAI(api_key=ZHIPU_API_KEY)
                    print("[AI Grammar] 已创建 ZhipuAI client，开始发送请求 ...")
                    resp = client.chat.completions.create(
                        model="glm-4.5-flash",
                        messages=[
                            {
                                "role": "system",
                                "content": "你是一个有用的AI助手，负责根据描述生成适用于LR(1)语法分析的文法。"
                            },
                            {
                                "role": "user",
                                "content": user_content
                            }
                        ],
                        temperature=0.7,
                    )

                    print("[AI Grammar] 收到模型原始响应：", resp)

                    # 解析 SDK 返回
                    try:
                        dialog.ai_result_content = resp.choices[0].message.content
                        dialog.ai_result_error = None
                        print("[AI Grammar] 已成功解析出 content。")
                    except Exception:
                        dialog.ai_result_content = None
                        dialog.ai_result_error = "无法解析大模型返回结果。"
                        print("[AI Grammar] 解析返回结果失败。")
                except Exception as e:
                    dialog.ai_result_content = None
                    dialog.ai_result_error = str(e)
                    print("[AI Grammar] 调用 ZhipuAI 过程中发生异常：", e)

                # 标记结果已准备好（由主线程轮询处理）
                dialog.ai_result_ready = True
                print("[AI Grammar] 后台线程结束，结果标记为 ready。")

            threading.Thread(target=worker, daemon=True).start()

            # 主线程轮询后台结果，安全更新 UI（避免在子线程里直接操作 Qt）
            def check_result():
                # 如果已经被判定为超时/已处理，直接返回
                if getattr(dialog, "ai_request_done", False):
                    print("[AI Grammar] check_result: 已经处理完毕（或超时），结束轮询。")
                    return
                # 如果后台线程还没结束，继续等待
                if not getattr(dialog, "ai_result_ready", False):
                    # 这里说明线程还在跑，打印一次状态方便观察
                    print("[AI Grammar] check_result: 结果未就绪，继续等待 ...")
                    QtCore.QTimer.singleShot(300, check_result)
                    return

                # 后台线程已经有结果了，开始处理
                dialog.ai_request_done = True
                QApplication.restoreOverrideCursor()
                dialog.setEnabled(True)
                # 无论成功或失败，都恢复运行标记
                self.ai_grammar_running = False

                content = getattr(dialog, "ai_result_content", None)
                error_msg = getattr(dialog, "ai_result_error", None)

                if error_msg:
                    print("[AI Grammar] 主线程处理结果：发生错误 ->", error_msg)
                    QMessageBox.critical(dialog, "错误", f"调用AI接口失败：\n{error_msg}")
                    return
                if not content:
                    print("[AI Grammar] 主线程处理结果：content 为空。")
                    QMessageBox.critical(dialog, "错误", "AI返回结果为空，请稍后重试。")
                    return

                # 尝试提取 g = [...] 段落
                import re as _re
                match = _re.search(r"g\s*=\s*\[[\s\S]*?\]", content)
                if match:
                    grammar_code = match.group(0)
                else:
                    grammar_code = content.strip()

                # 将结果填入文法编辑框
                self.grammar_text.setText(grammar_code)
                print("[AI Grammar] 文法已写入编辑框。")
                QMessageBox.information(self, "成功", "AI生成文法已填入文法输入框，请检查后再生成分析表。")
                dialog.accept()

            # 启动第一次轮询
            QtCore.QTimer.singleShot(300, check_result)

            # 增加简单超时检测，避免用户感觉“卡死”
            def on_timeout():
                # 如果在超时时间内已经结束，则不处理
                if getattr(dialog, "ai_request_done", False):
                    print("[AI Grammar] on_timeout: 已经获得结果，无需再提示超时。")
                    return
                dialog.ai_request_done = True
                QApplication.restoreOverrideCursor()
                dialog.setEnabled(True)
                # 超时也要清理运行标记
                self.ai_grammar_running = False
                print("[AI Grammar] 超时触发，25 秒内未获得大模型结果。")
                QMessageBox.warning(
                    dialog,
                    "提示",
                    "AI 请求超时，可能是网络较慢或暂时无法连接服务器。\n\n"
                    "建议：\n"
                    "1. 先在命令行再次运行 test_glm.py 确认网络是否正常；\n"
                    "2. 稍后再重试“AI辅助生成文法”功能。"
                )

            # 25 秒超时
            QtCore.QTimer.singleShot(25000, on_timeout)
        
        btn_ok.clicked.connect(do_generate)
        btn_cancel.clicked.connect(dialog.reject)
        
        dialog.exec_()
    
    def load_from_file(self):
        """从文件加载"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "", "Python文件 (*.py);;文本文件 (*.txt);;所有文件 (*.*)"
        )
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    content = f.read()
                    self.grammar_text.setText(content)
                QMessageBox.information(self, "成功", "文件加载成功！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载文件失败：{str(e)}")
    
    def save_to_file(self):
        """保存到文件"""
        if not self.analyzer.analysis_table:
            QMessageBox.warning(self, "警告", "请先生成分析表！")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "保存文件", "", "Python文件 (*.py);;文本文件 (*.txt);;所有文件 (*.*)"
        )
        if filename:
            try:
                self.analyzer.save_to_file(filename.replace('.py', '').replace('.txt', ''))
                QMessageBox.information(self, "成功", "保存成功！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存失败：{str(e)}")
    
    def execute_semantic_analysis(self):
        """执行语义分析（方式d）"""
        source_code = self.semantic_text.toPlainText()
        if not source_code.strip():
            QMessageBox.warning(self, "警告", "请输入源代码！")
            return
        
        # 重置语义分析器
        self.semantic_analyzer.reset()
        
        try:
            # 先进行词法分析和语法分析
            from LR1_grammar import LR1_G
            analyzer = LR1_G()
            fg, errors = analyzer.entry(source_code)
            
            # 进行语义分析
            semantic_errors = self.perform_semantic_analysis(source_code, analyzer)
            
            # 显示结果
            self.display_semantic_results(semantic_errors, self.semantic_analyzer.get_symbol_table())
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"语义分析失败：{str(e)}")
    
    def perform_semantic_analysis(self, source_code, lr1_analyzer):
        """执行语义分析"""
        # 重置语义分析器
        self.semantic_analyzer.reset()
        
        # 进行词法分析
        from extract_word import parseString
        tokens, lex_errors = parseString(source_code)
        if lex_errors:
            return lex_errors
        
        # 遍历token进行语义分析
        current_type = None
        i = 0
        
        while i < len(tokens):
            token, token_type, line, col = tokens[i]
            
            # 识别类型声明
            if token in ['int', 'float', 'char']:
                current_type = token
                i += 1
                continue
            
            # 识别变量声明（支持多变量声明：int a, b;）
            if current_type and token_type == 'IDT':
                var_name = token
                # 检查是否有初始化
                if i + 1 < len(tokens) and tokens[i + 1][0] == '=':
                    # 有初始化，需要检查类型
                    init_value = tokens[i + 2][0] if i + 2 < len(tokens) else None
                    init_type = self.infer_type(init_value, tokens[i + 2][1] if i + 2 < len(tokens) else None)
                    
                    # 检查类型匹配
                    if init_type and init_type != current_type:
                        compatible, result_type = self.semantic_analyzer.check_type_compatible(current_type, init_type)
                        if not compatible:
                            self.semantic_analyzer.errors.append(
                                f"语义错误：类型不匹配，无法将 '{init_type}' 赋值给 '{current_type}' 类型变量 "
                                f"(行 {line}, 列 {col})"
                            )
                    
                    i += 3  # 跳过 '=' 和初始值
                else:
                    i += 1
                
                # 声明变量
                self.semantic_analyzer.declare_variable(var_name, current_type, line, col)
                
                # 检查是否有逗号（多变量声明：int a, b;）
                if i < len(tokens) and tokens[i][0] == ',':
                    i += 1  # 跳过逗号，继续处理下一个变量
                    # current_type 保持不变，继续用于下一个变量
                    continue
                elif i < len(tokens) and tokens[i][0] == ';':
                    i += 1  # 跳过分号
                    current_type = None  # 重置类型
                    continue
                else:
                    # 没有逗号或分号，重置类型
                    current_type = None
                continue
            
            # 识别变量使用（赋值语句）
            if token_type == 'IDT' and i + 1 < len(tokens) and tokens[i + 1][0] == '=':
                var_name = token
                # 检查变量是否定义
                entry = self.semantic_analyzer.use_variable(var_name, line, col)
                if entry:
                    # 检查赋值类型
                    if i + 2 < len(tokens):
                        right_value = tokens[i + 2][0]
                        right_type = self.infer_type(right_value, tokens[i + 2][1] if i + 2 < len(tokens) else None)
                        if right_type:
                            self.semantic_analyzer.check_assignment(entry.type, right_type, line, col)
                i += 3  # 跳过 '=' 和右值
                continue
            
            # 识别变量使用（表达式中的变量）
            if token_type == 'IDT' and not current_type:
                var_name = token
                self.semantic_analyzer.use_variable(var_name, line, col)
            
            i += 1
        
        return self.semantic_analyzer.get_errors()
    
    def infer_type(self, value, token_type):
        """推断值的类型"""
        if token_type == 'CONST':
            # 常量：根据值推断类型
            if value and (value.startswith('"') or value.startswith("'")):
                return 'char'
            elif value and '.' in str(value):
                return 'float'
            else:
                return 'int'
        elif token_type == 'IDT':
            # 标识符：从符号表查找
            entry = self.semantic_analyzer.symbol_table.get(value)
            if entry:
                return entry.type
        return None
    
    def display_semantic_results(self, errors, symbol_table):
        """显示语义分析结果"""
        # 构建结果文本
        result_text = "=" * 80 + "\n"
        result_text += "语义分析结果\n"
        result_text += "=" * 80 + "\n\n"
        
        # 显示符号表
        result_text += "【符号表】\n"
        result_text += "-" * 80 + "\n"
        if symbol_table:
            result_text += f"{'变量名':<20} {'类型':<10} {'作用域':<15} {'位置':<20}\n"
            result_text += "-" * 80 + "\n"
            for name, entry in symbol_table.items():
                result_text += f"{name:<20} {entry.type:<10} {entry.scope:<15} {entry.line}:{entry.col:<20}\n"
        else:
            result_text += "符号表为空\n"
        result_text += "\n"
        
        # 显示错误
        result_text += "【语义错误】\n"
        result_text += "-" * 80 + "\n"
        if errors:
            for i, error in enumerate(errors, 1):
                result_text += f"{i}. {error}\n"
        else:
            result_text += "未发现语义错误！\n"
        
        # 使用QMessageBox显示详细结果
        msg = QMessageBox(self)
        msg.setWindowTitle("语义分析结果")
        msg.setText(result_text)
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec_()
        
        # 同时在输入框中高亮错误行
        if errors:
            self.semantic_text.clear_errors()
            import re
            for error in errors:
                # 提取行号
                line_match = re.search(r'行 (\d+)', error)
                if line_match:
                    line_num = int(line_match.group(1)) - 1  # 转换为0-based索引
                    self.semantic_text.error_lines.add(line_num)
            self.semantic_text.highlight_current_line()
    
    def execute_automata(self):
        """执行自动机生成（方式e）"""
        regex = self.automata_text.toPlainText().strip()
        if not regex:
            QMessageBox.warning(self, "警告", "请输入正则表达式！\n\n示例：\n• a*b+\n• (a|b)*abb\n• ab|c*")
            return
        
        try:
            from AutoFA import Auto_FA
            
            # 创建自动机
            automata = Auto_FA(regex)
            
            # 生成NFA
            automata.exp_to_nfa()
            
            # 转换为DFA
            automata.trans_dfa()
            
            # 最小化DFA
            automata.simplify_dfa()
            
            # 绘制图片
            automata.draw_png()
            
            # 显示信息
            info_text = "=" * 70 + "\n"
            info_text += "自动机生成成功！\n"
            info_text += "=" * 70 + "\n\n"
            info_text += f"正则表达式: {regex}\n\n"
            
            # 获取路径（字符集）
            path_chars = automata.get_path()
            if path_chars:
                info_text += f"字符集: {', '.join(sorted(path_chars))}\n\n"
            
            # 显示DFA表
            if hasattr(automata, '_dfa') and automata._dfa:
                info_text += "DFA转换表:\n"
                info_text += "-" * 70 + "\n"
                dfa = automata._dfa
                if 'I' in dfa and dfa['I']:
                    states = dfa['I']
                    info_text += f"{'状态':<12}"
                    for char in sorted(path_chars):
                        info_text += f"{char:<12}"
                    info_text += "\n"
                    info_text += "-" * 70 + "\n"
                    for i, state in enumerate(states):
                        info_text += f"{i:<12}"
                        for char in sorted(path_chars):
                            if char in dfa and i < len(dfa[char]):
                                trans = dfa[char][i]
                                info_text += f"{str(trans):<12}"
                            else:
                                info_text += f"{'$':<12}"
                        info_text += "\n"
                else:
                    info_text += "DFA表为空\n"
            else:
                info_text += "DFA表信息不可用\n"
            
            info_text += "\n提示：点击下方按钮可以查看NFA、DFA、MFA的可视化图表，图表会显示在右侧面板中。"
            
            self.automata_info_text.setText(info_text)
            
            # 启用查看按钮
            self.btn_view_nfa.setEnabled(True)
            self.btn_view_dfa.setEnabled(True)
            self.btn_view_mfa.setEnabled(True)
            
            # 切换到自动机标签页
            if hasattr(self, 'right_tabs'):
                for i in range(self.right_tabs.count()):
                    if self.right_tabs.tabText(i) == "自动机信息":
                        self.right_tabs.setCurrentIndex(i)
                        break
            
            # 默认显示NFA图（延迟显示，确保视图已初始化）
            QtCore.QTimer.singleShot(100, lambda: self.display_automata_image("nfa"))
            
            QMessageBox.information(
                self, "成功", 
                "自动机生成成功！\n\n"
                "已生成：\n"
                "• NFA（非确定有限自动机）\n"
                "• DFA（确定有限自动机）\n"
                "• MFA（最小化DFA）\n\n"
                "可以点击下方按钮切换查看不同的自动机图表。"
            )
            
        except Exception as e:
            error_msg = f"自动机生成失败：{str(e)}\n\n"
            error_msg += "可能的原因：\n"
            error_msg += "• 正则表达式格式错误\n"
            error_msg += "• 不支持的操作符\n"
            error_msg += "• 缺少必要的依赖（如graphviz）\n\n"
            error_msg += "请检查正则表达式格式，确保使用正确的操作符：\n"
            error_msg += "• |（或）\n• *（闭包）\n• ()（分组）"
            QMessageBox.critical(self, "错误", error_msg)
            import traceback
            traceback.print_exc()
    
    def display_automata_image(self, diagram_type):
        """在右侧面板显示自动机图（NFA/DFA/MFA）- 参考AutoMata_Ui.py优化"""
        try:
            import os
            from PIL import Image
            
            # 图片路径
            image_path = os.path.join('image', f'{diagram_type}.gv.png')
            
            if not os.path.exists(image_path):
                # 清空显示
                scene = QGraphicsScene()
                scene.addText("图片文件不存在，请先生成自动机")
                self.automata_graphics_view.setScene(scene)
                return
            
            # 使用PIL获取图片实际尺寸（参考AutoMata_Ui.py）
            try:
                img = Image.open(image_path)
                img_width = img.width
                img_height = img.height
            except Exception as e:
                print(f"读取图片尺寸失败：{e}")
                img_width = 800
                img_height = 600
            
            # 创建场景并加载图片
            scene = QGraphicsScene()
            pixmap = QPixmap(image_path)
            
            if not pixmap.isNull():
                # 获取视图大小
                view_size = self.automata_graphics_view.size()
                view_width = view_size.width() - 40 if view_size.width() > 0 else img_width
                view_height = view_size.height() - 40 if view_size.height() > 0 else img_height
                
                # 计算缩放比例，保持宽高比
                scale_w = view_width / img_width if img_width > 0 else 1.0
                scale_h = view_height / img_height if img_height > 0 else 1.0
                scale = min(scale_w, scale_h, 1.0)  # 不放大，只缩小
                
                # 计算缩放后的尺寸
                scaled_width = int(img_width * scale)
                scaled_height = int(img_height * scale)
                
                # 使用QGraphicsPixmapItem显示图片（参考AutoMata_Ui.py）
                scaled_pixmap = pixmap.scaled(
                    scaled_width,
                    scaled_height,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                pixmap_item = QGraphicsPixmapItem(scaled_pixmap)
                scene.addItem(pixmap_item)
                
                # 设置场景大小以适应图片
                scene.setSceneRect(0, 0, scaled_width, scaled_height)
            else:
                scene.addText("无法加载图片")
            
            self.automata_graphics_view.setScene(scene)
            # 居中显示
            self.automata_graphics_view.fitInView(scene.itemsBoundingRect(), Qt.KeepAspectRatio)
            
        except ImportError:
            # 如果没有PIL，使用简单方式
            try:
                import os
                image_path = os.path.join('image', f'{diagram_type}.gv.png')
                if os.path.exists(image_path):
                    scene = QGraphicsScene()
                    pixmap = QPixmap(image_path)
                    if not pixmap.isNull():
                        pixmap_item = QGraphicsPixmapItem(pixmap)
                        scene.addItem(pixmap_item)
                        scene.setSceneRect(pixmap_item.boundingRect())
                        self.automata_graphics_view.setScene(scene)
                        self.automata_graphics_view.fitInView(scene.itemsBoundingRect(), Qt.KeepAspectRatio)
                    else:
                        scene.addText("无法加载图片")
                        self.automata_graphics_view.setScene(scene)
                else:
                    scene = QGraphicsScene()
                    scene.addText("图片文件不存在，请先生成自动机\n\n提示：需要安装PIL/Pillow库以获得更好的显示效果")
                    self.automata_graphics_view.setScene(scene)
            except Exception as e:
                scene = QGraphicsScene()
                scene.addText(f"显示图片失败：{str(e)}")
                self.automata_graphics_view.setScene(scene)
        except Exception as e:
            print(f"显示自动机图失败：{e}")
            import traceback
            traceback.print_exc()
            scene = QGraphicsScene()
            scene.addText(f"显示图片失败：{str(e)}")
            self.automata_graphics_view.setScene(scene)
    
    def view_automata_diagram(self, diagram_type):
        """查看自动机图（NFA/DFA/MFA）- 在右侧面板显示"""
        import os
        
        # 图片路径
        image_path = os.path.join('image', f'{diagram_type}.gv.png')
        
        if not os.path.exists(image_path):
            QMessageBox.warning(
                self, "警告",
                f"图片文件不存在：{image_path}\n\n"
                "请先点击'生成自动机'按钮生成自动机图。"
            )
            return
        
        # 在右侧面板显示
        self.display_automata_image(diagram_type)
        
        # 切换到自动机标签页
        if hasattr(self, 'right_tabs'):
            for i in range(self.right_tabs.count()):
                if self.right_tabs.tabText(i) == "自动机信息":
                    self.right_tabs.setCurrentIndex(i)
                    break


def main():
    """主函数"""
    app = QApplication(sys.argv)
    
    window = LR1AnalyzerWindow()
    
    # 加载示例文法
    window.load_example_grammar()
    
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()

