# SAE 应用绑定 NLB：配置约束与变更条件

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。NlbBinding 单资源任务以本页为准：必填完整性、参数接线、改绑与条件复用、取值与输出核对均在本页；新建绑定、无存量接入的模板编辑、改绑与条件复用不读迁入专题，仅存量接入纳管或替换才读迁入专题。同栈接线命名空间资源或引用报错时才读[命名空间参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)；字段未覆盖、截断或冲突才按[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续核对。

## 何时采用

已有 SAE 应用与网络型负载均衡 NLB 实例，要用 ROS 建立「应用接入 NLB」的绑定关系时，用 `ALIYUN::SAE::NlbBinding`。官方定义该类型用于为应用绑定 NLB：由栈新建并配置绑定，不是只读查询，也不创建应用或 NLB 实例本身；它不替代运行环境隔离（`ALIYUN::SAE::Namespace`）或镜像拉取凭据（`ALIYUN::SAE::Secret`）。想一次配置 TCP、UDP 两个监听，或后续直接改端口、协议、目标端口时，先按本页核对数量、取值与变更边界再定方案。控制台已生效的接入要改由栈维护，或迁移时顺带改监听、换应用与 NLB 实例时，转[存量 SAE 应用 NLB 绑定迁入栈管理与替换保护](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-import-and-protection.md)。类型名、用途、必填项、数量与取值边界、允许更新范围与输出列表已对照[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-nlbbinding)核实，可直接使用并引用该链接作为出处；只有下文标注未覆盖的事项、官方版本变化或出现本页未列字段时，才继续核对。

## 依赖与必填完整性

- **三项必填缺一不可**：`AppId`（SAE 应用的 ID，String）、`NlbId`（NLB 实例的 ID，String）、`Listeners`（NLB 的监听器，List）。只接应用与实例两个 ID、漏掉监听器，绑定配置就不完整；建栈前先确认三项均已供值。
- **标识来自已有资源**：应用与 NLB 实例都要先存在。栈外已有时由调用方通过参数供值；同栈创建时用对应资源的输出引用传入，形成先建后绑的依赖。应用与 NLB 自身的创建方式不在本类型定义内，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查对应官方定义，不在本页推断。
- **监听器是嵌套列表，最容易漏**：`Listeners` 内每项的 `Port`、`Protocol`、`TargetPort` 必填，`CertIds` 可选；上游只交付两个 ID 时，尤其要逐项显式供值。
- **必填性以官方「必须」列为准**：不拿资源页示例或 schema 摘要中「本示例使用的属性」当必填清单，也不因某属性未在示例出现而省略。
- **必填清单的边界**：该官方属性表顶层只有 `AppId`、`Listeners`、`NlbId` 三项，且均必填；监听子表只有 `Port`、`Protocol`、`TargetPort`、`CertIds` 四项，前三项必填、`CertIds` 可选，约束列未给出其他条件必填项。按该定义，顶层三项与监听子项按上述规则供值完整后，即满足必填要求。官方页面更新、版本差异或出现本页未列属性时，再按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)核对。
- 外部输入的逐项绑定、必填性表达、改绑与条件复用、下游引用核对按下节执行；跨资源逐项清单见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)，同栈接线命名空间资源或引用报错时才读。

## 参数接线、改绑与条件复用

- **类型对应**：`AppId`、`NlbId` 为 String，承载参数用 `String`；`Listeners` 为 List，承载参数用 `Json`，不要用 `String` 塞列表。监听子项 `Port`、`TargetPort` 为 Integer，`Protocol`、`CertIds` 为 String，在 `Json` 内按官方类型承载（可用类型见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **必填与校验分属两层**：三项必填输入由外部参数供值时，各用不设置 `Default` 的参数承载，必填性由无默认值表达，勿写 `Required: true`（仅前端展示、不参与校验）。`AllowedValues`、`AllowedPattern` 等参数级校验只在调用方对该输入明确给出取值限制时才写；`Port`/`TargetPort` 的 0–65535 与 `Protocol` 的 `TCP`/`UDP`/`TCPSSL` 是资源属性约束，不自动变成参数级校验。参数关联、标签和分组按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)处理。敏感参数设置 `NoEcho: true` 以遮蔽回显，该设置不提供加密。
- **显式绑定优先，改绑不删原声明**：调用方已显式给出参数名或引用表达式的输入原样接线；把某输入改绑到另一参数或引用时，调用方要求保留的原参数声明即使不再被资源、条件或输出引用也保留。冗余清理只针对自行生成的重复默认参数，不删除调用方要求保留的声明；保留的原声明不再作为该输入的取值来源，该输入仍只有一个来源。属性名出现在需求中不等于参数名已指定；其余输入才按调用方默认命名约定补齐参数名。业务属性不误绑到开关／条件参数或另一个资源的输入。
- **语义逐项核对**：`AppId`、`NlbId`、`Listeners` 分别承载应用 ID、NLB 实例 ID 与监听列表（`Json`），逐项核对不互换，也不把命名空间、保密字典等其他资源的输入参数套到本类型。
- **条件复用**：调用方要求复用既有条件时，资源与输出沿用同一既有条件名与表达式，不新造等价条件、不改既有函数与操作数顺序；开关参数只进条件表达式，不作业务属性取值。
- **只改调用方指定项**：本类型所列字段均不允许更新，任何意外差异都会把绑定推向替换。只改指定的绑定、条件或属性，其余参数声明、取值、逻辑 ID 与输出原样保留，不顺手重命名、删并或重构模板；替换影响与既有接入保护见[存量 SAE 应用 NLB 绑定迁入栈管理与替换保护](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-import-and-protection.md)。
- **下游引用**：每个参数 `Ref` 的目标存在于 `Parameters`（或为伪参数）；每个 `Fn::GetAtt` 的逻辑 ID 指向绑定资源、属性名在该类型输出列表内（本类型仅 `NlbId`）。输出值取自资源实际返回的属性，不用输入参数或 `Ref` 资源自身替代。

## 数量与取值边界

依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-nlbbinding)，在供值完整的前提下按数量、取值、证书逐项核对：

1. **数量**：`Listeners` 长度最大值为 1，一个绑定资源只承载一项监听。把 TCP 与 UDP 两项放进同一 `Listeners` 超出长度约束，不是可行写法。
2. **取值**：`Port`、`TargetPort` 为 Integer，取值范围 0–65535；`Protocol` 必填，官方约束列取值限 `TCP`、`UDP`、`TCPSSL`。
3. **证书**：`CertIds`（监听器的证书 ID，String）官方标注可选；摘录未写明 TCPSSL 必须配证书，也未给出证书数量与格式约束，按可选项处理、不推断条件必填，确需 TLS 卸载时查官方完整定义或 `GetResourceType`。

多监听（多协议或多端口）需求另行核实官方支持方式：是否用多个绑定或在 NLB 侧管理监听，现有官方摘录未覆盖，先查官方资料再设计，不推断多绑定方案。

## 变更分流：所列字段均不允许更新

官方「允许更新」列对 `AppId`、`NlbId`、`Listeners` 及监听内 `Port`、`Protocol`、`TargetPort`、`CertIds` 全部为「否」：

- 换应用、换 NLB 实例、改端口、改协议、改目标端口、增减证书，都**不是原地更新**；这些取值要在设计期定好，不要当作可滚动调整的运行参数。
- 既有接入能否导入接管、替换前如何预览与保护线上入口、删除语义未核实即停止，见[存量 SAE 应用 NLB 绑定迁入栈管理与替换保护](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-import-and-protection.md)。摘录未给出具体替换语义，不臆造「自动重建」或「更新失败」结论。
- 「改成两个监听」同样不是更新既有绑定就能完成的操作，先按上一节核实官方支持方式。
- 需要保留旧资源时，`DeletionPolicy`、栈级删除保护与更新期资源栈策略的配合见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)；这些机制不替代对「删除绑定是否解除既有监听」的核实。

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
