# 参考实现基线 vs 最终实现 批量结果对比

- 基线：`参考实现基线_reference-baseline`；最终：`最终实现_final`

## 状态迁移

| 指标 | 参考实现基线 | 最终实现 |
|---|---:|---:|
| OK | 61 | 100 |
| SYNTAX_ERROR | 9 | 0 |
| CRASH | 30 | 0 |
| TIMEOUT | 0 | 0 |
| EMPTY_OUTPUT | 0 | 0 |
| EXIT_ERROR | 0 | 0 |
| NOT Implemented 兜底行 | 0 | 0 |

- 两者都 OK 的用例：61 个；其中输出逐字节一致 49 个，有差异 12 个。
- 基线失败、最终成功（修复）的用例：39 个。
- 基线成功、最终失败（回归）：0 个。
- 两者都失败的用例：0 个。

## 基线失败 → 最终成功（修复清单）

| 文件 | 基线状态 | 基线返回码/信号 | 基线 stderr 摘要 |
|---|---|---|---|
| 21_if_test2.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 22_if_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 23_if_test4.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 24_if_test5.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 25_while_if.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 26_while_test1.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 27_while_test2.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 28_while_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 33_while_if_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 41_unary_op2.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 42_empty_stmt.sy | CRASH | -11 SIGSEGV |  |
| 45_comment1.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 47_hex_oct_add.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 51_short_circuit3.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 55_sort_test1.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 56_sort_test2.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 57_sort_test3.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 58_sort_test4.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 59_sort_test5.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 60_sort_test6.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 61_sort_test7.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 68_brainfk.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 69_expr_eval.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 70_dijkstra.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 71_full_conn.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 73_int_io.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 74_kmp.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 75_max_flow.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 76_n_queens.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 77_substr.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 79_var_name.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 80_chaos_token.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 81_skip_spaces.sy | SYNTAX_ERROR | 0  | error:syntax error |
| 82_long_func.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 83_long_array.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 85_long_code.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 87_many_params.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 89_many_globals.sy | CRASH | -6 SIGABRT | *** buffer overflow detected ***: terminated |
| 95_float.sy | SYNTAX_ERROR | 0  | error:syntax error |

## 基线成功 → 最终失败（回归）

（无）

## 两者都 OK 但输出有差异的用例

| 文件 | 新增行 | 删除行 | 说明 |
|---|---:|---:|---|
| 05_arr_defn4.sy | 13 | 7 | 见下方 diff 预览 |
| 54_hidden_var.sy | 15 | 6 | 见下方 diff 预览 |
| 64_calculator.sy | 1 | 0 | 见下方 diff 预览 |
| 65_color.sy | 50 | 10 | 见下方 diff 预览 |
| 66_exgcd.sy | 2 | 0 | 见下方 diff 预览 |
| 84_long_array2.sy | 1 | 0 | 见下方 diff 预览 |
| 88_many_params2.sy | 3 | 0 | 见下方 diff 预览 |
| 94_nested_loops.sy | 48 | 8 | 见下方 diff 预览 |
| 96_matrix_add.sy | 9 | 0 | 见下方 diff 预览 |
| 97_matrix_sub.sy | 9 | 0 | 见下方 diff 预览 |
| 98_matrix_mul.sy | 9 | 0 | 见下方 diff 预览 |
| 99_matrix_tran.sy | 9 | 0 | 见下方 diff 预览 |

### 05_arr_defn4.sy

```diff
--- 参考实现基线_reference-baseline/05_arr_defn4.sy
+++ 最终实现_final/05_arr_defn4.sy
@@ -79,5 +79,15 @@
 7ARRAY_SUBSCRIPT_EXPR
-8DECL_REF_EXPR: 'e'
-8INTEGER_LITERAL 3
+8ARRAY_SUBSCRIPT_EXPR
+9DECL_REF_EXPR: 'e'
+9INTEGER_LITERAL 3
+8INTEGER_LITERAL 1
 7INTEGER_LITERAL 0
+6ARRAY_SUBSCRIPT_EXPR
```

### 54_hidden_var.sy

```diff
--- 参考实现基线_reference-baseline/54_hidden_var.sy
+++ 最终实现_final/54_hidden_var.sy
@@ -76,2 +76,5 @@
 9INTEGER_LITERAL 9
+8INIT_LIST_EXPR
+9INTEGER_LITERAL 8
+9INTEGER_LITERAL 3
 2COMPOUND_STMT
@@ -100,4 +103,6 @@
 7ARRAY_SUBSCRIPT_EXPR
-8DECL_REF_EXPR: 'c'
-8DECL_REF_EXPR: 'b'
```

### 64_calculator.sy

```diff
--- 参考实现基线_reference-baseline/64_calculator.sy
+++ 最终实现_final/64_calculator.sy
@@ -52,2 +52,3 @@
 1PARM_DECL 'get'
+2ARRAY_SUBSCRIPT_EXPR
 1COMPOUND_STMT
```

### 65_color.sy

```diff
--- 参考实现基线_reference-baseline/65_color.sy
+++ 最终实现_final/65_color.sy
@@ -30,4 +30,12 @@
 5ARRAY_SUBSCRIPT_EXPR
-6DECL_REF_EXPR: 'dp'
-6DECL_REF_EXPR: 'a'
+6ARRAY_SUBSCRIPT_EXPR
+7ARRAY_SUBSCRIPT_EXPR
+8ARRAY_SUBSCRIPT_EXPR
+9ARRAY_SUBSCRIPT_EXPR
+10DECL_REF_EXPR: 'dp'
+10DECL_REF_EXPR: 'a'
```

### 66_exgcd.sy

```diff
--- 参考实现基线_reference-baseline/66_exgcd.sy
+++ 最终实现_final/66_exgcd.sy
@@ -4,3 +4,5 @@
 1PARM_DECL 'x'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'y'
+2ARRAY_SUBSCRIPT_EXPR
 1COMPOUND_STMT
```

### 84_long_array2.sy

```diff
--- 参考实现基线_reference-baseline/84_long_array2.sy
+++ 最终实现_final/84_long_array2.sy
@@ -3,2 +3,3 @@
 1PARM_DECL 'b'
+2ARRAY_SUBSCRIPT_EXPR
 1COMPOUND_STMT
```

### 88_many_params2.sy

```diff
--- 参考实现基线_reference-baseline/88_many_params2.sy
+++ 最终实现_final/88_many_params2.sy
@@ -4,2 +4,3 @@
 2ARRAY_SUBSCRIPT_EXPR
+2ARRAY_SUBSCRIPT_EXPR
 3INTEGER_LITERAL 59
@@ -7,2 +8,3 @@
 1PARM_DECL 'd'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'e'
@@ -10,2 +12,3 @@
 1PARM_DECL 'g'
```

### 94_nested_loops.sy

```diff
--- 参考实现基线_reference-baseline/94_nested_loops.sy
+++ 最终实现_final/94_nested_loops.sy
@@ -77,4 +77,14 @@
 18ARRAY_SUBSCRIPT_EXPR
-19DECL_REF_EXPR: 'arr1'
-19DECL_REF_EXPR: 'a'
+19ARRAY_SUBSCRIPT_EXPR
+20ARRAY_SUBSCRIPT_EXPR
+21ARRAY_SUBSCRIPT_EXPR
+22ARRAY_SUBSCRIPT_EXPR
+23ARRAY_SUBSCRIPT_EXPR
+24DECL_REF_EXPR: 'arr1'
```

### 96_matrix_add.sy

```diff
--- 参考实现基线_reference-baseline/96_matrix_add.sy
+++ 最终实现_final/96_matrix_add.sy
@@ -5,10 +5,19 @@
 1PARM_DECL 'a0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a1'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a2'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b1'
```

### 97_matrix_sub.sy

```diff
--- 参考实现基线_reference-baseline/97_matrix_sub.sy
+++ 最终实现_final/97_matrix_sub.sy
@@ -5,10 +5,19 @@
 1PARM_DECL 'a0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a1'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a2'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b1'
```

### 98_matrix_mul.sy

```diff
--- 参考实现基线_reference-baseline/98_matrix_mul.sy
+++ 最终实现_final/98_matrix_mul.sy
@@ -5,10 +5,19 @@
 1PARM_DECL 'a0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a1'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a2'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b1'
```

### 99_matrix_tran.sy

```diff
--- 参考实现基线_reference-baseline/99_matrix_tran.sy
+++ 最终实现_final/99_matrix_tran.sy
@@ -5,10 +5,19 @@
 1PARM_DECL 'a0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a1'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'a2'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b0'
+2ARRAY_SUBSCRIPT_EXPR
 1PARM_DECL 'b1'
```


## 两者都失败的用例

（无）
