# 连接流 Webhook 触发地址交付

返回 [AppFlow 产品入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。流程的新建、更新、启用与启动，以及逻辑 ID、参数名与输出引用的同步核对，见[创建与更新 AppFlow 流程](knowledge://clouds/aliyun/products/appflow/flow-lifecycle.md)。

`ALIYUN::AppFlow::Flow` 的官方返回值明确列出 `FlowId`（连接流 ID）与 `WebhookAddress`（连接流的 Webhook 地址）（[ALIYUN::AppFlow::Flow](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)）。本页只处理一个交付决策：栈创建或配置连接流后，外部系统需要通过 Webhook 回调触发该流程时，如何获取并传递触发地址。

## 何时需要交付

- **需要外部回调触发：必须引用并交付。** 业务要求外部系统主动回调这个由栈管理的连接流时，触发地址是流程运行入口的一部分。正确做法是用 `Fn::GetAtt` 读取本栈 Flow 资源的 `WebhookAddress` 返回值，再经栈 `Outputs` 暴露给部署流程或外部系统，或传给已核实的同栈下游配置字段；不要创建 Flow 后从控制台复制地址写死在外部系统。
- **没有外部回调诉求：不必输出。** 不要仅因为官方返回值清单包含 `WebhookAddress` 就默认添加栈输出。输出应服务明确的调用方或下游消费；无消费方时增加输出只会扩大暴露面并增加维护项。
- **触发器不是 Webhook：先核实再使用。** 官方返回值清单未说明非 Webhook 触发器场景下 `WebhookAddress` 是否有值、是否仍可访问。依赖该输出前须查官方 Flow schema 与连接流触发器资料；未核实前不断言其为空、非空或固定格式，也不把输出是否存在当作触发器类型判断条件。

## 获取与传递

- 引用目标固定为 `Fn::GetAtt`：第一个元素是 Flow 资源的实际逻辑 ID（以调用方明确绑定的业务名称为准，不要用类型后缀 `Flow` 替代，取法见[创建与更新 AppFlow 流程](knowledge://clouds/aliyun/products/appflow/flow-lifecycle.md)），第二个元素是输出名 `WebhookAddress`。不要用 `Ref` 引用 Flow 资源自身替代返回值（`Ref` 的返回内容未核实），不要把 `WebhookAddress` 当作 `Properties` 下的输入属性或模板参数名，也不要用 `FlowId` 代替触发地址。
- 交付路径按消费方位置选择：外部系统在栈外配置时，把 `Fn::GetAtt` 表达式放入栈 `Outputs`，由部署流水线或使用方读取后再配置外部系统；同栈下游资源需要消费时，只有其 schema 已核实支持相应字段，才可直接在下游属性中使用同一个表达式，并由引用形成先后依赖。不要凭连接器名称或业务直觉虚构下游属性名。栈输出只负责交付地址，不会自动改写外部系统已有配置。
- 最短局部片段（占位符交付时替换为调用方给定的输出名与 Flow 逻辑 ID，不是命名建议）：

```json
"Outputs": {
  "<WebhookAddressOutput>": {
    "Value": { "Fn::GetAtt": ["<FlowLogicalId>", "WebhookAddress"] }
  }
}
```

## 硬编码地址的决策风险

- 从控制台复制 Webhook 地址并写死在外部系统配置中，会让触发入口脱离栈的生命周期管理：模板与栈输出看不到外部实际调用的地址，栈重建、替换或后续变更后，外部系统仍可能调用旧地址，流程不再被触发；问题出在触发地址与栈管理的连接流失配，而不一定是流程配置本身。
- 手工副本的问题不是「普通更新一定会立即改变地址」——该行为未核实，不应推断。风险在于缺少可复核、可再读取的来源；需要外部回调触发时，以资源返回值为交付来源。
- 硬编码也削弱可追溯性：排障时难以确认「外部回调」和「栈当前连接流」是否指向同一对象。若必须把地址交给栈外系统，交付后仍应记录其来源于哪个栈与哪个 Flow 资源，避免混用控制台、旧配置和当前栈输出。
- `FlowId` 只标识流程资源，不能当作回调 URL；需要外部触发入口时取 `WebhookAddress`。地址格式、有效期、鉴权与泄露处置要求未在已核实摘要中说明，需要时查官方产品文档；不得虚构「每次更新必变」或「永不变化」的结论。
