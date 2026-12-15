# 部署期主动调用 FC3 函数

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

需要在资源栈创建或更新时主动执行一次 FC 3.0 函数时，使用 `ALIYUN::FC3::FunctionInvoker`（[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functioninvoker)）。它适合初始化、数据迁移或发布后的收尾处理；持续事件入口应改用 [ALIYUN::FC3::Trigger](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)，两者不可互替。目标函数必须已存在：既可先于栈存在，也可由 [ALIYUN::FC3::Function](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md) 随栈创建。本页字段均指资源 `Properties` 下的字段。

## 何时真正触发调用

- `FunctionName` 必填且允许更新，指定被调用的函数；目标函数须在部署时已存在。
- 创建该资源时，不指定 `ExecuteVersion` 就不会触发函数调用；首次创建就要执行初始化或迁移时必须显式设置该属性。
- 更新该资源时，只有 `ExecuteVersion` 发生变化，且变化后的值为整数，才会再次触发函数调用。只修改 `FunctionName`、`Event`、`Async`、`Qualifier` 等其他可更新属性，不构成再次调用的触发条件。
- `ExecuteVersion` 是触发标记，不是函数版本号，也不等于 `Qualifier`；官方类型是 Integer，不要用字符串形式的数字表达触发值，也不要依赖隐式类型转换。
- 如果调用只应在特定环境或阶段生效，可用 ROS `Condition` 控制调用资源与相关输出是否创建；条件控制的是资源是否生效，创建后的实际调用仍受上述 `ExecuteVersion` 规则约束。

## 失败门禁与异步等待

- `Async` 默认 `false`，表示同步调用；取 `true` 表示异步调用。异步并不等于“栈会等待并检查结果”。
- `CheckError` 默认 `false`，且不允许更新。未显式设为 `true` 时，函数调用结果失败不会按资源创建失败处理，调用失败本身不会成为部署失败原因。
- 官方 Schema 将 `CheckError` 列为可选，但需要用调用失败阻断本次部署时它是业务必选项，应显式设置 `CheckError: true`；官方说明为函数调用结果失败时资源创建失败。同步失败门禁是 `Async: false` 且 `CheckError: true`，不要因 `FunctionName` 是唯一必填属性而省略。
- 异步失败门禁：`Async: true`、`CheckError: true`，并设置 `CheckAsyncInvocation.Enabled: true`。官方规则为 `Enabled` 为 `true` 且调用类型为异步时，资源创建会等待调用完成并检查结果；`Enabled` 默认 `false`，未开启时不要把“已提交异步调用”当成“已校验成功”。
- 声明 `CheckAsyncInvocation` 时，官方 Schema 将 `Enabled`、`CheckTimes`、`CheckInterval` 列为 Map 内必填；默认值分别为 `false`、`10` 次、`10` 秒。检查次数与间隔按函数及下游任务实际耗时选择。
- `CheckError` 与 `CheckAsyncInvocation` 均不允许更新，创建时就要定好失败门禁和等待策略；后续涉及这两个属性的变更行为以官方 Schema 与变更集为准，不当作原地调整。`Async` 允许更新，但更新它本身不会触发一次新的调用。

异步门禁的最短局部片段（占位符，仅示意层级）：

```json
"Async": true,
"CheckError": true,
"CheckAsyncInvocation": {
  "Enabled": true,
  "CheckTimes": 10,
  "CheckInterval": 10
}
```

## 目标函数、版本与入参

- 复用既有函数：只声明 `ALIYUN::FC3::FunctionInvoker`，`FunctionName` 由输入参数传入并用 `Ref` 引用；不在栈内重新声明 `ALIYUN::FC3::Function`、`ALIYUN::FC3::Trigger` 或 `ALIYUN::FC3::VpcBinding`，避免重建或接管既有函数、事件入口与调用来源限制。
- 同栈新建函数：`FunctionName` 用 `Fn::GetAtt` 读取函数资源的 `FunctionName`，让调用发生在函数创建之后；不要硬编码函数名，也不要把 FC 2.0 的“服务—函数”层级套到本资源。
- `Qualifier` 可选且允许更新，属性类型是字符串，取值为实际的版本号（`versionId`）或别名（`aliasName`），不要写成对象；它用于固定调用目标，不是执行开关，更新它本身也不会触发调用。未指定时的服务端默认行为以官方 Schema 为准。FC 2.0 的服务层别名概念不套用到本资源。
- `Event` 可选，是传给函数的字符串；函数执行时按 UTF-8 字符串接收，内容由函数代码解释。若需传递二进制或其他编码内容，官方建议先做 Base64 编码后再传入。
- `ServiceRegionId` 可选且不允许更新，涉及跨地域调用时创建前确认；其默认值与完整语义以官方 Schema 为准。
- FunctionInvoker 是发起调用的管理资源，不是只读数据源；只查询函数信息时先在 [FC3 资源目录](https://help.aliyun.com/zh/ros/fc3-resources)确认可用数据源类型，不要用调用资源代替。

## 输入参数化与绑定回读

- 需求文字点名某属性（如「另传 `ExecuteVersion`」）或限定其取值时，指向的是本资源 `Properties` 属性的绑定与取值要求，不是输入参数名的指定。`FunctionName`（必填）与 `ExecuteVersion`（Integer 触发标记）同为本资源属性，作为外部输入时绑定方式一致：声明无默认值的参数，属性值用 `Ref` 引用；未被调用方明确命名的参数与 `FunctionName` 输入保持同一约定，不要只对 `ExecuteVersion` 把属性名本身当参数名，使同一资源的同类绑定出现两套处理。
- 先区分外部输入与固定值：函数名、`Qualifier`、`Event` 等需要部署方提供的值才参数化；业务固定且不给部署方选择余地的值可直接写成属性字面值。需求用「只允许」一类取值限制描述输入时，即使可选值只剩一个，也按受限参数处理，把限制写入该参数的 `AllowedValues`，整数限制保持数值类型（写数字、不加引号），不要因取值固定就绕开参数把值硬编码进属性。
- 类型按官方 Schema 映射：`ExecuteVersion` 为 Integer，对应参数 `Type: Number`，不要用字符串形式的数字表达；`CheckAsyncInvocation` 这类对象对应 `Type: Json`。
- 「必填输入参数」靠不设 `Default` 表达；`Required` 字段官方说明仅在前端体现效果、不影响参数验证，调用方未明确指定的 `Required`、`Description` 等参数层字段不自行添加。参数层字段与资源属性必填约束的两层契约详见[绑定专题](knowledge://clouds/aliyun/products/fc3/bind-fc3-function-vpc.md)与 [ROS 参数定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 输出绑定与输入绑定分开核对：`Result`、`ResultType` 只能来自 `Fn::GetAtt`，不能用 `Ref` 引用调用资源或输入参数替代；发现绑定可疑时，先核对调用方明确要求的属性、其余参数的命名与下游引用，再判断是否误用了别的资源的输入。写完回读 `Properties` 中每个 `Ref` 指向的参数名与 `Outputs` 的 `Fn::GetAtt` 目标。

## 判读调用结果

- `Result` 是实际调用结果，`ResultType` 是结果类型；输出调用结果时，用 `Fn::GetAtt` 读取 `Result`，需要状态判读时另读 `ResultType`。不要用 `Ref` 引用资源自身替代返回值，也不要把函数资源或输入参数的值误挂成调用结果。
- 官方 Schema 还列出 `TaskId`（异步调用的任务 ID）与 `Events`（异步调用的事件）返回属性；引用前核对返回时机，不要索取未在官方返回值中列出的属性。
- 官方判读方式：`ResultType` 为 `NoResult` 时表示没有调用结果，`Result` 为空值；`Async` 为 `true` 且 `ResultType` 为 `NoResult` 是异步未得到结果的形态。`Async` 为 `false` 且 `ResultType` 为 `Success` 表示执行成功，为 `Failure` 表示执行失败。
- `ResultType` 为 `Success` 时，`Result` 是函数返回的结果字符串，具体业务含义由函数约定解释；不要仅凭 `Result` 是否为空判断成败，也不要把业务成功与执行成功混同。
- `ResultType` 为 `Failure` 时，`Result` 是官方定义的报错信息；应按执行失败处理并用于排查，不要当作业务返回值或成功载荷。
- 函数返回给 ROS 的结果必须是 UTF-8 编码字符串；返回二进制或其他编码内容前应按官方建议转换，否则 ROS 会认为函数执行失败。
- `CheckError: false` 时，`ResultType`/`Result` 可用于事后排查失败，但不能阻断栈部署；需要失败门禁时回到上一节组合设置。

最短局部片段（占位符，仅示意输出引用层级）：

```json
"ResultType": { "Fn::GetAtt": ["<Invoker逻辑ID>", "ResultType"] },
"Result": { "Fn::GetAtt": ["<Invoker逻辑ID>", "Result"] }
```

## 复用保护与易错边界

- 只做一次性部署期调用时，不为既有函数补建函数、触发器或 VPC 绑定；持续事件入口与部署期主动调用是两类需求，分别声明对应资源。
- 需要重跑时只变更 `ExecuteVersion` 的整数值，并同步核对函数入参；不要假设模板其他差异、函数代码变化或重建调用资源会自动触发。
- 同栈新建函数时确保函数、执行角色、代码包与网络依赖先可用；主动调用执行的是用户代码，模板校验不能证明函数业务逻辑成功。
- 易错：创建时漏设 `ExecuteVersion` 却期望调用；更新时只改 `Event` 或 `Async` 却期望重跑；`Async: true` 但未设 `CheckAsyncInvocation.Enabled: true` 却期望等待结果；默认 `CheckError: false` 导致函数失败而栈仍成功；把 `NoResult` 下的空 `Result` 当成成功；只对 `ExecuteVersion` 把属性名当输入参数名、与 `FunctionName` 参数处理不一致；把「必填输入参数」误解为添加 `Required` 字段，或为无默认值输入自行补 `Default`、`Description`；把调用方给出的资源名称换成资源类型名、连带参数名与输出引用偏离；为复用既有函数而在栈内重建函数与触发器；把 FC 2.0 调用资源或其他资源族字段套到 FC3。
- 本页未覆盖的字段与完整返回值以[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functioninvoker) 为准，先核对再引用。
