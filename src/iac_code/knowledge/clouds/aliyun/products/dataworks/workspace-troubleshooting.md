# 排查 DataWorks 工作空间创建与配置失败

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)；字段约束、参数映射与输出差异见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)；盘点、归属与产品侧对齐见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。本页只处理 Project 工作空间：绑定关系 `ALIYUN::DataWorks::ResourceGroupRelation` 报错见[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)，网络路由创建报错见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，本栈路由更新失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

本页用于工作空间创建或更新操作报错、创建提交后结果不明或明确返回失败，或创建成功后配置与预期不符。先定位失败阶段再选动作：同一“创建失败”表象在不同阶段的结论相反——未提交先修模板，提交后结果不明或明确失败先核对实际资源，配置不符转迁移评估；不要一律原模板重试或删栈重建。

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
- 输入参数问题逐个资源核对：调用方明确绑定优先，其余参数命名与下游引用按调用方明确约定核对，不按名称相似度推断；检查是否误用另一资源的输入，如把工作空间 ID 当作 `ProjectIdentifier` 输入，或把 Route 的 `NetworkId`、`DwResourceGroupId` 误用到 Project；也检查是否把语义不同的业务开关参数误绑到标识属性。误绑的可检查信号与修正方式见[创建专题](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- 必填外部输入的表达错误（给必填参数加 `Required`、补 `Default`，或添加调用方未要求的参数字段）属模板字段问题，不是资源类型、属性名或权限问题；必填表达与最小参数字段集按[创建专题](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)的“参数承载与类型”节修正。
- 类型或输出错误：核对 `Fn::GetAtt` 属性在创建型 Project 的返回清单内；创建与只读查询各自支持的返回属性分别核对，不互相套用；工作空间 ID 输出名的文档差异与 `Ref` 语义见创建专题。可检查信号：`Fn::GetAtt` 指向显示名、模式、资源组 ID 等可写属性名，而它们不在创建返回清单（完整清单见创建专题），属输出属性错误而非查询能力缺失。
- 条件创建报错：逐项比对资源与读取其属性的输出是否声明同一 `Condition`，并核对条件表达式引用的开关参数与取值是否为调用方指定；条件为假时资源被跳过而输出仍取属性，会在输出取值时报错，属条件不一致而非属性名或资源类型错误，修正与通用写法见创建专题。

允许动作：按创建专题修正模板字段、绑定与类型后重新校验提交；已核实字段以创建专题结论为准，仅报错指向或未覆盖项查当前资源定义，不重复全量检索。
禁止动作：原样重提未修正的模板；为绕过校验改资源类型、补无关依赖或把只读输出写入 `Properties`；按 API 参数名推断 ROS 字段；把摘录取值当完整校验白名单；给必填参数加 `Required` 等未要求字段代替无 `Default` 表达。

## 分支二：提交后结果不明或明确失败，先核对实际空间与管理归属

可检查证据：
- 栈记录与产品侧现值：按上文取证顺序核对本栈是否已有该空间的资源记录与物理 ID，以及目标标识的空间是否存在、其配置与创建时间。
- 管理归属：空间是否对应本栈资源记录，还是控制台、其他模板或外部流程创建；归属不明按外部管理处理。
- 明确返回失败不等于未产生资源：报错可能发生在创建动作之后或部分完成时，空间可能已建成；是否已创建以栈记录与产品侧现值为准，不凭报错文字断定未创建。

允许动作（核对后再决定）：
- 确认未创建、目标标识未被占用且栈无残留记录：排除失败原因后按创建专题重新提交。
- 确认已创建且属本栈：不重复创建；模板与实际配置比对，不可更新字段以实际值为准对齐模板，配置不符走分支四。
- 已存在但归属不明或外部管理：按迁移专题默认仅引用已确认标识或 ID，不纳管、不删除。

禁止动作：结果不明或明确失败就盲目原模板重提，可能重复创建或与既有空间标识冲突；未确认归属与下游影响就删栈“清理”，会连带影响本栈其他资源，也可能删除已被业务使用的空间；把“结果不明”当作“肯定失败”，或把声明与输出当作存在性证据。

## 分支三：ResourceGroupId 语义未核实，先停止传值核对

可检查证据：
- 官方[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)区分任务运行使用的 DataWorks 资源组与阿里云资源管理中的资源组；ROS 属性映射未明确，见创建专题。
- 拟传值实际是哪一种 ID：向资源管理方或控制台核对取值来源，确认与当前资源定义语义一致；取值来自另一资源输出或凭格式猜测，都属未核实。
- 核对入口：阿里云资源管理控制台的资源组列表用于确认拟传值是否为资源管理资源组 ID；工作空间详情与列表接口返回的资源组字段含义以上文接口文档为准，不按字段名相似度推断 ROS 属性映射。

允许动作：核实前不传该可选字段（业务未要求时），移除字段或暂缓提交；核实后按确认语义传值；资源组的存在性与依赖核对见创建专题；仍报错查当前资源定义。
禁止动作：在两种资源组 ID 之间按名称相似度或格式猜测填值反复重试；与 Route 的 `DwResourceGroupId` 互换，或填入工作空间 ID、路由 ID；期望创建后靠栈更新补写或改绑——该字段 ROS 侧不可更新，创建前确定。

## 分支四：创建成功但配置不符，转迁移评估

可检查证据：
- 以栈记录或产品侧现值确认空间已建成且属本栈；实际配置与期望配置逐项比对，现值来自控制台或 GetProject，不凭旧模板推断；区分产品侧漂移与本次模板改动。
- 差异字段的允许更新标记按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)核对：该类型除 `Tags` 外可写属性均不允许栈更新；`Tags` 列表可更新但 `Key`/`Value` 子字段不可更新，列表更新语义须核对变更集，见创建与迁移专题。先区分“仅 `Tags` 差异”与“其余字段差异”。

允许动作：
- 仅 `Tags` 差异：按迁移专题核对列表更新语义并审阅变更集，不把列表更新当键值原地编辑。
- 其余差异：转[迁移专题](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)评估保留、仅引用、产品侧对齐后回写或经业务确认新建；产品侧可改性边界与更改集要求见迁移专题。

禁止动作：用栈更新硬对齐不可更新字段；为对齐盲目删除重建，新建意味着新标识与工作空间 ID，下游须改绑；把 `ProtectedMode` 等只读输出当删除保护或写入 `Properties`；把 ROS“不可更新”当作产品侧不可改。

## 常见误判

- 未定位失败阶段，把模板校验失败、结果不明、明确失败与配置漂移都当作原模板重试或删栈重建可解的问题。
- 单凭报错文字、输出或详情接口查不到就判断空间存在与否，未核对产品侧现值与管理归属。
- `ResourceGroupId` 语义未核实就硬传，失败后换格式猜测再试，或把其他资源 ID 填入。
- 创建成功后试图用栈更新改标识、模式或资源组，失败后删栈重建；或把仅 `Tags` 差异与其余字段差异混为一谈。
- 跨资源套用输入字段或输出名，或在创建资源与只读查询之间互套返回属性。
- 资源与输出条件不一致，或标识属性误绑取值域仅为业务开关的参数，却误判为资源类型、属性名或权限问题反复排查。
