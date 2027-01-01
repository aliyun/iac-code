# Linux 进程查询与关键字筛选

- 写云助手命令或本地脚本时，先取进程快照，再按关键字筛选。用 procps 的 `rows=$(ps -eww --no-headers -o pid,args)` 取得无表头的 PID 和完整命令行，采集完成后才启动过滤工具，避免匹配到它们自身。
- 不要用 `grep -v grep` 等工具名排除整行。真实进程的名称或参数也可能包含这些词。需要排除查询脚本自身时，按已知 PID 精确排除，保留其余同名进程。
- 按指定字段做字面量匹配。查程序名用 `comm`，查命令行用 `args`。对上述快照，可用 `printf '%s\n' "$rows" | KEY="$keyword" awk '{p=$1; sub(/^[[:space:]]*[0-9]+[[:space:]]+/, ""); if (length(ENVIRON["KEY"]) && index($0, ENVIRON["KEY"])) print p}'` 仅输出命中非空关键字的 PID，避免误匹配 PID 列或解释正则字符。

参考 [procps ps](https://man7.org/linux/man-pages/man1/ps.1.html) 和 [GNU grep](https://man7.org/linux/man-pages/man1/grep.1.html)。
