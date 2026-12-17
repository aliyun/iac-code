# 存量实例迁移决策

产品入口与常用判断（只读边界、圈定范围、刷新默认值、新建不等于认领旧实例）见[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。本页保留迁移专属的输入绑定与结果读取、查询复核顺序、筛选属性完整清单与取值、配置基线、镜像取值差异与切换处置，不重复入口结论。查询有返回但实例不可用或公网访问异常时的状态分流见[实例不可用与公网访问异常排查](knowledge://clouds/aliyun/products/swas/troubleshooting.md)。栈外处置后复查仍见旧状态时的刷新与恢复判断见[栈外处置后的复查与刷新恢复](knowledge://clouds/aliyun/products/swas/refresh-recovery.md)。

## 何时采用

只读引用与新建迁移的选择条件见入口；本页适用于确需栈内统一创建、变更和释放的存量实例，按下列步骤新建迁移。

## 输入绑定、条件与结果读取

- 外部输入用参数承接：`Properties` 的键用 schema 属性名；`Ref` 只绑定调用方明确声明或指名承接该输入的参数，要求传入某属性值不等于指定同名参数，未显式命名的按调用方命名约定确定，不换用其他参数或另一资源的输入；改绑输入后保留原参数声明，并同步核对输出等下游引用。参数类型随属性类型（`InstanceIds` 用 `Json`，`InstanceId` 用 `String`）。
- 必填输入只靠不设 `Default` 表达，不要写 `Required` 字段：它默认 `false`、仅影响控制台必填展示、不参与校验，写 `Required: true` 也不构成必填。参数定义通常只写 `Type`；`AllowedValues`、`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 仅按调用方逐项要求写入，`Description`、`Label` 等说明或展示字段属未要求元数据，不为了可读性自行补充；布尔开关（如 `NoEcho`）用 JSON 布尔值，不写字符串。参数侧与资源侧分别核对（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 按环境决定是否查询时，在数据源资源与引用它的输出上设置同一个 `Condition`，同时启用或跳过。
- 查询结果只能用 `Fn::GetAtt` 取数据源实际返回的属性（两类数据源的返回属性与层级见入口），`Ref` 数据源自身或回显输入参数拿不到结果，也不用输入参数替代返回值；批量顶层 `InstanceIds`（官方描述「轻量应用服务器 ID 列表」，是查询结果，与同名筛选输入不同）与 `Instances`（官方描述「轻量应用服务器详情信息组成列表」）；套餐、镜像、IP、状态等单机字段从批量的 `Instances` 列表元素取，不能对批量顶层直接 `Fn::GetAtt` 单机字段；需求或文档中的中文属性描述不是属性名，按语义对应到官方英文返回属性名再写 `Fn::GetAtt`。
- 单台数据源不接受批量的筛选属性，除必填 `InstanceId` 外仅可选 `RefreshOptions`；批量筛选见下节，刷新策略见入口。

## 查询无结果或输入报错时的复核顺序

- 先按对象形态选资源：已知单个实例 ID 用 `DATASOURCE::SWAS::Instance`，不要把批量筛选属性写入单台资源；需要按名称、状态、资源组、套餐类型或多台查询时改用 `DATASOURCE::SWAS::Instances`。
- 单台查询无结果时，先核对目标地域与实例 ID 是否匹配，并确认对象是 SWAS 实例而不是 ECS 实例；批量查询无结果时，先核对筛选条件与范围；确认为目标地域无匹配存量时，仅得到该地域当前无匹配存量的结论，不据此推断产品级能力。
- 查询有返回但实例不可用（如 `Status` 为 `Disabled`）或公网访问异常时，不属于输入或筛选问题，按[实例不可用与公网访问异常排查](knowledge://clouds/aliyun/products/swas/troubleshooting.md)的状态分流处理，不靠改筛选或换数据源绕过。
- 地域与属性名先按资源定义核对：两类数据源都没有地域输入属性，`RegionId` 只是返回字段（实例所属地域 ID），不是可写筛选；查询地域跟随资源栈所在地域，跨地域存量按地域分别查询，不要为切换地域或补充说明给 `Properties` 添加 `RegionId` 等未定义属性。
- 输入绑定与输出引用按官方资源定义逐项核对；不要用创建类资源或改换资源类型来绕过只读查询。属性与返回层级以 [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance) 与 [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances) 为准。

## 迁移前建立配置基线

1. 批量数据源官方共列出六个属性，全部可选、没有必填属性（完整清单见入口）。五个筛选属性 `InstanceIds`、`ResourceGroupId`（圈定范围判断见入口）与 `InstanceName`、`PlanType`、`Status` 可组合使用，在圈定范围内叠加后三个筛选缩小目标（[DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)）；刷新策略 `RefreshOptions` 默认值见入口；超过 100 台分批查询。`Status` 可能值为 `Pending`、`Starting`、`Running`、`Stopping`、`Stopped`、`Resetting`、`Upgrading`、`Disabled`（资源 schema 的完整 AllowedValues）；`PlanType` 的五类取值、中文名与选型含义见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。
2. 从返回的 `Instances` 详情整理配置基线：`PlanId`（套餐）与 `ResourceSpec`（CPU、内存、盘等资源规格）确定新建实例的计算、存储与网络能力组合；`Image`（镜像信息）确定操作系统与应用环境；`PublicIpAddress` 与 `InnerIpAddress`（公网/内网 IP）用于梳理依赖旧 IP 的域名解析、白名单与上游配置，形成切换清单。同时记录 `ResourceGroupId`、`ChargeType`、`ExpiredTime`（到期时间）、`Status`、`BusinessStatus`、`DisableReason`、`DdosStatus`，核对归属、计费、到期窗口与当前可用性。`Status` 为 `Disabled`（官方释义不可用）的实例不能直接当作运行中基线：先读同一元素内的 `DisableReason` 确认禁用原因，再决定先在栈外处置后复查，还是排除出本次基线；状态分流与到期释放窗口见[实例不可用与公网访问异常排查](knowledge://clouds/aliyun/products/swas/troubleshooting.md)。
3. 新建前按[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)确认基线中的套餐与镜像在目标地域仍可用；基线套餐类型为上一代（`PREVIOUS`）时，把类型与目标地域可购性一起核实，不默认原样新购（见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)）；复制已配置的应用环境优先使用旧实例的自定义镜像，并自行验证数据完整性。

## 镜像与单机字段取值细则

输入绑定、必填语义与结果层级约定见上节「输入绑定、条件与结果读取」，此处保留迁移新建时的取值核对细则：

- 单台常用平铺字段有 `InstanceId`、`InstanceName`、`PlanType`、`Status`、`PublicIpAddress`、`InnerIpAddress`、`PlanId`、`ImageId`、`ResourceSpec`、`Disks`，同时返回 `Image` 镜像说明；批量数据源的对应字段在 `Instances` 列表元素内，镜像同为 `Image`（Map）镜像说明。单机属性完整定义见官方 [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)。
- 批量列表元素与单台一样同时返回 `ImageId`（镜像 ID，String）与 `Image`（Map 镜像说明），取镜像 ID 直接用 `ImageId`，不必解析 Map。`Image` 不是字符串镜像 ID，不能把整个 Map 当作镜像 ID 传给创建类资源或输出；镜像明细按官方资源定义的内部字段解析，取明细时按各自资源定义的属性名、类型与层级取值。创建类资源支持的属性也与只读查询不同，不要把一者的属性名套到另一者上（返回字段见官方 [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)）。

## 切换与旧实例保护

- 按配置基线用创建类资源新建实例，自行规划并验证数据搬迁（备份恢复、自定义镜像等）与流量切换（域名解析、上游访问配置）。切换顺序：按基线新建 → 部署并同步数据 → 切换域名解析或上游流量 → 验证业务 → 再处置旧实例。
- 新建实例不会继承旧实例的系统盘与数据盘内容：数据盘与实例绑定、不能卸载转移，快照也不能导出（约束见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)与[挂载数据盘](https://help.aliyun.com/zh/simple-application-server/user-guide/attach-a-data-disk)）。数据搬迁按自定义镜像或应用级备份恢复自行完成，切换前逐项校验数据完整性，不能假设查询或新建动作已经复制数据。
- 实例创建后分配的固定公网 IP 不能更改，也不能转移给新实例（[产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)）；新实例使用自己的公网 IP，切换方案要覆盖访问入口更新。
- 切换验证完成前保留旧实例用于回退，不要提前释放；过渡期新旧实例各自计费，计费口径见[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)。验证通过后再在栈外决定旧实例续费或释放，避免长期双份计费；重要数据先备份。删除新栈只影响栈内新建的实例，不处置栈外旧实例。
- 只读引用不延长旧实例到期时间，也不代它续费；包年包月旧实例要在栈外跟踪到期，避免回退窗口内因到期被处置（[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)）；具体到期与保留口径以官方计费说明为准。
