/*
 * 仅供“官方风格预编译调试库”本地验证使用的兼容桩（不属于提交源码）。
 *
 * 公开仓库 guystone233/Compiler_Experiment_UESTC 附带的 librdlab2.a（gcc 9.4 构建）
 * 中，newInt 的反汇编只有一条 ret（空实现，未分配结点），直接链接运行会在库内
 * 断言中段错误。为了让库内的 20 条断言可运行，这里按 rdlab2.h 的约定补一个
 * newInt（nodeType=INTEGER_LITERAL、ivalue=value），链接时用
 * -Wl,--allow-multiple-definition 让本定义优先。该桩只用于本地测试，
 * 不进入 提交_submission/。
 */
#include "rdlab2.h"

past newInt(int value)
{
    past node = newAstNode();
    if (node != NULL) {
        node->nodeType = INTEGER_LITERAL;
        node->ivalue = value;
    }
    return node;
}
