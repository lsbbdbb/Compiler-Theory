# -*- coding: utf-8 -*-
"""
LR(1)分析表和项目集文件生成工具

功能：
1. 从文法生成分析表和项目集文件（用于方式a和方式b）
2. 验证现有文件的格式
3. 查看文件内容
"""

import pickle
import os
from LR1_analyzer import LR1Analyzer


def generate_files_from_grammar(grammar, filename_prefix='my_lr1', output_dir='data'):
    """从文法生成分析表和项目集文件
    
    Args:
        grammar: 文法列表
        filename_prefix: 文件名前缀
        output_dir: 输出目录
    """
    print(f"正在从文法生成文件...")
    print(f"文法: {grammar}")
    
    # 创建分析器
    analyzer = LR1Analyzer()
    analyzer.set_grammar(grammar)
    
    # 生成分析表和项目集
    success = analyzer.generate_from_grammar()
    if not success:
        print("生成失败！")
        return False
    
    # 确保输出目录存在
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
        # 保存文件
        items_file = os.path.join(output_dir, f'{filename_prefix}_items.pkl')
        table_file = os.path.join(output_dir, f'{filename_prefix}_table.pkl')
        
        try:
            # 保存项目集（用于方式b）
            with open(items_file, 'wb') as f:
                pickle.dump(analyzer.items, f)
            print(f"[OK] 项目集已保存到: {items_file}")
            
            # 保存分析表（用于方式a）
            with open(table_file, 'wb') as f:
                pickle.dump((analyzer.grammar, analyzer.analysis_table), f)
            print(f"[OK] 分析表已保存到: {table_file}")
        
        # 显示统计信息
        print(f"\n统计信息:")
        print(f"  - 项目集数量: {len(analyzer.items)}")
        print(f"  - 分析表项数量: {len(analyzer.analysis_table)}")
        print(f"  - 是否为LR(1)文法: {'是' if analyzer.is_lr1 else '否'}")
        
        if not analyzer.is_lr1:
            print(f"  - 冲突数量: {len(analyzer.conflicts)}")
            for conflict in analyzer.conflicts:
                print(f"    • {conflict}")
        
        return True
        
    except Exception as e:
        print(f"保存文件失败: {e}")
        return False


def verify_table_file(filename):
    """验证分析表文件格式（方式a）
    
    Args:
        filename: 文件路径
    """
    print(f"\n验证分析表文件: {filename}")
    try:
        with open(filename, 'rb') as f:
            data = pickle.load(f)
        
        if not isinstance(data, tuple) or len(data) != 2:
            print("[ERROR] 格式错误：文件应包含 (grammar, table) 元组")
            return False
        
        grammar, table = data
        
        if not isinstance(grammar, list):
            print("[ERROR] 格式错误：grammar 应为列表")
            return False
        
        if not isinstance(table, dict):
            print("[ERROR] 格式错误：table 应为字典")
            return False
        
        print(f"[OK] 文件格式正确")
        print(f"  - 文法产生式数量: {len(grammar)}")
        print(f"  - 分析表项数量: {len(table)}")
        
        # 显示前几个表项
        print(f"\n前5个分析表项:")
        for i, (key, value) in enumerate(list(table.items())[:5]):
            print(f"  {key} -> {value}")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] 验证失败: {e}")
        return False


def verify_items_file(filename):
    """验证项目集文件格式（方式b）
    
    Args:
        filename: 文件路径
    """
    print(f"\n验证项目集文件: {filename}")
    try:
        with open(filename, 'rb') as f:
            items = pickle.load(f)
        
        if not isinstance(items, list):
            print("[ERROR] 格式错误：文件应为列表")
            return False
        
        print(f"[OK] 文件格式正确")
        print(f"  - 项目集数量: {len(items)}")
        
        # 显示第一个项目集的内容
        if items:
            print(f"\n第一个项目集 (I0) 的内容:")
            first_set = list(items[0])[:5]  # 只显示前5个项目
            for item in first_set:
                left, right, lookahead = item
                right_str = ' '.join(right)
                print(f"  {left} -> {right_str}, {lookahead}")
            if len(items[0]) > 5:
                print(f"  ... (还有 {len(items[0]) - 5} 个项目)")
        
        return True
        
    except Exception as e:
        print(f"✗ 验证失败: {e}")
        return False


def example_generate_files():
    """示例：生成示例文件"""
    print("="*80)
    print("示例：生成LR(1)分析表和项目集文件")
    print("="*80)
    
    # 示例文法：简单算术表达式
    grammar = [
        ('S_', ['E']),
        ('E', ['E', '+', 'T']),
        ('E', ['T']),
        ('T', ['T', '*', 'F']),
        ('T', ['F']),
        ('F', ['(', 'E', ')']),
        ('F', ['id']),
    ]
    
    # 生成文件
    generate_files_from_grammar(grammar, 'example_lr1', 'data')


def example_verify_existing_files():
    """示例：验证现有文件"""
    print("="*80)
    print("示例：验证现有文件")
    print("="*80)
    
    # 验证分析表文件
    table_files = [
        'data/all_sheetLR1.pkl',
        'data/all_sheetLR14.pkl',
        'data/example_lr1_table.pkl',
    ]
    
    for filename in table_files:
        if os.path.exists(filename):
            verify_table_file(filename)
        else:
            print(f"\n文件不存在: {filename}")
    
    # 验证项目集文件
    items_files = [
        'data/all_LR1_items.pkl',
        'data/all_LR1_items4.pkl',
        'data/example_lr1_items.pkl',
    ]
    
    for filename in items_files:
        if os.path.exists(filename):
            verify_items_file(filename)
        else:
            print(f"\n文件不存在: {filename}")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == 'generate':
            # 生成文件
            example_generate_files()
        elif command == 'verify':
            # 验证文件
            example_verify_existing_files()
        elif command == 'both':
            # 生成并验证
            example_generate_files()
            example_verify_existing_files()
        else:
            print("用法:")
            print("  python generate_lr1_files.py generate  # 生成示例文件")
            print("  python generate_lr1_files.py verify    # 验证现有文件")
            print("  python generate_lr1_files.py both      # 生成并验证")
    else:
        # 默认：生成示例文件
        example_generate_files()
        print("\n" + "="*80)
        print("提示：使用以下命令验证文件")
        print("  python generate_lr1_files.py verify")
        print("="*80)

