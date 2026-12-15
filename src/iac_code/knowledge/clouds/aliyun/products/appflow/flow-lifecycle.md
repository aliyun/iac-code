# 创建与更新 AppFlow 流程

返回 [AppFlow 产品入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。

`ALIYUN::AppFlow::Flow` 是写入型资源，在栈内创建或更新 AppFlow 连接流。连接流由一个触发器节点和若干个执行动作节点组成（[创建连接流](https://help.aliyun.com/zh/compute-nest/create-a-connection-flow)）。本页按操作场景说明属性取舍；完整字段定义以官方 schema 为准：[ALIYUN::AppFlow::Flow](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)。

## 何时采用，写哪些属性

- 仅新建流程：只写必填 `Properties.FlowName`（string）。名称长度/字符约束官方摘要未给出，需要时查官方 schema，不虚构限制。
- 更新已有流程或创建新流程版本：必须另写 `Properties.FlowId`（string）指定目标流程；仅新建时不填。要把栈外已有流程纳入更新，也走这个输入属性。
- 从模板中心（Template Center）的模板创建：写 `Properties.TemplateId`。它与 `Properties.Template` 的组合或互斥关系未核实，同时使用前查官方 schema。
- 自定义流程内容：`Properties.Template`（map）是流程模板，`Properties.Parameters`（map）是模板参数，使用时条目数 1–200（Length Min 1 / Max 200）。两个 map 的内部键值结构未在离线资料核实，`Parameters` 的使用条件说明在官方摘要中被截断；写入前必须查官方 schema，不凭字段名或 API/SDK 参数名推断 ROS 层级。
- `Properties.FlowDesc`（string）是可选描述，仅在需要时写入；不主动补齐可选属性或默认值。

## 调用方绑定与输入输出引用

- 绑定名优先于类型名：调用方（上层流水线、模块或需求方）常用句式是「`<BusinessName>` 对应 AppFlow 产品的 Flow」或「`<BusinessName>` 是由栈负责新建或配置的 Flow」。此时 `<BusinessName>` 就是 `Resources` 下该 Flow 资源的逻辑 ID，逐字沿用；`ALIYUN::AppFlow::Flow` 只是 `Type`，`Flow` 只是类型后缀。不能因为类型后缀是 `Flow` 就把它当逻辑 ID，也不能拿产品名、资源简称、控制台对象名、属性名、输出名或参数名另起名称，更不能因为句中出现类型名就判定「逻辑 ID 未指定」而默认写 `Flow`。
- 输出名与资源名分开核对：调用方指定的输出名（如 `<FlowIdOutput>`）只作为 `Outputs` 的键；`Fn::GetAtt` 的第一个元素仍是 `<BusinessName>`。不要把输出名、返回值名 `FlowId` 或类型名填进资源目标。
- 未单独命名的 `FlowName` 外部输入参数按「业务逻辑 ID + 属性原名 `FlowName`」命名为 `<BusinessName>FlowName`，类型跟随资源定义（string）；拼接对象是调用方给定的业务名称，不是资源类型后缀。只有调用方明确把业务逻辑 ID 定为 `Flow` 时，才按同一规则拼接参数名；不要先默认逻辑 ID 为 `Flow` 再反推参数名。调用方已明确给出的参数名、绑定关系与输出名原样保留。
- 必填输入参数用「不写 `Default`」表达：无默认值时创建栈需传入该值。不要为表达「必填」而自行补写 `Required` 等参数级元数据；`Required`、`Label`、`Description` 之类字段是否写入，以调用方逐项明确要求为准。
- `FlowName` / `FlowId` 是 `Properties` 下的属性键或返回值名，不是模板参数名；参数在 `Parameters` 中定义后经 `Ref` 绑定到属性（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。同一业务绑定贯穿模板：先确定调用方业务名称，再同步核对 `Resources` 下的资源键、`FlowName` 参数名及其 `Ref`、`Outputs` 中 `Fn::GetAtt` 的第一个元素、`Condition` 挂接的 Flow 资源与下游引用。逻辑 ID 换了写法而参数名与输出引用未同步修改，模板可能仍是合法 JSON，却与调用方约定不符。

## 启用与启动是两个开关

- `Properties.FlowStatus`（string）：枚举 `Enable` / `Disable`，取值逐字使用。
- `Properties.LaunchFlow`（boolean）：是否启动流程，写布尔值，不写成字符串。
- 两者是不同字段，不能互相替代，也不要把 boolean 写成字符串。

## 输出与引用

- 输出属性（`Fn::GetAtt` 可取）：`FlowId`（创建后的流程 ID）、`WebhookAddress`（连接流的 Webhook 地址）。输出的类型与结构以官方 schema 为准。`WebhookAddress` 的外部回调交付、是否需要输出的条件分岔与未核实边界见[连接流 Webhook 触发地址交付](knowledge://clouds/aliyun/products/appflow/flow-webhook-delivery.md)。
- 输入 `Properties.FlowId` 与输出 `FlowId` 同名不同义：前者指定要更新的目标流程，后者读取创建结果；不要把输出回填到输入属性。
- 最短局部片段（`<BusinessName>` 是调用方明确绑定的业务名，不是类型后缀；参数名未单独指定时由该业务名拼接属性原名，`<FlowIdOutput>` 是调用方指定的输出名；必填参数不写 `Default`，未要求的元数据不补）：

```json
"Parameters": {
  "<BusinessName>FlowName": { "Type": "String" }
},
"Resources": {
  "<BusinessName>": {
    "Type": "ALIYUN::AppFlow::Flow",
    "Properties": { "FlowName": { "Ref": "<BusinessName>FlowName" } }
  }
},
"Outputs": {
  "<FlowIdOutput>": { "Value": { "Fn::GetAtt": ["<BusinessName>", "FlowId"] } }
}
```

## 与授权配置的边界

- 已核实属性中，Flow 没有直接引用授权配置 ID 或数据源输出的字段；不要虚构 Flow 对 `AuthConfigIds` 的属性绑定。
- 流程使用需要鉴权的连接器时，运行期依赖已存在的授权配置；把授权信息写进流程内容属于 `Template` / `Parameters` 的内部结构，未核实前不写入。授权配置的新建与复用见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/user-auth-config.md)。
