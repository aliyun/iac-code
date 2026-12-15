# Windows 代码完整性与驱动加载诊断

## 判断策略状态

在 Windows ECS 上读取 `Win32_DeviceGuard` 时，`CodeIntegrityPolicyEnforcementStatus` 的 0 表示关闭，1 表示审计，2 表示强制执行。VBS 未运行不能推翻强制执行状态。

`VirtualizationBasedSecurityStatus` 只描述 VBS，0 为未启用，1 为已启用但未运行，2 为正在运行。分别记录策略模式和服务状态。字段缺失时保留未知。

## 核实具体文件

在 CodeIntegrity/Operational 日志中按文件标识、尝试时间和策略关联事件。3077 表示该次实际被拦截，3076 表示审计命中，不能据此认定已拦截。其他文件或历史尝试的事件不能代替目标记录。

先说明已核实的策略和本次结果。没有匹配事件时，单凭开关、签名类型或日志缺失，均不能保证自签名驱动可加载，也不能断言已经被阻止。

依据：[Microsoft 状态字段定义](https://learn.microsoft.com/en-us/windows/security/hardware-security/enable-virtualization-based-protection-of-code-integrity)、[应用控制事件说明](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations)。
