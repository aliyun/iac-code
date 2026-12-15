# 创建与更新连接流

返回 [AppFlow 产品入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。本页覆盖 `ALIYUN::AppFlow::Flow` 的操作决策与易错边界；字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)。凭证的创建与复用见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/auth-config-manage.md)。

## 何时采用：新建、更新与发新版本

需要在 ROS 栈中声明式地创建或更新 AppFlow 连接流时使用该写入型资源。

- 纯新建流程：仅 `Properties.FlowName`（string）必填，`FlowDesc`（string）为可选描述。`FlowName` 的长度/字符约束官方摘要未给出，需要时查 `GetResourceType` schema，不得虚构限制。
- 更新已有流程或创建新流程版本：必须给 `Properties.FlowId`（string）指定目标流程，纯新建不填。资源定义原文为 "This parameter is required when you update a flow or create a new flow version"，官方属性表中该属性标为可选，两者按场景合并理解。
- 输入属性 `Properties.FlowId` 与输出属性 `FlowId` 同名不同义：获取新建流程的 ID 用 `Fn::GetAtt` 取输出，不要把结果回填到输入属性。

## 流程内容来源：模板中心还是自定义

- 从模板中心（Template Center）的模板创建：指定 `Properties.TemplateId`（string）。
- 自定义流程内容：`Properties.Template`（map）；配套模板参数用 `Properties.Parameters`（map），使用时条目数 1–200（Length Min 1 / Max 200）。官方描述另有使用条件但摘录不完整，启用前查官方 schema 确认。
- `TemplateId` 与 `Template` 的组合或互斥关系未在来源中核实，不要臆断；两个 map 的内部键值结构也未核实，写入前查官方 schema。授权信息写入流程内容的具体属性路径同样属未核实结构，不得凭字段名或 API/SDK 参数名推断。

## 启停与启动是两件事

- `Properties.FlowStatus`：字符串枚举，只能取 `Enable`（启用）/ `Disable`（停用）（官方 AllowedValues 为完整取值），逐字使用。
- `Properties.LaunchFlow`：boolean，表示是否启动流程。
- 两者是不同字段，类型与含义都不同，不得互相替代或混用取值，不要把 boolean 写成字符串。它们都是可选能力，仅在场景明确需要时写入，不主动补齐默认值。

## 更新行为（官方属性表「允许更新」列）

- 允许更新：`FlowStatus`、`Parameters`、`TemplateId`。
- 不允许更新：`FlowName`、`FlowId`、`FlowDesc`、`LaunchFlow`、`Template`。
- 修改标记为不允许更新的属性前，按官方文档确认更新语义，不要假设可以原地更新；需要改名或更换模板内容时先评估对既有栈的影响。
- 栈更新后「未按预期启用/停用、参数未生效、改了不允许更新项」的症状驱动排查决策，见[排查栈更新后连接流未生效与启停问题](knowledge://clouds/aliyun/products/appflow/flow-update-troubleshoot.md)。

## 输出与最短片段

`Fn::GetAtt` 可取 `FlowId`（创建后返回的流程 ID）、`WebhookAddress`；输出的类型与结构以官方 schema 为准。最短局部片段（占位符仅示意结构，交付时按需求替换，非完整模板）：

```json
"<FlowLogicalId>": {
  "Type": "ALIYUN::AppFlow::Flow",
  "Properties": { "FlowName": { "Ref": "<FlowNameParam>" } }
}
```

更新或发新版本时在 `Properties` 中追加目标 `FlowId`；输出引用形如 `{"Fn::GetAtt": ["<FlowLogicalId>", "FlowId"]}`，目标必须是已声明资源。

**输出条目的键集合以显式交付约束为准。** `Label`、`Description` 是 ROS `Outputs` 的合法可选字段，[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 的「所有输出变量必须定义 Label」属通用展示惯例。当交付要求明确「仅使用要求的字段、不另加元数据」时，这是字段白名单而非黑名单：`Outputs` 条目只保留要求的键（通常为 `Value` 引用表达式），不附加 `Label`、`Description` 等要求之外的键，也不要把「不另加元数据」解读成未点名的额外键可以添加；通用惯例与显式约束冲突时先满足后者。交付前逐项回读 `Outputs`：`Value` 的函数、目标逻辑 ID 与属性名须引用本资源实际返回的属性（Flow 为 `FlowId` / `WebhookAddress`），且键集合不含要求之外的字段，不因知识库惯例额外补键。

## 依赖与易错边界

- 创建 Flow 不会自动产生授权配置；流程使用需要用户授权的连接器时，运行依赖已存在的凭证，两者的关系见产品入口「关键约束」。
- `FlowId`、`WebhookAddress` 只属于 Flow 的输出；`Fn::GetAtt` 不得跨资源取其他资源的输出，归属清单见产品入口。
- 未核实项（`Parameters` / `Template` 内部结构与被截断的使用条件、`TemplateId` 与 `Template` 的关系、输出元素结构、`Ref` 返回值、`FlowName` 长度约束、凭据信息写入流程的属性路径）：先查 `GetResourceType` schema 或[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)，无法确认时在交付说明中写明，不臆造。
