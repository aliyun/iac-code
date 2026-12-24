# Windows 数据盘初始化与盘符冲突

Windows ECS 初始化数据盘时，先盘点再写入。盘符与预期不符时同时检查 RAW 空盘和已有 GPT 分区上的 NTFS 卷。仅搜索 RAW 会把已经分区的目标盘误判为缺盘。

1. 根据挂载清单和经核实的磁盘标识，限定本次授权的目标集。用 `Get-Disk`、`Get-Partition`、`Get-Volume` 关联磁盘、数据分区和卷。磁盘序号和容量不能证明归属。排除系统盘、启动盘和保留分区。身份不明、多义或文件系统不符时停止。
2. 先检查全部目标盘符的占用者，遇到非目标卷或无法识别的占用先报错，不抢占。挂载清单通常只限定归属，不能按清单顺序、序列号字母或磁盘编号推断盘符。只有给出明确的盘到盘符绑定时才按该绑定分配。
3. 按容量分配时，比较每组需求和实盘的数量。用整盘字节数核对容量，卷可能因分区开销略小。**先对全部盘符锁定已经满足的映射**，再给每个缺项选一块同容量未分配盘，确保一对一。仅在可互换的同容量组内按稳定标识排序。检查计划完整后才写入。
4. 先把所有需要换位的已有卷移到各自不同的空闲临时盘符（排除已用和最终目标），**全部让位后再统一分配最终盘符**。每次移动释放旧盘符并登记新盘符，或重新读取占用情况。不要用变更前的快照判断哪些盘符已释放。已有 NTFS 卷只用 `Set-Partition -NewDriveLetter` 改盘符，不清盘或格式化。
5. 只对确认新建且允许初始化的 RAW 空盘用 `Initialize-Disk`、`New-Partition` 并格式化新分区。重读并逐一验证磁盘标识、盘符、容量和文件系统。重试时跳过已满足项，不重复写入。

## 按容量生成计划

PowerShell 示例只计算映射，不修改磁盘。输入 `$targets` 是已核对归属、标识唯一、状态可用的一维磁盘对象列表，字段为稳定标识 Serial、容量 GiB 和目前的盘符 Letter（不含冒号）。`$want` 用盘符字符串映射到所需 GiB。容量统一转整数后比较，避免把不同类型的数值直接当作哈希表键。

```powershell
$plan = @{}
$used = @{}
foreach ($disk in $targets) {
    $key = [string]$disk.Letter
    if ($key -and $want.ContainsKey($key) -and [long]$disk.GiB -eq [long]$want[$key]) {
        $plan[$key] = $disk
        $used[$disk.Serial] = $true
    }
}
foreach ($key in ($want.Keys | Sort-Object)) {
    if ($plan.ContainsKey($key)) { continue }
    $pick = $targets | Where-Object {
        !$used.ContainsKey($_.Serial) -and [long]$_.GiB -eq [long]$want[$key]
    } | Sort-Object Serial | Select-Object -First 1
    if (!$pick) { throw ('Missing disk for {0}:' -f $key) }
    $plan[$key] = $pick
    $used[$pick.Serial] = $true
}
```

只有 `$plan[$key].Letter -ne $key` 的项需要执行。验证可用盘符时跳过已匹配项，否则第二次运行会把正确的卷误判为冲突。封装枚举函数时逐项输出磁盘，调用方用 `@(...)` 收集，避免与 `return ,$array` 叠加成嵌套数组。

PowerShell 字符串中变量后紧接冒号时需分隔变量名。例如用 `'{0}:' -f $letter` 拼出盘符，避免 `"$letter:"` 被当作作用域引用。

参考 [Initialize-Disk](https://learn.microsoft.com/en-us/powershell/module/storage/initialize-disk) 和 [Set-Partition](https://learn.microsoft.com/en-us/powershell/module/storage/set-partition)。
