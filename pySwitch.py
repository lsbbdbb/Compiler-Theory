# -*- coding: utf-8 -*-
"""
Python switch-case 语法糖实现
用于 extract_word.py 中的词法分析状态机
"""

class switch:
    """switch-case 语法糖类
    
    用法：
        for case in switch(value):
            if case(0):
                # 处理 value == 0
            elif case(1):
                # 处理 value == 1
            elif case(2):
                # 处理 value == 2
    """
    
    def __init__(self, value):
        self.value = value
        self.found = False
    
    def __iter__(self):
        return self
    
    def __next__(self):
        if not self.found:
            self.found = True
            return self
        raise StopIteration
    
    def __call__(self, *args):
        """检查是否匹配某个值"""
        if self.value in args:
            return True
        return False

