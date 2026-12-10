# 创建与更新 AppFlow 流程

返回 [AppFlow 产品入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。

`ALIYUN::AppFlow::Flow` 是写入型资源，在栈内创建或更新 AppFlow 连接流。连接流由一个触发器节点和若干个执行动作节点组成（[创建连接流](https://help.aliyun.com/zh/compute-nest/create-a-connection-flow)）。本页按操作场景说明属性取舍；完整字段定义以官方 schema 为准：[ALIYUN::AppFlow::Flow](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)。

## 何时采用，写哪些属性

- 仅新建流程：只写必填 `Properties.FlowName`（string）。名称长度/字符约束官方摘要未给出，需要时查官方 schema，不虚构限制。
- 更新已有流程或创建新流程版本：必须另写 `Properties.FlowId`（string）指定目标流程；仅新建时不填。要把栈外已有流程纳入更新，也走这个输入属性。
- 从模板中心（Template Center）的模板创建：写 `Properties.TemplateId`。它与 `Properties.Template` 的组合或互斥关系未核实，同时使用前查官方 schema。
- 自定义流程内容：`Properties.Template`（map）是流程模板，`Properties.Parameters`（map）是模板参数，使用时条目数 1–200（Length Min 1 / Max 200）。两个 map 的内部键值结构未在离线资料核实，`Parameters` 的使用条件说明在官方摘要中被截断；写入前必须查官方 schema，不凭字段名或 API/SDK 参数名推断 ROS 层级。
- `Properties.FlowDesc`（string）是可选描述，仅在需要时写入；不主动补齐可选属性或默认值。

## 启用与启动是两个开关

- `Properties.FlowStatus`（string）：枚举 `Enable` / `Disable`，取值逐字使用。
- `Properties.LaunchFlow`（boolean）：是否启动流程，写布尔值，不写成字符串。
- 两者是不同字段，不能互相替代，也不要把 boolean 写成字符串。

## 输出与引用

- 输出属性（`Fn::GetAtt` 可取）：`FlowId`（创建后的流程 ID）、`WebhookAddress`。输出的类型与结构以官方 schema 为准。
- 输入 `Properties.FlowId` 与输出 `FlowId` 同名不同义：前者指定要更新的目标流程，后者读取创建结果；不要把输出回填到输入属性。
- 最短局部片段（占位符交付时替换为用户指定的逻辑 ID 与参数名，不是命名建议）：

```json
"Resources": {
  "<FlowLogicalId>": {
    "Type": "ALIYUN::AppFlow::Flow",
    "Properties": { "FlowName": { "Ref": "<FlowNameParam>" } }
  }
},
"Outputs": {
  "<FlowIdOutput>": { "Value": { "Fn::GetAtt": ["<FlowLogicalId>", "FlowId"] } }
}
```

## 与授权配置的边界

- 已核实属性中，Flow 没有直接引用授权配置 ID 或数据源输出的字段；不要虚构 Flow 对 `AuthConfigIds` 的属性绑定。
- 流程使用需要鉴权的连接器时，运行期依赖已存在的授权配置；把授权信息写进流程内容属于 `Template` / `Parameters` 的内部结构，未核实前不写入。授权配置的新建与复用见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/user-auth-config.md)。
