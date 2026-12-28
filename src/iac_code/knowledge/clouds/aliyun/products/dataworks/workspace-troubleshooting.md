# 排查 DataWorks 工作空间创建与配置失败

资源定义见[`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)。字段与输出见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)，迁移和配置对齐见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。独立故障见[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)、[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)和[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

先定位失败阶段，区分提交前校验、提交后失败与配置漂移。

## 先定位失败阶段

用可检查的记录定位阶段，不单凭报错文字猜测；按序取证，命中即停：

1. ROS 栈状态与资源事件（控制台资源栈详情或 [ListStackEvents](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-liststackevents)，可按该资源的逻辑 ID 过滤，过滤参数见接口文档）：创建请求是否已提交、该逻辑资源有无创建事件，事件的 `Status`、`StatusReason` 指向模板校验还是创建动作，`PhysicalResourceId` 是否非空。非空提示产品侧可能已产生资源，按分支二核对，不当作“未创建”重试。
2. 产品侧现值与归属：用 DataWorks 控制台工作空间列表或 [ListProjects](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojects) 按标识定位空间是否实际存在、其现值与创建时间，用于区分本栈创建与外部管理；列表分页返回，按接口文档逐页核对，不只凭首页断定不存在。[GetProject](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-getproject) 按工作空间 ID 取详情，不能用 `ProjectIdentifier` 直接查询，只有标识时先由列表取得 ID；接口返回字段名以文档为准，不与 ROS 属性名互套。两接口需 DataWorks 基础版及以上版本；接口不可用或调用报错时回落控制台工作空间列表核对，不把接口调用失败当作空间不存在。

模板声明、参数回显或输出是否为空都不能单独证明空间已存在；没有该资源的创建事件也不证明空间不存在。无报错的新建任务不必做这两步核对。

- 确认失败对象确为 `ALIYUN::DataWorks::Project`：它创建并管理本栈工作空间，不是只读查询，也不接管既有空间；需求是数据开发、调度或治理配置而非工作空间本身时，先按入口与[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)确认资源选择，不在错误资源上排查。
- 校验、解析或创建预检报错，创建请求尚未提交：走分支一。
- 创建请求已提交但超时、中断、栈状态与产品侧不一致，无法确认是否已创建，或创建已明确返回失败：走分支二，先核对实际资源与归属，再决定修正重提或转迁移评估。
- 报错或疑点涉及 `ResourceGroupId` 且其语义未核实：先按分支三核实，再回到对应阶段。
- 空间已创建成功，栈更新失败或配置与预期不符：走分支四。
- 同一报错可能叠加多类问题，先按阶段定位主因；阶段无法判断时，从栈记录与产品侧现值核对开始，不先改模板硬试。

## 分支一：未提交创建，先修模板字段

可检查证据：
- 报错来自模板解析、参数类型、必填属性或引用校验，创建尚未提交或尚未产生该空间的创建事件，错误指向模板字段而非资源运行时状态。常见为资源类型未解析、必填 `ProjectIdentifier` 缺失、参数 `Type` 不符、`Ref` 绑定错误、输出属性不在创建返回清单、资源与输出条件不一致。
- 校验报错指向的具体字段与原因：必填缺失、类型不符、取值越界按[创建专题](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)的字段约束与类型映射修正；非默认部署形态的条件必选项查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)，不预先猜测补写。
- 按调用方要求核对参数绑定和下游引用。检查是否把空间 ID、Route 字段或开关参数误绑为 `ProjectIdentifier`，详见[创建专题](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- 必填输入省略 `Default`，未指定时不补 `Required` 等字段，见[创建专题](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- `Fn::GetAtt` 只能读取创建返回值。显示名、模式和资源组 ID 等可写属性不能作输出。空间 ID 的输出名差异见创建专题。
- 核对资源与输出的 `Condition` 是否一致，条件表达式是否使用指定的开关参数及取值。

修正后重新校验。避免通过改变资源类型、添加无关依赖或写入只读字段绕过校验。

## 分支二：提交后结果不明或明确失败，先核对实际空间与管理归属

可检查证据：
- 栈记录与产品侧现值：按上文取证顺序核对本栈是否已有该空间的资源记录与物理 ID，以及目标标识的空间是否存在、其配置与创建时间。
- 管理归属：空间是否对应本栈资源记录，还是控制台、其他模板或外部流程创建；归属不明按外部管理处理。
- 明确返回失败不等于未产生资源：报错可能发生在创建动作之后或部分完成时，空间可能已建成；是否已创建以栈记录与产品侧现值为准，不凭报错文字断定未创建。

- 确认未创建、目标标识未被占用且栈无残留记录：排除失败原因后按创建专题重新提交。
- 确认已创建且属本栈：不重复创建；模板与实际配置比对，不可更新字段以实际值为准对齐模板，配置不符走分支四。
- 已存在但归属不明或外部管理时，仅引用已确认标识或 ID。未知归属或下游影响时避免重提或删栈。

## 分支三：ResourceGroupId 语义未核实，先停止传值核对

可检查证据：
- 官方[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)区分任务运行使用的 DataWorks 资源组与阿里云资源管理中的资源组；ROS 属性映射未明确，见创建专题。
- 拟传值实际是哪一种 ID：向资源管理方或控制台核对取值来源，确认与当前资源定义语义一致；取值来自另一资源输出或凭格式猜测，都属未核实。
- 核对入口：阿里云资源管理控制台的资源组列表用于确认拟传值是否为资源管理资源组 ID；工作空间详情与列表接口返回的资源组字段含义以上文接口文档为准，不按字段名相似度推断 ROS 属性映射。

核实前暂缓提交，业务未要求时可省略该字段。`ResourceGroupId` 不可更新，创建后不能补写或改绑。

## 分支四：创建成功但配置不符，转迁移评估

可检查证据：
- 以栈记录或产品侧现值确认空间已建成且属本栈；实际配置与期望配置逐项比对，现值来自控制台或 GetProject，不凭旧模板推断；区分产品侧漂移与本次模板改动。
- 差异字段的允许更新标记按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)核对：该类型除 `Tags` 外可写属性均不允许栈更新；`Tags` 列表可更新但 `Key`/`Value` 子字段不可更新，列表更新语义须核对变更集，见创建与迁移专题。先区分“仅 `Tags` 差异”与“其余字段差异”。

允许动作：
- 仅 `Tags` 差异：按迁移专题核对列表更新语义并审阅变更集，不把列表更新当键值原地编辑。
- 其余差异：转[迁移专题](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)评估保留、仅引用、产品侧对齐后回写或经业务确认新建；产品侧可改性边界与更改集要求见迁移专题。
