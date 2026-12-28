# 存量 SAE 应用 NLB 绑定迁入栈管理与替换保护

迁入既有绑定前，以线上生效配置为基准核对模板。首次新建见[SAE 应用绑定 NLB：配置约束与变更条件](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)。

## 适用范围

- 前提：`ALIYUN::SAE::NlbBinding` 只表达「应用接入 NLB」这层关系。`AppId`、`NlbId` 指向的应用与 NLB 实例须先存在，由栈外调用方参数或同栈其他资源的输出供值；该类型不创建应用，也不创建 NLB 实例。替换绑定不等于重建这两类资源，但是否波及其他资源仍以更改集预览为准。

先比对现网配置。无差异时核实导入支持，有差异时规划替换。执行前预览更改集并确定旧绑定的保留方式。

## 差异判定：任何配置差异都不能原地更新

- 已核实事实：[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-nlbbinding)的「允许更新」列对 `AppId`、`NlbId`、`Listeners` 及监听子项 `Port`、`Protocol`、`TargetPort`、`CertIds` 全部为「否」。判定依据是这张属性表，不是「端口属于运行参数」这类直觉。
- 判定方法：把线上生效配置与目标模板逐项比对——应用 ID、NLB 实例 ID、监听端口、协议、目标端口、证书 ID。任一项存在差异（哪怕只改一个端口或证书），都落在不可更新字段上，**不存在原地更新这条路**，也不要指望拆成多次小更新规避。
- 基线取现网实际生效值：以 SAE 应用侧的访问／负载均衡配置与 NLB 实例的监听配置为准（查询入口见 [SAE 官方文档](https://help.aliyun.com/zh/sae/)的负载均衡与访问配置说明），不用旧草稿、旧模板或目标模板反推现网值；读不到实际取值就把差异判定标为未确认，不默认「零差异」直接走导入。
- 由此分流：配置与线上完全一致、只想让栈接管维护时，先核实能否导入接管（下一节）；存在差异时，按替换规划并做后文预览与保护，或先不动栈、暂由控制台继续维护。导入不用于顺带改配置。
- 「顺带改成两项监听」不是变更路径：`Listeners` 长度最大值为 1，多监听的官方支持方式未核实，按约束专题处理。
- 差异后的具体 ROS 动作以更改集预览为准；官方摘录未给出替换语义，不臆造「自动重建」或「必然失败」，也不把不可更新写成可原地调整。

## 迁入前核实：导入支持与标识符属性

官方 `ALIYUN::SAE::NlbBinding` 资源页摘录只覆盖属性、约束与输出，**未说明该类型是否支持资源导入与偏差检测，也未给出标识符属性**，未核实前不得承诺导入可行。

- 核实路径：先按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)定位官方定义，再查[资源导入概览](https://help.aliyun.com/zh/ros/user-guide/overview-6)、[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)与[使用现有资源创建资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)确认该类型在支持范围内。
- 标识符属性按[获取待导入资源的标识符属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)核实：`GetResourceTypeTemplate` 取类型模板，再用 `GetTemplateSummary` 读 `ResourceIdentifierSummaries[].ResourceIdentifiers`；不假设 `NlbId` 就是识别值，也不假设是 `AppId` 加 `NlbId`。仍需当前 schema 时用 `GetResourceType`。
- 导入的通用操作路径、`ChangeSetType: IMPORT` 与 `ResourcesToImport` 写法、`DeletionPolicy` 在资源块顶层的位置、导入后偏差检测，复用[ROS 导入 SAE 命名空间操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)的流程；只复用流程，命名空间支持导入的结论、标识符属性与必填项不能类推到本类型，本类型必填项按约束专题供值。
- 导入只解决纳管，不放宽更新边界：纳管后 `AppId`、`NlbId`、`Listeners` 及监听子项仍全部不允许更新，要改配置仍按上节走替换规划。
- **停止条件**：支持清单未列出该类型、标识符摘要取不到、页面抓取失败或内容截断、未排除同一资源已被其他栈纳管，任一出现即标注「导入支持或标识符未确认」，不生成 `ChangeSetType: IMPORT` 的更改集、不宣称已纳管；保留上述官方入口，转替换规划或暂由控制台维护。不要改用「创建资源声明已有 `AppId`、`NlbId`」冒充接管——创建类型用于新建绑定，不是纳管既有绑定的机制。

## 删除影响与停止条件

- 官方摘录未说明删除该绑定资源（删栈、从模板移除、替换淘汰旧资源）是否解除 NLB 侧既有监听、是否影响后端转发与线上入口流量。
- 因此「删除只解绑、监听保留」和「删除必然删掉监听」两种说法都缺依据，均不得写成结论，也不得据此承诺替换无损。
- 核实路径：查官方资源定义与 `GetResourceType` 中的删除说明、[SAE 官方文档](https://help.aliyun.com/zh/sae/)的负载均衡与访问配置说明及 NLB 侧监听文档；ROS 侧的删除与移除行为见[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)。仍不足时经官方支持渠道确认，不在承载线上流量的接入上试错。
- **停止条件**：删除后果未确认前，不执行会删除既有绑定的更改集、删除或移出模板动作，不给出「替换不影响线上入口」的承诺，并把「删除语义未确认」写进方案结论。

## 替换前：更改集预览与保留取舍

- 先创建更改集（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）预览每个资源的动作与影响范围，确认旧绑定是否进入删除路径、新绑定是否为新增，以及是否波及应用、NLB 实例等同栈其他资源。更改集只反映 ROS 资源动作，不反映云端监听是否被解除、流量是否中断；预览通过不等于可以安全切换。未纳管的栈外绑定不是本栈资源，不出现在预览里；「更改集没有删除动作」不能证明既有接入安全。
- 保留取舍以保住线上入口流量为前提：
  - **既有接入留在栈外**：导入支持或删除语义未确认时的保守做法。同一应用与 NLB 出现两处配置来源；能否并存、端口是否冲突未核实前不要同时下发，不默认「新建并行接入再切流」可行。
  - **纳管既有绑定并设 `DeletionPolicy: Retain`**：仅当导入支持与标识符已核实、且差异表为零差异。`Retain` 写在资源块顶层，不写进 `Properties`，只适用于已在栈内的旧绑定；它约束 ROS 删栈或移除资源时的删除行为，不冻结配置，也不代表云端监听与流量必然保留。栈外既有接入不能靠未纳管资源的 `Retain` 保护。
  - **替换为新绑定**：必须先完成删除语义与流量影响核实，并确认切换窗口与回退方案；旧绑定进入删除路径，线上入口可能中断。
- 新旧绑定并存是否冲突（同一 NLB 监听端口占用、同一应用重复接入）官方摘录未覆盖，属未确认事项；「保留旧绑定＋新建绑定」不默认安全。
- 资源级 `Retain`、栈删除保护与更新期资源栈策略的写法、生效范围与互补关系，复用[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)，本页不重复；三层拦的都是 ROS 动作，不等于云端接入关系已验证，其中命名空间业务结论不适用于绑定。
- 应用与 NLB 实例由栈外供值时，核对更改集里没有把这两类栈外资源纳入删除或重建动作。

## 下游引用与条件复核

- 本类型 `Fn::GetAtt` 只列出 `NlbId`。替换后逐项复核引用旧绑定的输出与资源、栈输出以及其他栈或流水线对它的引用；逻辑 ID 变化时引用要指向新资源。不更换 NLB 实例时输出值不变，但引用表达式仍需复核。不用输入参数或 `Ref` 资源自身替代返回值，也不把数据源或其他类型的输出名套到本类型；监听状态、后端健康不在输出列表内。
- 资源与输出受条件控制时，引用方与被引用方的条件绑定要一致；条件不成立时资源不创建，下游引用需同步复核。
- 逐个资源核对输入来源：类型对应、必填表达、改绑保留原声明、条件复用与「只改调用方指定项」按[约束专题](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)的「参数接线、改绑与条件复用」执行；迁移时任何意外差异都会因全字段不可更新而把既有绑定推向替换。跨资源逐项清单见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 同时复核指向该接入的外部系统（域名解析、上游配置）。实例还在不等于接入还在；更改集执行成功只说明 ROS 动作完成，端口能否被 NLB 侧接受、流量能否到达应用，按约束专题的「配置校验 ≠ 云端生效」另行核实。
