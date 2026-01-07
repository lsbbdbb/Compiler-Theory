'''
自底向上 分析器
'''

import copy
from utils import getFirst, getFirstSet
from extract_word import parseString


def get_FirstSet_full(grammar, first,  sigs):
    '''

    :param first:
    :param sigs:
    :return:
    '''
    rr = []
    for s in sigs:
        if not s[0].isupper():
            rr.append(s)
            break
        fs = getFirstSet(grammar, first, s)[0]
        rr += fs
        if 'none' not in fs:
            break
        else:
            rr.remove('none')
    return list(set(rr))

def closeure(I: list, Gramar: list):
    '''
    计算制定项目集的闭包
    :param I:  给定项目集  [[('X',['E'->'A'], a)], ...]
    :param Gramar:  给定文法
    :return:  返回项目集闭包
    '''

    J = I[:] #deep copy
    first = getFirst(Gramar)
    while True:
        fg = False
        for l, r, c in J:
            idx = list(r).index('.')
            if idx < len(r) - 1 and r[idx+1][0].isupper():  # A -> * . B * 形式
                for lg, rg in Gramar:
                    fs = get_FirstSet_full(Gramar, first, r[idx+2:]+[c])   #  求First(后面的* 后接着c）
                    for b in fs:
                        # 处理空产生式：如果rg是['none']，则项目右部应该只有点
                        if rg == ['none']:
                            new_item = (lg, ['.'], b)
                        else:
                            new_item = (lg, ['.']+rg, b)
                        if lg == r[idx+1] and new_item not in J:
                            fg = True
                            J.append(new_item)
        if not fg:
            break
    return J

def moveDot(item: tuple, step = 1):
    '''
    点往后移动step格， 默认一格
    :param item: 项目集的一个元素 Tuple
    :param step: 移动步数
    :return: 移动后的item，无法移动则返回None
    '''
    copy_item = copy.deepcopy(item)
    l, r, c = copy_item
    try:
        idx = r.index('.')
    except ValueError:
        return None  # 无·的item，返回None
    
    # 仅当·可以移动时才处理，否则返回None（避免报错）
    if idx < len(r) - step:
        r.remove('.')
        r.insert(idx+1, '.')
        return (l, r, c)
    else:
        # 无法移动时返回None，而非打印报错（空产生式的['.']无法移动）
        return None

def get_full_sig(grammar: list):
    '''
    获取文法中所有符号
    :param grammar:  文法 list
    :return:  文法中所有非终结符和终结符
    '''
    l_sigs = [l for l ,r in grammar]  # 文法左侧所有符号
    r_sigs = [] # 文法右侧所有符号
    for _, rs in grammar:
        for rr in rs:
            r_sigs.append(rr)
    res = list(set(l_sigs + r_sigs))

    return res

def goto(I: list, X: str, Grammar: list):
    '''
    计算项目集I 经过X 的后继闭包
    :param I:  给定项目集
    :param X:  给定的后继符号
    :param Grammar:  给定文法
    :return:  返回一个后继项目集闭包
    '''
    J = []
    II = copy.deepcopy(I)
    for l, r, c in II:
        try:
            idx = r.index('.')
        except ValueError:
            continue  # 无·的item，跳过
        
        if idx < len(r) - 1 and r[idx+1] == X: # 找到 A —> * . X *
            t = moveDot((l, r, c))
            if t is not None:  # 过滤无法移动的item（空产生式的['.']）
                J.append(t)
    return closeure(J, Grammar)

def createItems(grammar: list):
    '''
    构建LR(1) 自动机的状态集族
    :param grammar:  注意是增广文法， 开始符只存在一个产生式的左部。
    :return:
    '''

    #获取开始符号
    temp_g = copy.deepcopy(grammar[0])
    l, r = temp_g
    # 处理空产生式：如果r是['none']，则项目右部应该只有点
    if r == ['none']:
        r = ['.']
    else:
        r = ['.'] + r
    temp = closeure([(l, r, '#')], grammar)
    # temp.append('none')
    C = [temp]
    Xs = get_full_sig(grammar)
    # print(Xs)
    while True:
        fg = False
        # print(len(C))
        for item in C:
            for l in Xs:
                # item_= item[0:-1]  # 去除最后一个元素吗最后一个元素代表着
                goto_temp = goto(item, l, grammar)
                # print(l, goto_temp )
                # goto_temp.append(l)
                # print(goto_temp)
                if goto_temp and goto_temp not in C:
                    fg = True
                    C.append(goto_temp)
        if not fg:
            break
    return C

def get_index_of_grammar(grammar: list, v):
    '''
    根据 v 返回v在grammar中的序号（适配空产生式）
    :param grammar: 文法列表
    :param v: 待匹配的(左部, 右部)元组
    :return: 索引，未找到返回None
    '''
    vv = copy.deepcopy(v)
    l, r = vv
    if '.' in r:
        r.remove('.')
    # 处理空产生式：如果移除点后r为空，则应该匹配grammar中的['none']
    if len(r) == 0:
        target_r = ['none']
    else:
        target_r = r
    
    # 遍历查找匹配的产生式
    for idx, (lg, rg) in enumerate(grammar):
        if lg == l and rg == target_r:
            return idx
    return None  # 未找到时返回None，避免报错


"""
最近一次调用 createLR_sheeet 时检测到的冲突信息（供 UI 使用）
每个元素形如：
- "ACTION表冲突（移进-归约冲突）：状态 i，符号 'a' - sX 和 rY"
- "GOTO表冲突：状态 i，非终结符 'E' - 3 和 5"
"""
sheet_conflicts_detail = []


def createLR_sheeet(items, grammar: list):
    '''
    构造LR（1）分析表
    :param items: LR（1）项集族
    :param grammar:
    :return: sheet 字典（仍然保持每个格子只有一个“主动作”），
             但所有潜在冲突会记录到全局 sheet_conflicts_detail 中
    '''
    global sheet_conflicts_detail
    sheet_conflicts_detail = []

    # 先为每个 (state, symbol) 收集所有候选动作，方便后面检测冲突
    cell_actions = {}  # key: "state->symbol"  value: [action1, action2, ...]

    Vt = get_full_sig(grammar)  # 文法所有终结符
    Vt = [v for v in Vt if not v[0].isupper()]
    Vt.append('#')
    copy_items = copy.deepcopy(items)

    for i, item in enumerate(items):
        item_ = copy.deepcopy(item)
        for l, r, c in item:
            # 1) 处理形如 A -> α · a β 或 A -> α · B β 的项目，产生移进 / GOTO
            for idx in range(len(r) - 1):
                if r[idx] == '.':
                    gt = goto(item_, r[idx + 1], grammar)
                    key = f"{i}->{r[idx + 1]}"
                    if not r[idx + 1][0].isupper() and gt in items:  # 形如 A -> * .a *
                        j = items.index(gt)
                        cell_actions.setdefault(key, []).append('s' + str(j))
                    elif r[idx + 1][0].isupper() and gt in items:  # 形如 A -> * .B *
                        j = items.index(gt)
                        cell_actions.setdefault(key, []).append(str(j))

            # 2) 处理形如 A -> α · 的项目，产生归约 / acc
            if r[-1] == '.':  # 形如 A -> * .
                if l == 'S_':
                    key = f"{i}->#"
                    cell_actions.setdefault(key, []).append('acc')
                else:
                    j = get_index_of_grammar(grammar, (l, r))  # 找到规约式在原文法的位置
                    if j is not None:  # 确保找到索引再处理
                        key = f"{i}->{c}"
                        cell_actions.setdefault(key, []).append('r' + str(j))

    # 根据收集到的所有动作，构造最终的 sheet，并生成冲突信息
    sheet = {}
    for key, actions in cell_actions.items():
        state, symbol = key.split('->', 1)

        # 去重：同一个动作可能被多次加入（多个项目产生同一迁移），
        # 这种情况不算冲突，只保留去重后的列表来判断
        unique_actions = []
        for a in actions:
            if a not in unique_actions:
                unique_actions.append(a)

        # 记录主动作：沿用旧逻辑，取第一个“唯一动作”作为真正用于分析的动作
        sheet[key] = unique_actions[0]

        if len(unique_actions) > 1:
            # 判定冲突类型
            # 动作为字符串：'sX'、'rY'、'acc' 或 纯数字状态
            shift_actions = [a for a in unique_actions if isinstance(a, str) and a.startswith('s')]
            reduce_actions = [a for a in unique_actions if isinstance(a, str) and a.startswith('r')]
            goto_actions = [a for a in unique_actions if (isinstance(a, (str, int)) and str(a).isdigit())]

            # ACTION 表冲突（移进-归约 / 归约-归约）
            if len(shift_actions) + len(reduce_actions) >= 2:
                # 至少两个 ACTION，区分具体类型
                if shift_actions and reduce_actions:
                    conflict_type = "移进-归约冲突"
                else:
                    conflict_type = "归约-归约冲突"
                detail = f"ACTION表冲突（{conflict_type}）：状态 {state}，符号 '{symbol}' - " + " 和 ".join(unique_actions)
                sheet_conflicts_detail.append(detail)

            # GOTO 表冲突：同一状态 + 非终结符 对应多个目标状态
            if len(goto_actions) >= 2:
                detail = f"GOTO表冲突：状态 {state}，非终结符 '{symbol}' - " + " 和 ".join(str(a) for a in goto_actions)
                sheet_conflicts_detail.append(detail)

    return sheet

def LR1_analyse(sheet: dict, grammar, s: str):
    '''

    :param sheet:  创建好的LR1分析表
    :param s:  待分析字符串
    :return:
    '''

    token, errors = parseString(s+'#')
    # 如果有词法错误
    if errors:
        print('词法错误！')
        for e in errors:
            print(e)
            return
    # 定义状态栈， 符号栈
    State = ['0']
    sigs = ['#']
    idx = 0 # token 指针
    step = 0
    print("=" * 80)
    print("开始LR(1)分析，输入串:", s)
    print("=" * 80)
    while State and idx < len(token):
        step += 1
        current_state = State[-1]
        current_token = token[idx][0]
        key = current_state+'->'+ current_token
        print(f"\n步骤 {step}:")
        print(f"  状态栈: {State}")
        print(f"  符号栈: {sigs}")
        print(f"  当前输入: {current_token} (剩余: {[t[0] for t in token[idx:]]})")
        print(f"  查找动作: {key}")
        
        if  key in sheet: #没有错误时
            value = sheet[key]
            print(f"  找到动作: {value}")
            
            if value[0] == 's':
                # 移进操作
                next_state = value[1:]
                State.append(next_state)
                sigs.append(current_token)
                print(f"  执行移进: 状态 {current_state} + 符号 '{current_token}' -> 状态 {next_state}")
                print(f"  移进后状态栈: {State}")
                print(f"  移进后符号栈: {sigs}")
                idx += 1
            elif value[0] == 'r':
                # 归约操作
                rule_idx = int(value[1:])
                l, r = grammar[rule_idx]
                print(f"  执行归约: 规则 {rule_idx} = {l} -> {r}")
                
                # 核心修复：空产生式（r=['none']）归约时不弹出任何状态/符号
                if r == ['none']:
                    len_ = 0
                    print(f"  检测到空产生式，不弹出任何状态/符号")
                else:
                    len_ = len(r)
                    print(f"  需要弹出 {len_} 个状态/符号")
                
                # 弹出对应数量的状态和符号
                print(f"  归约前状态栈: {State}")
                print(f"  归约前符号栈: {sigs}")
                State = State[: -len_] if len_ > 0 else State
                sigs = sigs[: -len_] if len_ > 0 else sigs
                print(f"  弹出后状态栈: {State}")
                print(f"  弹出后符号栈: {sigs}")
                
                # 将归约后的非终结符压入符号栈，并查GOTO表更新状态栈
                sigs.append(l)
                goto_key = State[-1] + '->' + l
                print(f"  查找GOTO: {goto_key}")
                if goto_key in sheet:
                    goto_state = sheet[goto_key]
                    State.append(goto_state)
                    print(f"  GOTO成功: 状态 {State[-2]} + 非终结符 '{l}' -> 状态 {goto_state}")
                    print(f"  归约后状态栈: {State}")
                    print(f"  归约后符号栈: {sigs}")
                else:
                    print(f'出错：状态{State[-1]} + 非终结符{l} 无GOTO动作')
                    print(f"  当前分析表键: {list(sheet.keys())[:10]}...")  # 打印前10个键
                    break
            elif value == 'acc':
                print('接受成功：输入串语法正确')
                break
            else:
                print(f'出错：无效动作 {value}')
        else:
            print(f'出错：状态{current_state} 符号{current_token} 无对应动作')
            print(f"  当前分析表键: {list(sheet.keys())[:10]}...")  # 打印前10个键
            break
    else:
        if not State:
            print('出错：状态栈为空')
        if idx >= len(token):
            print('出错：输入串已读完但未接受')

