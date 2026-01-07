# -*- coding: utf-8 -*-
"""
基于LR(1)方法的语法分析程序
题目6: 基于LR(1)方法的语法分析程序

功能：
1. 支持三种输入方式：
   a. 直接输入LR(1)分析表
   b. 输入项目集规范族和转换函数，自动生成LR(1)分析表
   c. 输入已知文法，自动构造识别该文法活前缀DFA并生成LR(1)分析表
2. 判断是否为LR(1)文法
3. 对输入的任意符号串进行语法分析
4. 输出分析过程
"""

import copy
import pickle
from LR1 import createItems, createLR_sheeet, closeure, goto, sheet_conflicts_detail
from utils import getFirst, getFirstSet, getFollow, getFollowSet


class LR1Analyzer:
    """LR(1)语法分析器类"""
    
    def __init__(self):
        self.grammar = []  # 文法
        self.items = []  # 项目集规范族
        self.analysis_table = {}  # LR(1)分析表
        self.is_lr1 = True  # 是否为LR(1)文法
        self.conflicts = []  # 冲突信息
        
    def load_grammar_from_file(self, filename):
        """从文件加载文法（安全方式，不使用exec）
        
        Args:
            filename: 文件路径，支持Python格式或JSON格式
            
        Returns:
            bool: 是否加载成功
        """
        try:
            import json
            import ast
            
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            # 尝试JSON格式
            if content.startswith('[') or content.startswith('{'):
                try:
                    data = json.loads(content)
                    if isinstance(data, list):
                        grammar = data
                    elif isinstance(data, dict) and 'grammar' in data:
                        grammar = data['grammar']
                    else:
                        raise ValueError("JSON格式错误：应为文法列表或包含'grammar'键的字典")
                    
                    # 验证文法格式
                    if self._validate_grammar(grammar):
                        self.grammar = grammar
                        return True
                    else:
                        print("加载文法失败：文法格式验证失败")
                        return False
                except json.JSONDecodeError:
                    # 不是JSON格式，尝试Python格式
                    pass
            
            # 尝试Python格式（使用ast.literal_eval，比exec安全）
            try:
                # 尝试解析为Python列表
                grammar = ast.literal_eval(content)
                if isinstance(grammar, list):
                    if self._validate_grammar(grammar):
                        self.grammar = grammar
                        return True
                    else:
                        print("加载文法失败：文法格式验证失败")
                        return False
            except (ValueError, SyntaxError):
                pass
            
            # 如果都不行，尝试查找变量g（兼容旧格式，但不使用exec）
            # 使用正则表达式提取文法定义
            import re
            pattern = r"\(['\"]([^'\"]+)['\"],\s*\[([^\]]+)\]\)"
            matches = re.findall(pattern, content)
            if matches:
                grammar = []
                for left, right_str in matches:
                    right = [s.strip().strip("'\"") for s in right_str.split(',')]
                    grammar.append((left, right))
                if self._validate_grammar(grammar):
                    self.grammar = grammar
                    return True
            
            print("加载文法失败：无法解析文件格式，请使用JSON或Python列表格式")
            return False
            
        except FileNotFoundError:
            print(f"加载文法失败：文件不存在 - {filename}")
            return False
        except PermissionError:
            print(f"加载文法失败：没有权限读取文件 - {filename}")
            return False
        except Exception as e:
            print(f"加载文法失败: {e}")
            return False
    
    def _validate_grammar(self, grammar):
        """验证文法格式
        
        Args:
            grammar: 文法列表
            
        Returns:
            bool: 格式是否正确
        """
        if not isinstance(grammar, list):
            return False
        
        for prod in grammar:
            if not isinstance(prod, tuple) or len(prod) != 2:
                return False
            left, right = prod
            # 检查左部是否为字符串（非终结符）
            if not isinstance(left, str) or not left:
                return False
            # 检查右部是否为列表
            if not isinstance(right, list):
                return False
            # 允许空产生式 ['ε'] 或 ['none']
            if len(right) == 0 or (len(right) == 1 and right[0] in ['ε', 'none']):
                continue
            # 检查右部元素是否为字符串
            for symbol in right:
                if not isinstance(symbol, str):
                    return False
        
        return True
    
    def _simple_lexical_analysis(self, input_string):
        """内置的简单词法分析器（用于算术表达式）
        
        Args:
            input_string: 输入字符串
            
        Returns:
            list: token列表，如 ['id', '+', 'id', '*', 'id']
        """
        if not input_string:
            return []
        
        tokens = []
        i = 0
        input_string = input_string.strip()
        
        while i < len(input_string):
            # 跳过空格
            if input_string[i].isspace():
                i += 1
                continue
            
            # 识别标识符（id）
            if input_string[i].isalpha() or input_string[i] == '_':
                start = i
                while i < len(input_string) and (input_string[i].isalnum() or input_string[i] == '_'):
                    i += 1
                identifier = input_string[start:i]
                # 将标识符统一转换为'id'
                tokens.append('id')
                continue
            
            # 识别数字（n）
            if input_string[i].isdigit():
                start = i
                while i < len(input_string) and input_string[i].isdigit():
                    i += 1
                tokens.append('n')
                continue
            
            # 识别运算符和分隔符
            char = input_string[i]
            if char in ['+', '-', '*', '/', '%', '(', ')', '=', '<', '>', '!', '&', '|', ';', ',']:
                tokens.append(char)
                i += 1
                continue
            
            # 无法识别的字符
            print(f"词法分析警告：无法识别的字符 '{char}'，位置 {i}")
            i += 1
        
        return tokens
    
    def set_grammar(self, grammar):
        """设置文法
        Args:
            grammar: 文法列表，格式为 [('S', ['E']), ('E', ['E', '+', 'T']), ...]
        """
        self.grammar = grammar
    
    def set_analysis_table(self, table):
        """方式a: 直接设置LR(1)分析表
        Args:
            table: 分析表字典，格式为 {'0->id': 's5', '0->(': 's4', ...}
        """
        
        self.analysis_table = table
        self.is_lr1 = self._check_lr1_from_table()
    
    def set_items_and_generate_table(self, items):
        """方式b: 设置项目集规范族，自动生成分析表
        Args:
            items: 项目集规范族列表
        """
        self.items = items
        self.analysis_table = createLR_sheeet(items, self.grammar)
        self.is_lr1 = self._check_lr1_from_table()
    
    def generate_from_grammar(self):
        """方式c: 从文法自动构造DFA并生成分析表"""
        if not self.grammar:
            print("错误：未设置文法")
            return False
        
        print("正在构造LR(1)项目集规范族...")
        self.items = createItems(self.grammar)
        print(f"构造完成，共 {len(self.items)} 个项目集")
        
        print("正在生成LR(1)分析表...")
        self.analysis_table = createLR_sheeet(self.items, self.grammar)
        print(f"分析表生成完成，共 {len(self.analysis_table)} 个表项")
        
        # 优先使用 LR1.createLR_sheeet 在构表阶段收集到的精确冲突信息
        from LR1 import sheet_conflicts_detail as _latest_conflicts
        if _latest_conflicts:
            self.is_lr1 = False
            # 拷贝一份，避免后续被其它调用覆盖
            self.conflicts = list(_latest_conflicts)
        else:
            # 回退到基于分析表的冲突检查（兼容旧数据 / 方式a、b）
            self.is_lr1 = self._check_lr1_from_table()
        
        if self.is_lr1:
            print("[OK] 该文法是LR(1)文法")
        else:
            if not getattr(self, 'conflicts', None):
                # 如果上面没填充冲突列表，就用表检查结果
                self.conflicts = list(getattr(self, 'conflicts', []))
            print("[ERROR] 该文法不是LR(1)文法，存在冲突：")
            for conflict in self.conflicts:
                print(f"  {conflict}")
        
        return True
    
    def _check_lr1_from_table(self):
        """检查分析表是否存在冲突（判断是否为LR(1)文法）
        
        正确区分ACTION表（终结符：移进/归约/接受）和GOTO表（非终结符：状态转移）
        仅在同一表内检查冲突：
        - ACTION表：移进-归约冲突、归约-归约冲突
        - GOTO表：同一状态+非终结符对应多个目标状态
        """
        if not self.analysis_table:
            return True
        
        self.conflicts = []
        
        # 收集所有终结符和非终结符（从文法中获取）
        terminals = set()
        non_terminals = set()
        if self.grammar:
            for left, right in self.grammar:
                non_terminals.add(left)
                for symbol in right:
                    if symbol not in ['none', 'ε'] and not symbol.startswith('·'):
                        # 判断是终结符还是非终结符
                        # 简单判断：如果不在非终结符集合中，且不是数字状态，则可能是终结符
                        if symbol not in non_terminals and not symbol.isdigit():
                            terminals.add(symbol)
        
        # 分离ACTION表和GOTO表
        action_table = {}  # 终结符 -> 动作
        goto_table = {}    # 非终结符 -> 状态
        
        for key, value in self.analysis_table.items():
            if '->' not in key:
                continue
            state, symbol = key.split('->', 1)
            
            # 判断是ACTION还是GOTO
            # 如果value是数字（纯数字字符串），通常是GOTO；如果是's'、'r'、'acc'开头，是ACTION
            if isinstance(value, str) and (value.startswith('s') or value.startswith('r') or value == 'acc'):
                # ACTION表项
                action_key = f"{state}->{symbol}"
                if action_key in action_table:
                    # ACTION表冲突：移进-归约或归约-归约
                    conflict_type = "移进-归约冲突" if (action_table[action_key].startswith('s') and value.startswith('r')) or \
                                                      (action_table[action_key].startswith('r') and value.startswith('s')) else "归约-归约冲突"
                    conflict_info = f"ACTION表冲突（{conflict_type}）：状态 {state}，符号 '{symbol}' - {action_table[action_key]} 和 {value}"
                    self.conflicts.append(conflict_info)
                else:
                    action_table[action_key] = value
            elif isinstance(value, (str, int)) and (str(value).isdigit() or value.isdigit() if isinstance(value, str) else True):
                # GOTO表项（纯数字状态）
                goto_key = f"{state}->{symbol}"
                if goto_key in goto_table:
                    # GOTO表冲突：同一状态+非终结符对应多个目标状态
                    conflict_info = f"GOTO表冲突：状态 {state}，非终结符 '{symbol}' - {goto_table[goto_key]} 和 {value}"
                    self.conflicts.append(conflict_info)
                else:
                    goto_table[goto_key] = value
        
        return len(self.conflicts) == 0
    
    def analyze(self, input_string, show_process=True):
        """对输入串进行语法分析
        Args:
            input_string: 输入串，可以是token列表或字符串
            show_process: 是否显示分析过程
        
        Returns:
            (success, process, errors): (是否成功, 分析过程, 错误信息)
        """
        if not self.analysis_table:
            return False, [], ["错误：未设置分析表"]
        
        # 如果输入是字符串，需要先进行词法分析
        if isinstance(input_string, str):
            # 尝试使用外部词法分析器，如果失败则使用内置的简单词法分析器
            try:
                from extract_word import parseString
                tokens, errors = parseString(input_string)
                if errors:
                    return False, [], errors
                # 转换为token符号列表
                token_list = [token[0] for token in tokens]
            except ImportError:
                # 使用内置的简单词法分析器
                token_list = self._simple_lexical_analysis(input_string)
                if not token_list:
                    return False, [], ["词法分析失败：无法识别输入串中的符号"]
        else:
            token_list = input_string
        
        # 边界检查：确保token_list不为空
        if not token_list:
            return False, [], ["错误：输入串为空，无法进行语法分析"]
        
        # 添加结束符
        if token_list[-1] != '#':
            token_list.append('#')
        
        # 初始化
        state_stack = ['0']  # 状态栈
        symbol_stack = ['#']  # 符号栈
        input_list = token_list[:]  # 输入串
        process = []  # 分析过程
        step = 0
        
        if show_process:
            print("\n" + "="*80)
            print("LR(1)语法分析过程")
            print("="*80)
            print(f"{'步骤':<6} {'状态栈':<25} {'符号栈':<25} {'输入串':<25} {'动作':<20}")
            print("-"*80)
        
        # 开始分析
        while True:
            step += 1
            # 边界检查：确保状态栈不为空
            if not state_stack:
                error_details = []
                error_details.append("语法错误：状态栈为空")
                error_details.append("   - 这通常表示输入串存在严重的语法错误")
                error_msg = '\n'.join(error_details)
                if show_process:
                    print(f"{step:<6} {'空':<25} {'空':<25} {'空':<25} {'错误':<20}")
                return False, process, [error_msg]
            
            current_state = state_stack[-1]
            current_input = input_list[0] if input_list else '#'
            
            # 构造分析表键
            table_key = f"{current_state}->{current_input}"
            
            # 记录当前状态
            state_str = ' '.join(state_stack)
            symbol_str = ' '.join(symbol_stack)
            input_str = ' '.join(input_list)
            
            if table_key not in self.analysis_table:
                # 错误：分析表中没有对应项
                # 收集当前状态下所有可能的符号（从分析表中查找）
                expected_symbols = []
                for key in self.analysis_table.keys():
                    state, symbol = key.split('->')
                    if state == current_state:
                        expected_symbols.append(symbol)
                
                # 构建详细的错误信息
                error_details = []
                error_details.append(f"语法错误：在状态 {current_state} 遇到意外的符号 '{current_input}'")
                error_details.append("")
                error_details.append(f"错误位置：")
                error_details.append(f"   - 当前状态：{current_state}")
                error_details.append(f"   - 当前符号：'{current_input}'")
                error_details.append(f"   - 状态栈：{' '.join(state_stack)}")
                error_details.append(f"   - 符号栈：{' '.join(symbol_stack)}")
                error_details.append(f"   - 剩余输入：{' '.join(input_list)}")
                error_details.append("")
                
                if expected_symbols:
                    expected_symbols_str = ', '.join([f"'{s}'" for s in sorted(set(expected_symbols))])
                    error_details.append(f"期望的符号：{expected_symbols_str}")
                    error_details.append("")
                
                # 提供可能的原因和建议
                error_details.append("可能的原因：")
                if current_input not in ['id', 'n', '+', '-', '*', '/', '%', '(', ')', '#']:
                    error_details.append("   1. 词法分析错误：符号 '" + current_input + "' 可能不是有效的token")
                    error_details.append("   2. 输入格式错误：请检查输入串的格式是否正确")
                else:
                    error_details.append("   1. 语法错误：在当前状态下，该符号不符合文法规则")
                    error_details.append("   2. 缺少必要的符号：可能缺少运算符、括号或其他符号")
                
                error_details.append("   3. 输入串格式问题：请检查输入串是否符合文法的要求")
                error_details.append("")
                error_details.append("建议：")
                error_details.append("   - 检查输入串是否正确（例如：使用 'id' 而不是 'i'）")
                error_details.append("   - 确认输入串符合文法的产生式规则")
                error_details.append("   - 查看分析表，了解当前状态下允许的符号")
                
                error_msg = '\n'.join(error_details)
                
                if show_process:
                    print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {'错误':<20}")
                return False, process, [error_msg]
            
            action = self.analysis_table[table_key]
            
            if action == 'acc':
                # 接受
                if show_process:
                    print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {'接受':<20}")
                process.append({
                    'step': step,
                    'state_stack': state_stack[:],
                    'symbol_stack': symbol_stack[:],
                    'input': input_list[:],
                    'action': '接受'
                })
                return True, process, []
            
            elif action[0] == 's':
                # 移进
                next_state = action[1:]
                state_stack.append(next_state)
                symbol_stack.append(current_input)
                input_list.pop(0)
                action_str = f"移进，转到状态 {next_state}"
                if show_process:
                    print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {action_str:<20}")
                process.append({
                    'step': step,
                    'state_stack': state_stack[:],
                    'symbol_stack': symbol_stack[:],
                    'input': input_list[:],
                    'action': action_str
                })
            
            elif action[0] == 'r':
                # 归约
                try:
                    prod_index = int(action[1:])
                except (ValueError, IndexError):
                    error_details = []
                    error_details.append("语法错误：归约动作格式错误")
                    error_details.append(f"   - 动作：{action}")
                    error_msg = '\n'.join(error_details)
                    if show_process:
                        print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {'错误':<20}")
                    return False, process, [error_msg]
                
                # 边界检查：确保产生式索引有效
                if prod_index < 0 or prod_index >= len(self.grammar):
                    error_details = []
                    error_details.append("语法错误：产生式索引超出范围")
                    error_details.append(f"   - 归约动作：r{prod_index}")
                    error_details.append(f"   - 产生式索引：{prod_index}")
                    error_details.append(f"   - 文法产生式数量：{len(self.grammar)}")
                    error_msg = '\n'.join(error_details)
                    if show_process:
                        print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {'错误':<20}")
                    return False, process, [error_msg]
                
                if prod_index < len(self.grammar):
                    left, right = self.grammar[prod_index]
                    print(f"[DEBUG] 归约操作: 规则 {prod_index} = {left} -> {right}")
                    
                    # 处理空产生式
                    if right == ['none']:
                        print(f"[DEBUG] 检测到空产生式，不弹出任何状态/符号")
                        right = []
                    else:
                        print(f"[DEBUG] 需要弹出 {len(right)} 个状态/符号")
                    
                    print(f"[DEBUG] 归约前状态栈: {state_stack}")
                    print(f"[DEBUG] 归约前符号栈: {symbol_stack}")
                    
                    # 从栈中弹出
                    for _ in range(len(right)):
                        if state_stack:
                            state_stack.pop()
                        if symbol_stack:
                            symbol_stack.pop()
                    
                    print(f"[DEBUG] 弹出后状态栈: {state_stack}")
                    print(f"[DEBUG] 弹出后符号栈: {symbol_stack}")
                    
                    # 查找GOTO
                    if state_stack:
                        goto_key = f"{state_stack[-1]}->{left}"
                        if goto_key in self.analysis_table:
                            goto_state = self.analysis_table[goto_key]
                            state_stack.append(goto_state)
                            symbol_stack.append(left)
                            action_str = f"归约：{left} -> {' '.join(right) if right else 'ε'}，转到状态 {goto_state}"
                        else:
                            error_details = []
                            error_details.append(f"语法错误：GOTO表中无对应项")
                            error_details.append("")
                            error_details.append(f"错误信息：")
                            error_details.append(f"   - 归约后状态：{state_stack[-1] if state_stack else '空'}")
                            error_details.append(f"   - 归约产生式：{left} -> {' '.join(right) if right else 'ε'}")
                            error_details.append(f"   - GOTO键：{goto_key}")
                            error_details.append("")
                            error_details.append("可能的原因：")
                            error_details.append("   1. 分析表不完整或存在错误")
                            error_details.append("   2. 文法定义与分析表不匹配")
                            error_msg = '\n'.join(error_details)
                            if show_process:
                                print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {'错误':<20}")
                            return False, process, [error_msg]
                    else:
                        error_details = []
                        error_details.append("语法错误：状态栈为空")
                        error_details.append("")
                        error_details.append("错误信息：")
                        error_details.append("   - 在归约操作时，状态栈已为空")
                        error_details.append("   - 这通常表示输入串存在严重的语法错误")
                        error_details.append("")
                        error_details.append("建议：")
                        error_details.append("   - 检查输入串是否完整")
                        error_details.append("   - 确认输入串是否符合文法的基本结构")
                        error_msg = '\n'.join(error_details)
                        if show_process:
                            print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {'错误':<20}")
                        return False, process, [error_msg]
                    
                    if show_process:
                        print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {action_str:<20}")
                    process.append({
                        'step': step,
                        'state_stack': state_stack[:],
                        'symbol_stack': symbol_stack[:],
                        'input': input_list[:],
                        'action': action_str
                    })
                else:
                    error_details = []
                    error_details.append(f"语法错误：产生式索引超出范围")
                    error_details.append("")
                    error_details.append(f"错误信息：")
                    error_details.append(f"   - 归约动作：r{prod_index}")
                    error_details.append(f"   - 产生式索引：{prod_index}")
                    error_details.append(f"   - 文法产生式数量：{len(self.grammar)}")
                    error_details.append("")
                    error_details.append("可能的原因：")
                    error_details.append("   1. 分析表与文法不匹配")
                    error_details.append("   2. 分析表数据损坏或格式错误")
                    error_msg = '\n'.join(error_details)
                    if show_process:
                        print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {'错误':<20}")
                    return False, process, [error_msg]
            
            else:
                # 其他动作（可能是GOTO）
                state_stack.append(action)
                symbol_stack.append(current_input)
                input_list.pop(0)
                action_str = f"GOTO状态 {action}"
                if show_process:
                    print(f"{step:<6} {state_str:<25} {symbol_str:<25} {input_str:<25} {action_str:<20}")
                process.append({
                    'step': step,
                    'state_stack': state_stack[:],
                    'symbol_stack': symbol_stack[:],
                    'input': input_list[:],
                    'action': action_str
                })
            
            # 防止无限循环
            if step > 1000:
                error_msg = "语法分析超时，可能存在无限循环"
                return False, process, [error_msg]
    
    def print_analysis_table(self):
        """打印分析表（区分ACTION表和GOTO表）"""
        if not self.analysis_table:
            print("分析表为空")
            return
        
        # 收集所有状态和符号
        states = set()
        action_symbols = set()  # ACTION表符号（终结符）
        goto_symbols = set()    # GOTO表符号（非终结符）
        
        for key in self.analysis_table.keys():
            if '->' not in key:
                continue
            state, symbol = key.split('->', 1)
            states.add(state)
            value = self.analysis_table[key]
            # 判断是ACTION还是GOTO
            if isinstance(value, str) and (value.startswith('s') or value.startswith('r') or value == 'acc'):
                action_symbols.add(symbol)
            elif isinstance(value, (str, int)) and (str(value).isdigit() or (isinstance(value, str) and value.isdigit())):
                goto_symbols.add(symbol)
        
        states = sorted(states, key=lambda x: int(x) if x.isdigit() else 999)
        action_symbols = sorted(action_symbols)
        goto_symbols = sorted(goto_symbols)
        
        # 打印ACTION表
        if action_symbols:
            print("\n" + "="*80)
            print("ACTION表（动作表）")
            print("="*80)
            print(f"{'状态':<10}", end='')
            for symbol in action_symbols:
                print(f"{symbol:<12}", end='')
            print()
            print("-"*80)
            
            for state in states:
                print(f"{state:<10}", end='')
                for symbol in action_symbols:
                    key = f"{state}->{symbol}"
                    if key in self.analysis_table:
                        value = str(self.analysis_table[key])
                        print(f"{value:<12}", end='')
                    else:
                        print(f"{'':<12}", end='')
                print()
        
        # 打印GOTO表
        if goto_symbols:
            print("\n" + "="*80)
            print("GOTO表（转移表）")
            print("="*80)
            print(f"{'状态':<10}", end='')
            for symbol in goto_symbols:
                print(f"{symbol:<12}", end='')
            print()
            print("-"*80)
            
            for state in states:
                print(f"{state:<10}", end='')
                for symbol in goto_symbols:
                    key = f"{state}->{symbol}"
                    if key in self.analysis_table:
                        value = str(self.analysis_table[key])
                        print(f"{value:<12}", end='')
                    else:
                        print(f"{'':<12}", end='')
                print()
    
    def print_items(self):
        """打印项目集规范族"""
        if not self.items:
            print("项目集规范族为空")
            return
        
        print("\n" + "="*80)
        print("LR(1)项目集规范族")
        print("="*80)
        for i, item_set in enumerate(self.items):
            print(f"\n项目集 I{i}:")
            for left, right, lookahead in item_set:
                right_str = ' '.join(right)
                print(f"  {left} -> {right_str}, {lookahead}")
    
    def save_to_file(self, filename_prefix='lr1_data'):
        """保存分析表和项目集到文件
        
        Args:
            filename_prefix: 文件名前缀
        """
        import os
        try:
            # 确保data目录存在
            data_dir = 'data'
            if not os.path.exists(data_dir):
                os.makedirs(data_dir, exist_ok=True)
            
            # 保存为pickle格式（保持兼容性）
            pickle.dump(self.items, open(f'{data_dir}/{filename_prefix}_items.pkl', 'wb'))
            pickle.dump((self.grammar, self.analysis_table), open(f'{data_dir}/{filename_prefix}_table.pkl', 'wb'))
            print(f"数据已保存到 {data_dir}/{filename_prefix}_items.pkl 和 {data_dir}/{filename_prefix}_table.pkl")
        except PermissionError:
            print(f"保存失败: 没有权限写入文件，请检查文件权限")
        except Exception as e:
            print(f"保存失败: {e}")
    
    def load_from_file(self, filename_prefix='lr1_data'):
        """从文件加载分析表和项目集"""
        try:
            self.items = pickle.load(open(f'data/{filename_prefix}_items.pkl', 'rb'))
            self.grammar, self.analysis_table = pickle.load(open(f'data/{filename_prefix}_table.pkl', 'rb'))
            self.is_lr1 = self._check_lr1_from_table()
            print(f"数据已从文件加载")
            return True
        except Exception as e:
            print(f"加载失败: {e}")
            return False


def demo():
    """演示程序"""
    print("="*80)
    print("LR(1)语法分析程序演示")
    print("="*80)
    
    analyzer = LR1Analyzer()
    
    # 示例文法：简单算术表达式
    # S' -> E
    # E -> E + T
    # E -> T
    # T -> T * F
    # T -> F
    # F -> (E)
    # F -> id
    grammar = [
        ('S_', ['E']),
        ('E', ['E', '+', 'T']),
        ('E', ['T']),
        ('T', ['T', '*', 'F']),
        ('T', ['F']),
        ('F', ['(', 'E', ')']),
        ('F', ['id']),
    ]
    
    print("\n方式c: 从文法自动构造DFA并生成分析表")
    analyzer.set_grammar(grammar)
    analyzer.generate_from_grammar()
    
    # 打印项目集规范族
    analyzer.print_items()
    
    # 打印分析表
    analyzer.print_analysis_table()
    
    # 测试分析
    print("\n测试1: 分析输入串 'id + id * id'")
    success, process, errors = analyzer.analyze(['id', '+', 'id', '*', 'id'])
    
    if success:
        print("\n✓ 分析成功：该串是文法的句子")
    else:
        print("\n✗ 分析失败：")
        for error in errors:
            print(f"  {error}")
    
    print("\n测试2: 分析输入串 'id + + id'")
    success, process, errors = analyzer.analyze(['id', '+', '+', 'id'])
    
    if success:
        print("\n✓ 分析成功：该串是文法的句子")
    else:
        print("\n✗ 分析失败：")
        for error in errors:
            print(f"  {error}")


if __name__ == '__main__':
    demo()

