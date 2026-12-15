# 为 FC3 函数接入事件触发器

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

适用前提：需求明确指向 FC 3.0 顶层函数（无服务层）。只写产品名“FC”未写 3.0/FC3，或函数从属服务时，改用 `ALIYUN::FC::Trigger`，资源族判定与两族必填差异见[排查 FC 2.0 触发器配置](knowledge://clouds/aliyun/products/fc3/troubleshoot-fc2-trigger.md)。

何时采用：为 FC3 函数提供定时、HTTP 等事件入口时，使用 `ALIYUN::FC3::Trigger`（[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)）。依赖：目标函数须已存在——先于栈存在，或由 [ALIYUN::FC3::Function](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md) 随栈创建。触发器只声明事件入口；实际调用权限、用户代码与可达性仍由部署方验证。以下属性路径均相对资源的 `Properties`。

## 关联目标函数（FunctionName）

- 已有函数：只声明 Trigger，不在栈内重建函数；函数名用参数传入并以 `Ref` 引用，该参数的 `AssociationProperty` 取 `ALIYUN::FC3::Function::FunctionName`（关联控制台函数选择器，见 [FC3 资源目录](https://help.aliyun.com/zh/ros/fc3-resources)）。
- 同栈新建函数：`FunctionName` 用 `Fn::GetAtt` 读取函数资源的 `FunctionName` 属性，不要凭惯例改用 `Ref`（`Ref` 的返回值以官方 Schema 为准）。
- 函数与触发器生命周期相互独立，删除栈只影响栈内资源。

## 必填项与命名

- 必填：`FunctionName`、`TriggerType`、`TriggerName`、`TriggerConfig`。
- `TriggerName`：1~128 字符，只能含字母、数字、下划线（_）和短划线（-），不能以数字或短划线开头。

## TriggerType 与 TriggerConfig 必须配套

- `TriggerType`（如 `timer`、`http`）必须与 `TriggerConfig` 的内容配套，不可错配。
- `TriggerConfig` 在官方 ROS Schema 中是 Map（必填、可更新）；内部字段使用 FC API 的小驼峰命名（完整路径如 `Properties.TriggerConfig.cronExpression`），与 ROS 顶层属性的大驼峰命名（如 `FunctionName`）是两层命名，不可混淆，也不要写成大驼峰，不得凭 FC API 结构推断 ROS 层级。

常见类型的配置字段（完整定义查官方 Schema 与 FC API 文档）：

- `timer`（定时）：`cronExpression`（调度表达式，支持 `@every <间隔>` 形式的固定间隔写法，完整语法见 [TimerTriggerConfig](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig)）、`enable`（布尔，是否启用）、`payload`（可选字符串，随触发投递的自定义内容）。
- `http`：常用 `authType`、`methods`，取值与完整字段见 [HTTP 触发器概述](https://help.aliyun.com/zh/functioncompute/http-triggers-overview)与官方 Schema。

`timer` 类型 `TriggerConfig` 的最短局部片段（占位符，仅示意层级与小驼峰字段）：

```json
"TriggerConfig": {
  "cronExpression": "<调度表达式>",
  "enable": true,
  "payload": "<可选字符串>"
}
```

## 调用角色（InvocationRole）与版本（Qualifier）

- `InvocationRole`：可选，事件源（如 OSS）调用函数所需的角色 ARN，与函数自身的执行角色 `Role`（见[函数专题](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md)）各有用途，不可互相替代。是否配置取决于任务要求与触发器类型，不默认补齐，也不应一律禁止。
- `Qualifier`：可选，指定函数的版本或别名。
- `SourceArn`：可选，触发器事件源的 ARN，创建后不可更新；`Description` 等其余字段以官方 Schema 为准。

## 可引用输出与易错边界

- `Fn::GetAtt` 可取 `TriggerId`、`TriggerName`、`FunctionName`、`UrlInternet`（公网连接地址）、`UrlIntranet`（私网连接地址）；其他属性以官方 Schema 为准。
- 易错：`TriggerType` 与 `TriggerConfig` 字段错配、内外层大小驼峰混写；`enable` 是布尔、`payload` 是字符串，不要写成字符串或布尔互换。
