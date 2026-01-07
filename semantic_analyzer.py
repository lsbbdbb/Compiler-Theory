# -*- coding: utf-8 -*-
"""
语义分析器 - 符号表管理、作用域管理、类型检查
"""


class SymbolEntry:
    """符号表项"""
    def __init__(self, name, symbol_type, scope, line=0, col=0):
        self.name = name  # 符号名称
        self.type = symbol_type  # 类型：int, float, char
        self.scope = scope  # 作用域：'global' 或函数名
        self.line = line  # 行号
        self.col = col  # 列号
        self.defined = True  # 是否已定义
    
    def __repr__(self):
        return f"Symbol({self.name}, {self.type}, {self.scope}, {self.line}:{self.col})"


class SemanticAnalyzer:
    """语义分析器"""
    
    def __init__(self):
        # 符号表：{name: SymbolEntry}
        self.symbol_table = {}
        # 作用域栈：['global', 'func1', ...]
        self.scope_stack = ['global']
        # 错误列表
        self.errors = []
        # 当前处理的变量类型（用于变量声明）
        self.current_var_type = None
        # 表达式类型栈（用于类型检查）
        self.type_stack = []
    
    def enter_scope(self, scope_name):
        """进入新的作用域"""
        self.scope_stack.append(scope_name)
    
    def exit_scope(self):
        """退出当前作用域"""
        if len(self.scope_stack) > 1:
            scope = self.scope_stack.pop()
            # 删除该作用域的所有符号
            to_remove = [name for name, entry in self.symbol_table.items() 
                        if entry.scope == scope]
            for name in to_remove:
                del self.symbol_table[name]
    
    def get_current_scope(self):
        """获取当前作用域"""
        return self.scope_stack[-1]
    
    def declare_variable(self, name, var_type, line=0, col=0):
        """声明变量
        
        Args:
            name: 变量名
            var_type: 变量类型（int, float, char）
            line: 行号
            col: 列号
        
        Returns:
            bool: 是否成功（如果重复定义则返回False）
        """
        current_scope = self.get_current_scope()
        
        # 检查是否在当前作用域重复定义
        if name in self.symbol_table:
            entry = self.symbol_table[name]
            if entry.scope == current_scope:
                self.errors.append(
                    f"语义错误：变量 '{name}' 在作用域 '{current_scope}' 中重复定义 "
                    f"(行 {line}, 列 {col})"
                )
                return False
        
        # 添加到符号表
        self.symbol_table[name] = SymbolEntry(name, var_type, current_scope, line, col)
        return True
    
    def use_variable(self, name, line=0, col=0):
        """使用变量（检查是否定义）
        
        Args:
            name: 变量名
            line: 行号
            col: 列号
        
        Returns:
            SymbolEntry or None: 如果找到返回符号表项，否则返回None
        """
        # 从当前作用域向上查找
        for scope in reversed(self.scope_stack):
            # 查找该作用域中的符号
            for entry_name, entry in self.symbol_table.items():
                if entry_name == name and entry.scope == scope:
                    return entry
        
        # 未找到
        self.errors.append(
            f"语义错误：变量 '{name}' 未定义 (行 {line}, 列 {col})"
        )
        return None
    
    def check_type_compatible(self, type1, type2, operator='+'):
        """检查两个类型是否兼容
        
        Args:
            type1: 类型1
            type2: 类型2
            operator: 运算符
        
        Returns:
            tuple: (是否兼容, 结果类型)
        """
        # 类型兼容规则
        type_hierarchy = {
            'char': 1,
            'int': 2,
            'float': 3
        }
        
        if type1 not in type_hierarchy or type2 not in type_hierarchy:
            return False, None
        
        # 相同类型
        if type1 == type2:
            return True, type1
        
        # 不同类型：返回更高层次的类型
        if type_hierarchy[type1] > type_hierarchy[type2]:
            return True, type1
        else:
            return True, type2
    
    def check_assignment(self, left_type, right_type, line=0, col=0):
        """检查赋值语句类型匹配
        
        Args:
            left_type: 左值类型
            right_type: 右值类型
            line: 行号
            col: 列号
        
        Returns:
            bool: 是否匹配
        """
        if left_type is None or right_type is None:
            return False
        
        # 允许的类型转换
        compatible_types = {
            'int': ['int', 'char'],
            'float': ['int', 'float', 'char'],
            'char': ['char']
        }
        
        if left_type in compatible_types:
            if right_type in compatible_types[left_type]:
                return True
        
        # 类型不匹配
        self.errors.append(
            f"语义错误：类型不匹配，无法将 '{right_type}' 赋值给 '{left_type}' 类型变量 "
            f"(行 {line}, 列 {col})"
        )
        return False
    
    def push_type(self, var_type):
        """将类型压入类型栈"""
        self.type_stack.append(var_type)
    
    def pop_type(self):
        """从类型栈弹出类型"""
        if self.type_stack:
            return self.type_stack.pop()
        return None
    
    def get_errors(self):
        """获取所有错误"""
        return self.errors
    
    def clear_errors(self):
        """清除所有错误"""
        self.errors = []
    
    def get_symbol_table(self):
        """获取符号表"""
        return self.symbol_table.copy()
    
    def reset(self):
        """重置分析器"""
        self.symbol_table = {}
        self.scope_stack = ['global']
        self.errors = []
        self.current_var_type = None
        self.type_stack = []

