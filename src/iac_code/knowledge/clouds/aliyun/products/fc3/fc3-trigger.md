# FC3 事件入口与触发器

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。本页说明 `ALIYUN::FC3::Trigger` 何时使用、依赖什么以及哪些变化不能按原地更新处理。

## 先确定函数、事件源与调用身份

`ALIYUN::FC3::Trigger` 为函数建立定时、HTTP 或其他事件源入口。`FunctionName`、`TriggerType`、`TriggerName`、`TriggerConfig` 必填；触发器种类写在 `TriggerType`，不要与资源声明的 `Type` 混淆。`TriggerName` 长度 1~128，只能含字母、数字、`_`、`-`，不得以数字或 `-` 开头。[Trigger Schema 与官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)

目标函数须已存在或同栈先建；事件源、其读取/调用权限及网络可达性是独立前提。`InvocationRole` 用于事件源调用函数所需的授权，与[函数执行角色](knowledge://clouds/aliyun/products/fc3/fc3-function.md) `Role` 不同；定时触发器不需要该角色，其他事件源按对应授权方式核对。Trigger Schema 将 `SourceArn` 标为 eventbridge 类触发器所需，其结构按事件源官方定义填写，不能从函数 ARN 或角色 ARN 推断。

复用已有函数时只声明 Trigger 并传函数名；同栈函数可用其 `FunctionName` 输出建立依赖。为已有触发器改配置前，应先确认它是否由当前栈管理，避免重复接管同一入口。

## TriggerConfig 必须匹配入口类型

- 定时触发器的 `TimerTriggerConfig` 使用 `cronExpression`、布尔值 `enable` 和可选字符串 `payload`。表达式时区、格式与调度语义以 [TimerTriggerConfig 官方结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig)为准，不用普通 crontab 经验猜补字段。
- HTTP 触发器常见配置包括 `authType`、`methods`、`disableURLInternet`；这些只是常见字段，不是完整属性枚举。认证方式会改变调用方是否必须提供凭据，公网入口开关会改变暴露面，应按访问需求选择，参见[HTTP 触发器概述](https://help.aliyun.com/zh/functioncompute/http-triggers-overview)。
- 其他事件源必须使用与 `TriggerType` 对应的配置结构。ROS 属性层级以 Trigger Schema 为准；Schema 未展开的事件源结构再查对应 FC API 或事件源文档，内层字段按相应结构的小驼峰命名，不把 API 请求体整体嵌进 ROS。

`Qualifier` 默认 `LATEST`，用于选择函数版本或别名。固定版本、别名和 `LATEST` 的跟随行为不同，发布新版本不代表所有触发器都会改指向。旧版 `ALIYUN::FC::Alias` 属于 Service 体系，其与旧版触发器的衔接见[别名最小切换](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md)，不能直接套作 FC3 的别名资源。

## 改入口时先看能否更新

官方属性表将 `FunctionName`、`TriggerType`、`TriggerName`、`SourceArn` 标为不可更新；`TriggerConfig`、`Description`、`InvocationRole`、`Qualifier` 允许更新。修改前者时不要假设只是原触发器的局部变更，应先预览 ROS 变更集并评估入口中断、事件重复或丢失风险。

`Fn::GetAtt` 可输出 `TriggerId`；HTTP 触发器另有 `UrlInternet`、`UrlIntranet`。URL 是否可访问仍取决于认证、网络和公网配置，输出存在不等于调用成功。完整字段、事件源配置和可运行片段以[官方 Trigger Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)为准。
