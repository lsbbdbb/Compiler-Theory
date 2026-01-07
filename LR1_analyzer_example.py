# -*- coding: utf-8 -*-
"""
LR(1)语法分析程序使用示例
演示三种输入方式的使用
"""

from LR1_analyzer import LR1Analyzer


def example_method_a():
    """方式a: 直接输入LR(1)分析表"""
    print("\n" + "="*80)
    print("方式a: 直接输入LR(1)分析表")
    print("="*80)
    
    analyzer = LR1Analyzer()
    
    # 直接设置分析表（示例）
    analysis_table = {
        '0->id': 's5',
        '0->(': 's4',
        '1->+': 's6',
        '1->#': 'acc',
        '2->+': 'r2',
        '2->*': 's7',
        '2->)': 'r2',
        '2->#': 'r2',
        # ... 更多表项
    }
    
    analyzer.set_analysis_table(analysis_table)
    
    if analyzer.is_lr1:
        print("✓ 该分析表对应的文法是LR(1)文法")
    else:
        print("✗ 该分析表存在冲突，不是LR(1)文法")
        for conflict in analyzer.conflicts:
            print(f"  {conflict}")


def example_method_b():
    """方式b: 输入项目集规范族，自动生成分析表"""
    print("\n" + "="*80)
    print("方式b: 输入项目集规范族，自动生成分析表")
    print("="*80)
    
    analyzer = LR1Analyzer()
    
    # 设置文法
    grammar = [
        ('S_', ['E']),
        ('E', ['E', '+', 'T']),
        ('E', ['T']),
        ('T', ['T', '*', 'F']),
        ('T', ['F']),
        ('F', ['(', 'E', ')']),
        ('F', ['id']),
    ]
    analyzer.set_grammar(grammar)
    
    # 从文件加载项目集（如果已存在）
    # analyzer.load_from_file('lr1_data')
    
    # 或者手动设置项目集
    from LR1 import createItems
    items = createItems(grammar)
    analyzer.set_items_and_generate_table(items)
    
    print(f"项目集数量: {len(items)}")
    print(f"分析表项数量: {len(analyzer.analysis_table)}")
    
    if analyzer.is_lr1:
        print("✓ 该文法是LR(1)文法")
    else:
        print("✗ 该文法不是LR(1)文法")


def example_method_c():
    """方式c: 输入文法，自动构造DFA并生成分析表"""
    print("\n" + "="*80)
    print("方式c: 输入文法，自动构造DFA并生成分析表")
    print("="*80)
    
    analyzer = LR1Analyzer()
    
    # 设置文法
    grammar = [
        ('S_', ['E']),
        ('E', ['E', '+', 'T']),
        ('E', ['T']),
        ('T', ['T', '*', 'F']),
        ('T', ['F']),
        ('F', ['(', 'E', ')']),
        ('F', ['id']),
    ]
    
    analyzer.set_grammar(grammar)
    analyzer.generate_from_grammar()
    
    # 打印项目集规范族
    analyzer.print_items()
    
    # 打印分析表
    analyzer.print_analysis_table()
    
    # 保存到文件
    analyzer.save_to_file('example_lr1')
    
    return analyzer


def example_analyze_strings():
    """示例：分析不同的输入串"""
    print("\n" + "="*80)
    print("示例：分析不同的输入串")
    print("="*80)
    
    analyzer = LR1Analyzer()
    
    # 设置文法
    grammar = [
        ('S_', ['E']),
        ('E', ['E', '+', 'T']),
        ('E', ['T']),
        ('T', ['T', '*', 'F']),
        ('T', ['F']),
        ('F', ['(', 'E', ')']),
        ('F', ['id']),
    ]
    
    analyzer.set_grammar(grammar)
    analyzer.generate_from_grammar()
    
    # 测试用例
    test_cases = [
        (['id'], "单个标识符"),
        (['id', '+', 'id'], "简单加法"),
        (['id', '*', 'id'], "简单乘法"),
        (['id', '+', 'id', '*', 'id'], "混合运算"),
        (['(', 'id', '+', 'id', ')', '*', 'id'], "带括号的表达式"),
        (['id', '+', '+', 'id'], "错误：连续运算符"),
        (['id', '+'], "错误：缺少操作数"),
    ]
    
    for tokens, description in test_cases:
        print(f"\n测试: {description}")
        print(f"输入串: {' '.join(tokens)}")
        success, process, errors = analyzer.analyze(tokens, show_process=False)
        
        if success:
            print(f"✓ 分析成功：该串是文法的句子（共 {len(process)} 步）")
        else:
            print(f"✗ 分析失败：")
            for error in errors:
                print(f"  {error}")


def example_check_lr1_grammar():
    """示例：检查是否为LR(1)文法"""
    print("\n" + "="*80)
    print("示例：检查是否为LR(1)文法")
    print("="*80)
    
    # 测试文法1：LR(1)文法
    print("\n测试文法1：简单算术表达式（LR(1)文法）")
    grammar1 = [
        ('S_', ['E']),
        ('E', ['E', '+', 'T']),
        ('E', ['T']),
        ('T', ['T', '*', 'F']),
        ('T', ['F']),
        ('F', ['(', 'E', ')']),
        ('F', ['id']),
    ]
    
    analyzer1 = LR1Analyzer()
    analyzer1.set_grammar(grammar1)
    analyzer1.generate_from_grammar()
    
    if analyzer1.is_lr1:
        print("✓ 该文法是LR(1)文法")
    else:
        print("✗ 该文法不是LR(1)文法")
        for conflict in analyzer1.conflicts:
            print(f"  冲突: {conflict}")


if __name__ == '__main__':
    # 运行各种示例
    example_method_c()
    example_analyze_strings()
    example_check_lr1_grammar()

