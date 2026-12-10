# 创建、更新与启用连接流

回到 [AppFlow 入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。本页讲 `ALIYUN::AppFlow::Flow` 的业务操作决策，属性类型与完整清单见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)。以下属性均位于资源的 `Properties` 下。

## 新建一条连接流

- 最小成立条件是 `Properties.FlowName`（必填）。官方资料未给出名称长度或字符约束，不要自行编造上限。
- `FlowDesc` 只是描述，不影响流程行为；按用户要求写，不主动补齐可选属性或默认值。
- 流程内容有两个来源：`TemplateId` 指向模板中心（Template Center）的模板，`Template` 是自定义流程模板配置。两者的组合或互斥关系官方未说明，按场景选择，需要同时使用时先查 schema。
- `Parameters` 是连接流参数配置（map），使用时 1–200 项（资源 schema 约束 Length Min 1 / Max 200），空映射不满足下限。官方对其使用条件的说明不完整，启用前查 `GetResourceType` 与官方文档确认；内部键值结构未核实。
- 控制台创建连接流时还要为执行动作节点选择「链接凭证」，连接器存在入参配置时需先完成入参配置（[创建连接流](https://help.aliyun.com/zh/compute-nest/create-a-connection-flow)）。这些步骤在 ROS 侧落到哪个字段，官方 ROS 文档没有给出映射，不能把控制台字段名直接当成 `Template` / `Parameters` 的键；凭证的查询与复用见[查询与复用连接器授权凭证](knowledge://clouds/aliyun/products/appflow/auth-config-reuse.md)。

最短局部片段（占位符只示意结构，交付时换成任务指定的逻辑 ID 与参数名）：

```json
"Properties": { "FlowName": { "Ref": "<FlowNameParam>" } }
```

## 复用已有流程：更新还是发新版本

- `Properties.FlowId` 在官方属性表中标为可选，而资源 schema 的描述要求「更新流程或创建新流程版本时必填」。判断口径：纯新建不填，更新已有流程或发布新版本必须显式给出目标流程 ID，否则无法指向已有流程。
- 输入 `Properties.FlowId` 与输出 `FlowId` 同名不同义。取新建流程的 ID 用 `Fn::GetAtt` 取输出；把输出回填到 `Properties.FlowId`，语义就变成更新或发版。
- 官方「允许更新」列中只有 `FlowStatus`、`Parameters`、`TemplateId` 为「是」，`FlowName`、`FlowId`、`FlowDesc`、`LaunchFlow`、`Template` 为「否」（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)）。改名、换模板内容、改启动开关都不是栈更新能原地完成的变更，先确认 ROS 的更新行为再设计。
- 官方返回值只列出 `Fn::GetAtt`（`FlowId`、`WebhookAddress`），未给出 `Ref` 的返回值；需要流程 ID 时用 `Fn::GetAtt`。

更新或发版时在同一 `Properties` 内补充目标流程：

```json
"FlowId": { "Ref": "<FlowIdParam>" }
```

## 启用与启动是两件事

- `FlowStatus`：字符串枚举 `Enable`（启用连接流）/ `Disable`（禁用连接流），允许更新，用来控制已有流程的状态。资源 schema 的 `AllowedValues` 与官方帮助文档属性表一致；取值逐字使用枚举，写入前可用 `GetResourceType` 复核（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)）。
- `LaunchFlow`：boolean，是否启动连接流，不允许更新，不要把 boolean 写成字符串。
- 两者类型不同、语义不同，不能互相替代。停用已有流程用 `FlowStatus: Disable`，不要试图改不允许更新的 `LaunchFlow`。

## 把输出交给下游

- `FlowId` 是连接流 ID，`WebhookAddress` 是连接流的 Webhook 地址；输出的具体类型与元素结构以官方 schema 为准。
- Webhook 地址如何触发流程、是否要求流程处于启用状态，官方 ROS 文档未说明，需要时查 AppFlow 官方文档。
- 授权配置 ID 若要进入流程内容，写入路径在 `Template` / `Parameters` 内部，结构未核实，未确认前不写，无法确认时在交付说明中写明。

## 易错边界

- 把 `Properties.FlowId` 当输出，或把输出 `FlowId` 写进 `Properties`。
- 用 `FlowStatus` 的枚举值填 `LaunchFlow`，或反之；凭记忆或旧文档写枚举值，不按资源 schema 的 `AllowedValues` 复核。
- 未核实 `Template` / `Parameters` 内部结构就凭 API/SDK 参数名写键。
- 启用 `Parameters` 却给出空映射或超过 200 项。

字段核实工具、模板校验与未核实项清单见[核对模板与处理查询失败](knowledge://clouds/aliyun/products/appflow/template-check-retry.md)。
