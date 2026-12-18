# SAE 应用绑定 NLB：配置约束与变更条件

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。

## 何时采用

已有 SAE 应用与网络型负载均衡 NLB 实例，要用 ROS 建立「应用接入 NLB」的绑定关系时，用 `ALIYUN::SAE::NlbBinding`。官方定义该类型用于为应用绑定 NLB：由栈新建并配置绑定，不是只读查询，也不创建应用或 NLB 实例本身；它不替代运行环境隔离（`ALIYUN::SAE::Namespace`）或镜像拉取凭据（`ALIYUN::SAE::Secret`）。想一次配置 TCP、UDP 两个监听，或后续直接改端口、协议、目标端口时，先按本页核对数量、取值与变更边界再定方案。用途、必填项、更新行为与返回值依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-nlbbinding)。本页已对照该定义核实必填项、数量与取值边界、允许更新范围与输出列表；这些已核实结论可直接使用并引用所记链接，不必为同一清单重复抓取或检索。只有下文标注未覆盖的事项、官方版本变化或出现本页未列字段时，才继续核对。

## 依赖与必填完整性

- **三项必填缺一不可**：`AppId`（SAE 应用的 ID，String）、`NlbId`（NLB 实例的 ID，String）、`Listeners`（NLB 的监听器，List）。只接应用与实例两个 ID、漏掉监听器，绑定配置就不完整；建栈前先确认三项均已供值。
- **标识来自已有资源**：应用与 NLB 实例都要先存在。栈外已有时由调用方通过参数供值；同栈创建时用对应资源的输出引用传入，形成先建后绑的依赖。应用与 NLB 自身的创建方式不在本类型定义内，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查对应官方定义，不在本页推断。
- **监听器是嵌套列表，最容易漏**：`Listeners` 内每项的 `Port`、`Protocol`、`TargetPort` 必填，`CertIds` 可选；上游只交付两个 ID 时，尤其要逐项显式供值。
- **必填性以官方「必须」列为准**：不拿资源页示例或 schema 摘要中「本示例使用的属性」当必填清单，也不因某属性未在示例出现而省略。
- **必填清单的边界**：该官方属性表顶层只有 `AppId`、`Listeners`、`NlbId` 三项，且均必填；监听子表只有 `Port`、`Protocol`、`TargetPort`、`CertIds` 四项，前三项必填、`CertIds` 可选，约束列未给出其他条件必填项。按该定义，顶层三项与监听子项按上述规则供值完整后，即满足必填要求；不要为「是否还有未列出必填属性」重复抓取同一资源页。官方页面更新、版本差异或出现本页未列属性时，再按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)核对。
- 外部输入的逐项绑定、必填性表达与下游引用核对，沿用[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)的通用清单，再按本页核对 NlbBinding 特有约束；`Listeners` 为列表，外部供值按该清单的类型对应规则用 `Json` 承载，不要用 `String` 塞列表（可用类型见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 数量与取值边界

依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-nlbbinding)，在供值完整的前提下按数量、取值、证书逐项核对：

1. **数量**：`Listeners` 长度最大值为 1，一个绑定资源只承载一项监听。把 TCP 与 UDP 两项放进同一 `Listeners` 超出长度约束，不是可行写法。
2. **取值**：`Port`、`TargetPort` 为 Integer，取值范围 0–65535；`Protocol` 必填，官方约束列取值限 `TCP`、`UDP`、`TCPSSL`。
3. **证书**：`CertIds`（监听器的证书 ID，String）官方标注可选；摘录未写明 TCPSSL 必须配证书，也未给出证书数量与格式约束，按可选项处理、不推断条件必填，确需 TLS 卸载时查官方完整定义或 `GetResourceType`。

多监听（多协议或多端口）需求另行核实官方支持方式：是否用多个绑定或在 NLB 侧管理监听，现有官方摘录未覆盖，先查官方资料再设计，不推断多绑定方案。

## 变更分流：所列字段均不允许更新

官方「允许更新」列对 `AppId`、`NlbId`、`Listeners` 及监听内 `Port`、`Protocol`、`TargetPort`、`CertIds` 全部为「否」：

- 换应用、换 NLB 实例、改端口、改协议、改目标端口、增减证书，都**不是原地更新**；这些取值要在设计期定好，不要当作可滚动调整的运行参数。
- 需要变更时按 ROS 更新行为确认是否替换：先用更改集预览（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)），再核对替换后旧绑定的删除路径与下游引用影响。摘录未给出具体替换语义，不臆造「自动重建」或「更新失败」结论。
- 「改成两个监听」同样不是更新既有绑定就能完成的操作，先按上一节核实官方支持方式。
- 需要保留旧资源时，资源级 `DeletionPolicy` 与栈级保护机制见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。

## 输出引用与生效边界

- **返回值**：官方 `Fn::GetAtt` 只列出 `NlbId`（NLB 的 ID）。读取 NLB ID 用 `Fn::GetAtt` 指向绑定资源的 `NlbId`，不以 `Ref` 资源自身或输入参数替代资源返回值；`AppId`、`Listeners`、`Port` 等输入属性不在输出列表内，未列出的返回属性不臆造。`Ref` 返回值摘录未覆盖，使用前查官方定义。最短局部片段（输出节选，非完整模板）：

```json
{"Fn::GetAtt": ["<绑定资源逻辑ID>", "NlbId"]}
```

- **配置校验 ≠ 云端生效**：模板校验通过、建栈成功只说明绑定声明被接受；输出只返回 `NlbId`，不返回监听状态、后端健康或连通结果。0–65535 内的端口能否被 NLB 侧实际接受、流量能否到达应用，属云端校验与运行结果，按 [SAE 官方文档](https://help.aliyun.com/zh/sae/)的负载均衡与访问配置说明及 NLB 侧文档核实；不在模板里臆造健康检查、后端服务器组等本类型没有的属性，也不把「栈成功」写成「已连通」。

## 易错边界

- 只写 `AppId`、`NlbId`，漏掉必填的 `Listeners`，或用 `String` 承载列表。
- 同一 `Listeners` 里放两项监听，超出长度最大值 1。
- 端口、目标端口超出 0–65535，或 `Protocol` 填官方未列出的协议名。
- 把不可更新字段当作可原地调整，直接改端口、协议、目标端口或更换应用、NLB 实例。
- 由 TCPSSL 推断证书必填，或推断多绑定方案、连通生效结果。
- 输出写成对输入参数的 `Ref` 或资源自身引用，而不是 `Fn::GetAtt` 的 `NlbId`。

多监听的官方支持方式、不可更新字段变更后的具体替换语义、`Ref` 返回值与云端生效联动不在本页摘录内，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方完整定义或 `GetResourceType`，未确认前不写成已支持或已生效。
